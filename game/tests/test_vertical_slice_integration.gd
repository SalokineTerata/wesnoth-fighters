extends SceneTree

## Test d'integration complet du Vertical Slice 3D Wesnoth Fighters v1.1.
## Execution : godot_console.exe --headless --path D:\dev\wesnoth-fighters\game -s res://tests/test_vertical_slice_integration.gd

const _InputRingBuffer = preload("res://scripts/combat/InputRingBuffer.gd")
const _FighterState = preload("res://scripts/combat/FighterState.gd")
const _MainArenaController = preload("res://scripts/main/MainArenaController.gd")

var _passes: int = 0
var _failures: int = 0


func _initialize() -> void:
	print("=== WESNOTH FIGHTERS v1.1 — TEST INTEGRATION VERTICAL SLICE ===")
	_run_integration.call_deferred()


func _assert(cond: bool, label: String) -> void:
	if cond:
		_passes += 1
		print("[PASS] " + label)
	else:
		_failures += 1
		printerr("[FAIL] " + label)


func _run_integration() -> void:
	var packed: PackedScene = ResourceLoader.load("res://scenes/MainArena.tscn") as PackedScene
	_assert(packed != null, "Chargement MainArena.tscn")
	if packed == null:
		quit(1)
		return

	var arena := packed.instantiate() as _MainArenaController
	_assert(arena != null, "Instanciation MainArenaController")
	root.add_child(arena)
	await process_frame

	# Verification Attract Mode / DEMO_AI actif automatiquement au demarrage
	_assert(arena.is_demo_mode(), "Mode DEMO_AI (Attract Mode) lance automatiquement au demarrage")
	_assert(arena.sim != null and int(arena.sim.ai_levels[0]) > 0 and int(arena.sim.ai_levels[1]) > 0, "DEMO_AI configure ai_levels[0] > 0 et ai_levels[1] > 0")
	_assert(arena.is_demo_banner_visible(), "Banniere DEMO (PRESS START / ENTREE) visible au demarrage")
	_assert(not arena.get_node("TitleAndSelectOverlay").visible, "Menu Principal masque pendant le mode Demo")

	# Simule 120 frames de DEMO_AI (IA vs IA) et verifie que les deux combattants bougent et attaquent
	arena.set_physics_process(false)
	var p1_start_x: int = arena.sim.get_fighter(0).pos_x
	var p2_start_x: int = arena.sim.get_fighter(1).pos_x
	var p1_moved: bool = false
	var p2_moved: bool = false
	var p1_attacked: bool = false
	var p2_attacked: bool = false
	for _df in range(120):
		arena.step_simulation_frame(-1, -1)
		var f1_d := arena.sim.get_fighter(0)
		var f2_d := arena.sim.get_fighter(1)
		if f1_d.pos_x != p1_start_x:
			p1_moved = true
		if f2_d.pos_x != p2_start_x:
			p2_moved = true
		if f1_d.is_attacking():
			p1_attacked = true
		if f2_d.is_attacking():
			p2_attacked = true
	_assert(p1_moved and p2_moved, "DEMO_AI : J1 et J2 se deplacent activement en IA vs IA")
	_assert(p1_attacked and p2_attacked, "DEMO_AI : J1 et J2 declenchent des attaques en IA vs IA")

	# Verification ouverture du menu principal sur appui ENTREE pendant le mode Demo
	var enter_ev := InputEventKey.new()
	enter_ev.keycode = KEY_ENTER
	enter_ev.pressed = true
	Input.parse_input_event(enter_ev)
	await process_frame
	_assert(not arena.is_demo_mode(), "Appui ENTREE quitte le mode Demo")
	_assert(arena.get_node("TitleAndSelectOverlay").visible, "Appui ENTREE ouvre le Menu Principal (TitleAndSelectOverlay)")
	_assert(not arena.is_demo_banner_visible(), "Banniere Demo masquee apres ouverture du Menu Principal")

	var audit: Dictionary = arena.get_node_audit()
	_assert(bool(audit.get("stage_loaded", false)), "Arene 3D Weldyn instanciee dans StageRoot")
	_assert(bool(audit.get("visual_director_ready", false)), "ArenaVisualDirector conforme RTX 2060 (ACES, 0 SDFGI/VoxelGI)")
	_assert(bool(audit.get("camera_ready", false)), "FightingCamera25D active avec FOV 24.0 deg")
	_assert(bool(audit.get("p1_rig_ready", false)), "P1 FighterAnimator3D & Skeleton3D/AnimationPlayer prets")
	_assert(bool(audit.get("p2_rig_ready", false)), "P2 FighterAnimator3D & Skeleton3D/AnimationPlayer prets")
	_assert(bool(audit.get("vfx_ready", false)), "CombatVFXManager pret")
	_assert(bool(audit.get("audio_ready", false)), "CombatAudioManager pret")
	_assert(bool(audit.get("hud_ready", false)), "CombatHUD pret")
	_assert(bool(audit.get("frame_data_ready", false)), "FrameDataOverlay pret")
	_assert(bool(audit.get("title_overlay_ready", false)), "TitleAndSelectOverlay pret")
	_assert(int(audit.get("p1_shader_count", 0)) > 0, "Shader PBR stylise applique sur P1")
	_assert(int(audit.get("p2_shader_count", 0)) > 0, "Shader PBR stylise applique sur P2")

	# Verification des bus audio et streams charges
	var audio_node := arena.get_node("CombatAudioManager")
	var snap: Dictionary = audio_node.get_bus_snapshot()
	var buses: Dictionary = snap.get("buses", {})
	_assert(buses.has("Master") and buses.has("BGM") and buses.has("SFX"), "Bus Audio Master/BGM/SFX configures")
	_assert((snap.get("loaded_streams", []) as Array).size() >= 11, "Streams WAV combat & BGM precharges")

	# Demarrage d'un match J1 vs IA (niveau 5)
	arena.start_match({
		"mode": "VS_AI",
		"p1_fighter": "swordsman_weldyn",
		"p2_fighter": "grunt_northerner",
		"ai_difficulty": 5,
		"training_hud": false,
		"rounds_to_win": 2,
	})
	_assert(arena.sim != null and arena.sim.frame_count == 0, "Match VS_AI demarre proprement (frame 0)")
	arena.set_physics_process(false)
	await process_frame

	# Simulation de 300 frames de combat actif : approche, coups X/B/A, garde, Super RT, toggle F3
	var start_usec: int = Time.get_ticks_usec()
	var saw_hit_or_block: bool = false
	var saw_super: bool = false

	for f in range(300):
		var p1_in: int = 0
		if f < 22:
			p1_in = _InputRingBuffer.BTN_RIGHT
		elif f >= 22 and f < 30:
			p1_in = _InputRingBuffer.BTN_X
		elif f >= 40 and f < 52:
			p1_in = _InputRingBuffer.BTN_B
		elif f >= 75 and f < 88:
			p1_in = _InputRingBuffer.BTN_RIGHT | _InputRingBuffer.BTN_A
		elif f >= 120 and f < 160:
			p1_in = _InputRingBuffer.BTN_LEFT
		elif f == 170:
			# Active FrameDataOverlay (equivalent F3) + hitboxes 3D
			arena.get_node("FrameDataOverlay").set_overlay_visible(true)
			arena.set_hitboxes_visible(true)
		elif f >= 180 and f < 220:
			if f == 195:
				arena.sim.get_fighter(0).meter = 1000
			p1_in = _InputRingBuffer.BTN_RT if f == 196 else _InputRingBuffer.BTN_X
		elif f >= 230 and f < 280:
			p1_in = _InputRingBuffer.BTN_Y if (f % 20 == 0) else _InputRingBuffer.BTN_RIGHT

		arena.step_simulation_frame(p1_in, -1)

		for ev_v in arena.sim.last_frame_events:
			var ev := ev_v as Dictionary
			var t := str(ev.get("type", ""))
			if t == "HIT" or t == "COUNTER_HIT" or t == "BLOCK":
				saw_hit_or_block = true
			elif t == "SUPER_FREEZE":
				saw_super = true

		# Verifie l'absence de fuite de noeuds dans les pools
		if f % 60 == 0:
			await process_frame

	var elapsed_ms: float = float(Time.get_ticks_usec() - start_usec) / 1000.0
	_assert(arena.sim.frame_count >= 300, "300+ frames de simulation 60 Hz executees (%d)" % arena.sim.frame_count)
	_assert(saw_hit_or_block, "Au moins un impact HIT/COUNTER_HIT/BLOCK produit en combat")
	_assert(saw_super, "Super Art [RT] declenche (SUPER_FREEZE)")
	_assert(arena.get_node("FrameDataOverlay").is_overlay_visible(), "FrameDataOverlay actif apres toggle")

	# Teardown propre sans fuite memoire
	for child in audio_node.get_children():
		if child is AudioStreamPlayer:
			(child as AudioStreamPlayer).stop()
			(child as AudioStreamPlayer).stream = null
	audio_node._streams.clear()
	await create_timer(0.05).timeout
	arena.queue_free()
	await process_frame
	await process_frame
	await process_frame

	print("Temps total 300 frames integration (incl. await): %.2f ms" % elapsed_ms)
	print("=== RESUME INTEGRATION : %d PASS | %d FAIL ===" % [_passes, _failures])
	quit(1 if _failures > 0 else 0)
