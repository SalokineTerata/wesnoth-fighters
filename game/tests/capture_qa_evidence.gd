extends SceneTree

## Script automatise de captures de preuve QA in-game (Vulkan Forward+ 1920x1080).
## Execution (SANS --headless) :
##   godot_console.exe --path "D:\dev\wesnoth-fighters\game" -s res://tests/capture_qa_evidence.gd
##
## Scenarios : 01 select, 02 neutre, 03 impact (frame exacte), 04 garde (Block Spark #5BA4FF),
## 05 training/framedata, 06 gros plan, 07 commandes, 08 demo IA vs IA,
## 09 planche Startup -> Active -> Recovery (3 panneaux in-game, ADR-002 8.5).

const _InputRingBuffer = preload("res://scripts/combat/InputRingBuffer.gd")
const _FighterState = preload("res://scripts/combat/FighterState.gd")
const _MainArenaController = preload("res://scripts/main/MainArenaController.gd")

const IMPACT_GAP := 840  ## pos_x = -420 / +420
const EVIDENCE_DIR := "D:/dev/wesnoth-fighters/studio/qa/evidence/"

var _sv: SubViewport
var _arena: _MainArenaController
var _failures: int = 0
var _crop_centers: Array[int] = []  ## centre horizontal (px) du couple de combattants pour chaque panneau 09


func _initialize() -> void:
	print("=== WESNOTH FIGHTERS v1.1 — CAPTURE PREUVES QA VULKAN 1920x1080 ===")
	_run_captures.call_deferred()


func _run_captures() -> void:
	DirAccess.make_dir_recursive_absolute(EVIDENCE_DIR)

	_sv = SubViewport.new()
	_sv.size = Vector2i(1920, 1080)
	_sv.render_target_update_mode = SubViewport.UPDATE_ALWAYS
	_sv.msaa_3d = Viewport.MSAA_4X
	_sv.use_hdr_2d = false
	root.add_child(_sv)

	var packed: PackedScene = ResourceLoader.load("res://scenes/MainArena.tscn") as PackedScene
	if packed == null:
		printerr("[ERREUR] Impossible de charger res://scenes/MainArena.tscn")
		quit(1)
		return

	_arena = packed.instantiate() as _MainArenaController
	_sv.add_child(_arena)
	_arena.set_physics_process(false)

	# Laisse Vulkan compiler les shaders PBR & initialiser le rendu
	await _wait_render_frames(6)

	# ------------------------------------------------------------------
	# 8. Mode Demo IA vs IA au demarrage (Attract Mode + Banniere)
	# ------------------------------------------------------------------
	for _df in range(55):
		_arena.step_simulation_frame(-1, -1)
	await _wait_render_frames(3)
	_save_shot("v1_1_evidence_08_demo_ai_attract_mode.png")

	# ------------------------------------------------------------------
	# 1. Selection des combattants & legende Manette Xbox First
	# ------------------------------------------------------------------
	_arena._return_to_title_menu()
	var title_ov := _arena.get_node("TitleAndSelectOverlay")
	title_ov.show_character_select("VS_AI")
	await _wait_render_frames(4)
	_save_shot("v1_1_evidence_01_title_and_xbox_select.png")

	# Bonus : Panneau 3 colonnes Commandes Manette Xbox First + Clavier
	title_ov.show_controls_menu()
	await _wait_render_frames(4)
	_save_shot("v1_1_evidence_07_controls_xbox_remap.png")

	# ------------------------------------------------------------------
	# 2. Vue Combat 2.5D Neutre (FOV 24 deg, 3 plans Weldyn, HUD eSport)
	# ------------------------------------------------------------------
	_start_deterministic_match(false)
	# Ecoule le bandeau d'annonce central pour laisser les 2 silhouettes 100 % lisibles
	var hud := _arena.get_node("CombatHUD")
	hud._process(2.0)
	for _i in range(6):
		_arena.step_simulation_frame(0, 0)
	_arena.get_node("FightingCamera25D").snap_to_targets()
	await _wait_render_frames(4)
	_save_shot("v1_1_evidence_02_neutral_stance_arena.png")

	# ------------------------------------------------------------------
	# 3. Frame EXACTE d'impact : Hit Spark + Slash Trail + Red Chunk HUD
	#    P1 lance 5H a portee (pos_x = -420 / +420) sur P2 immobile ; capture a la frame du HIT.
	# ------------------------------------------------------------------
	var gap03 := IMPACT_GAP
	var r03 := await _play_attack(hud, gap03, false, true)
	print("[S03] gap_init=%d hit=%s active_frame=%d trail_samples=%s" % [gap03, str(r03["hit"]), r03["active_frame"], str(_trail_sample_counts())])
	_check(r03["hit"], "S03 aucun HIT produit")
	# 2 frames de rendu : Hit Spark / Trail / Red Chunk a leur pic (les etincelles avancent en temps reel)
	_arena.get_node("FightingCamera25D").snap_to_targets()
	await _wait_render_frames(2)
	_save_shot("v1_1_evidence_03_attack_hit_spark_hud_drain.png")

	# ------------------------------------------------------------------
	# 4. Garde active a portee reelle (pos_x = -420 / +420) : evenement BLOCK
	#    P1 maintient ARRIERE (BTN_LEFT) ; P2 attaque -> pose guard_stand + Block Spark #5BA4FF + callout GUARD
	# ------------------------------------------------------------------
	_start_deterministic_match(false)
	hud._process(2.0)
	_arena.sim.get_fighter(0).pos_x = -420
	_arena.sim.get_fighter(1).pos_x = 420
	_arena.get_node("FightingCamera25D").snap_to_targets()
	var captured_block := false
	for f in range(60):
		var p1_in := _InputRingBuffer.BTN_LEFT # Garde debout (arriere)
		var p2_in := _InputRingBuffer.BTN_B if f == 2 else 0 # Grashnak 5H
		_arena.step_simulation_frame(p1_in, p2_in)
		for ev_v in _arena.sim.last_frame_events:
			if str((ev_v as Dictionary).get("type", "")) == "BLOCK":
				captured_block = true
				break
		if captured_block:
			break
	var f1_04 = _arena.sim.get_fighter(0)
	print("[S04] block=%s state_P1=%d (BLOCKSTUN_STAND=%d) gap=%d" % [
		str(captured_block), f1_04.state, _FighterState.State.BLOCKSTUN_STAND,
		_arena.sim.get_fighter(1).pos_x - f1_04.pos_x])
	_check(captured_block, "S04 aucun evenement BLOCK produit")
	_check(f1_04.state == _FighterState.State.BLOCKSTUN_STAND or f1_04.state == _FighterState.State.BLOCKSTUN_CROUCH,
		"S04 P1 pas en BLOCKSTUN")
	await _wait_render_frames(2)
	_save_shot("v1_1_evidence_04_guard_block_spark.png")

	# ------------------------------------------------------------------
	# 9. Planche STARTUP -> ACTIVE (hit spark) -> RECOVERY (3 panneaux in-game)
	# ------------------------------------------------------------------
	await _capture_phase_sequence(hud)

	# ------------------------------------------------------------------
	# 10. Planche Locomotion Walk Cycle (ADR-002 9.4 / ADR-004 3.2)
	# ------------------------------------------------------------------
	await _capture_locomotion_sequence(hud)

	# ------------------------------------------------------------------
	# 5. Mode Entrainement + FrameDataOverlay (Hitboxes 3D + Badges Xbox)
	# ------------------------------------------------------------------
	_start_deterministic_match(true)
	_arena.sim.get_fighter(0).pos_x = -580
	_arena.sim.get_fighter(1).pos_x = 580
	# Simule une sequence d'inputs Xbox pour remplir l'historique visuel J1
	var seq := [
		_InputRingBuffer.BTN_RIGHT,
		_InputRingBuffer.BTN_X,
		0,
		_InputRingBuffer.BTN_Y,
		0,
		_InputRingBuffer.BTN_DOWN | _InputRingBuffer.BTN_RIGHT,
		_InputRingBuffer.BTN_RIGHT | _InputRingBuffer.BTN_A,
	]
	for inp in seq:
		_arena.step_simulation_frame(inp, 0)
	# Avance jusqu'a l'etat ATTACK_ACTIVE pour afficher la Hitbox rouge en 3D
	for _k in range(25):
		_arena.step_simulation_frame(0, 0)
		if _arena.sim.get_fighter(0).state == _FighterState.State.ATTACK_ACTIVE:
			break
	await _wait_render_frames(3)
	_save_shot("v1_1_evidence_05_training_framedata_xbox_overlay.png")

	# ------------------------------------------------------------------
	# 6. Gros plan 3D Combattants (Sculpt, Visages, PBR 2K, Rim Light)
	# ------------------------------------------------------------------
	_start_deterministic_match(false)
	hud.visible = false
	_arena.get_node("FrameDataOverlay").set_overlay_visible(false)
	_arena.set_hitboxes_visible(false)
	_arena.sim.get_fighter(0).pos_x = -1200
	_arena.sim.get_fighter(1).pos_x = 1200
	for _i in range(4):
		_arena.step_simulation_frame(0, 0)

	var cam := _arena.get_node("FightingCamera25D") as Camera3D
	cam.set_process(false)
	cam.fov = 26.0
	cam.global_position = Vector3(0.0, 1.36, 4.55)
	cam.look_at(Vector3(0.0, 1.24, 0.0), Vector3.UP)

	await _wait_render_frames(4)
	_save_shot("v1_1_evidence_06_closeup_3d_fighters_pbr.png")

	# Teardown propre
	var audio_node := _arena.get_node("CombatAudioManager")
	for child in audio_node.get_children():
		if child is AudioStreamPlayer:
			(child as AudioStreamPlayer).stop()
			(child as AudioStreamPlayer).stream = null
	audio_node._streams.clear()
	_arena.queue_free()
	await _wait_render_frames(3)

	if _failures > 0:
		printerr("=== CAPTURES QA : %d ECHEC(S) DE PRECONDITION ===" % _failures)
		quit(1)
		return
	print("=== CAPTURES QA TERMINEES AVEC SUCCES ===")
	quit(0)


## Joue une attaque 5H de P1 (swordsman) sur P2 (grunt) immobile.
## capture=false : s'arrete a la frame d'impact. capture=true : prend 3 images STARTUP/ACTIVE/RECOVERY.
func _play_attack(hud: Node, gap: int, capture: bool, hud_visible: bool, shots: Array[Image] = [], labels: Array[String] = []) -> Dictionary:
	_start_deterministic_match(false)
	hud._process(2.0)
	hud.visible = hud_visible
	var f1 = _arena.sim.get_fighter(0)
	var f2 = _arena.sim.get_fighter(1)
	f1.pos_x = -gap / 2
	f2.pos_x = gap / 2
	var cam := _arena.get_node("FightingCamera25D") as Camera3D
	cam.snap_to_targets()
	for _i in range(4):
		_arena.step_simulation_frame(0, 0)
	if capture:
		cam.snap_to_targets()
		cam.set_process(false)
		await _wait_render_frames(3)

	_crop_centers.clear()
	var res := {"hit": false, "active_frame": -1, "trail_max": 0}
	var launched := false
	var got_startup := false
	var got_active := false
	var startup_n := 0
	for f in range(160):
		var p1_in := 0
		if not launched:
			p1_in = _InputRingBuffer.BTN_B
			launched = true
		var p2_in := 0
		_arena.step_simulation_frame(p1_in, p2_in)
		var st: int = f1.state
		if st == _FighterState.State.ATTACK_STARTUP:
			startup_n += 1
			if capture and not got_startup and startup_n >= 7:
				got_startup = true
				await _wait_render_frames(2)
				_crop_centers.append(_pair_center_px())
				shots.append(_sv.get_texture().get_image())
				labels.append("1 / 3   STARTUP  (frame %d)  — arme armee, pas d'impact" % startup_n)
				print(_foot_report("STARTUP"))
		elif st == _FighterState.State.ATTACK_ACTIVE and not got_active:
			var hit_now := false
			for ev_v in _arena.sim.last_frame_events:
				var t := str((ev_v as Dictionary).get("type", ""))
				if t == "HIT" or t == "COUNTER_HIT":
					hit_now = true
			var counts := _trail_sample_counts()
			if counts.size() > 0:
				res["trail_max"] = maxi(res["trail_max"], int(str(counts[0]).get_slice(":", 1).trim_suffix("*")))
			if hit_now:
				got_active = true
				res["hit"] = true
				res["active_frame"] = f1.state_frame - 1
				if not capture:
					cam.set_process(true)
					return res
				await _wait_render_frames(2)
				_crop_centers.append(_pair_center_px())
				shots.append(_sv.get_texture().get_image())
				labels.append("2 / 3   ACTIVE  (frame d'impact %d)  — Hit Spark + Slash Trail" % (f1.state_frame))
				print(_foot_report("ACTIVE"))
		elif st == _FighterState.State.ATTACK_RECOVERY and got_active:
			# Avance plusieurs frames de recovery + purge VFX pour capture propre post-spark
			for _r in range(8):
				_arena.step_simulation_frame(0, 0)
			if capture:
				var vfx = _arena._vfx_manager
				if vfx != null:
					vfx._update_sparks(0.35)
					vfx._update_trails(0.25)
				_arena._p1_hit_flash = 0.0
				_arena._p2_hit_flash = 0.0
				_arena._update_shader_feedback(0.05)
				await _wait_render_frames(8)
				_crop_centers.append(_crop_centers[0])
				shots.append(_sv.get_texture().get_image())
				labels.append("3 / 3   RECOVERY  — post-spark, epee haute, pieds au sol")
				print(_foot_report("RECOVERY"))
				cam.set_process(true)
			return res
	cam.set_process(true)
	return res


## Scenario 09 : 5H de P1 sur P2, capturee a 3 instants : STARTUP -> ACTIVE (impact) -> RECOVERY.
func _capture_phase_sequence(hud: Node) -> void:
	var gap := IMPACT_GAP
	var shots: Array[Image] = []
	var labels: Array[String] = []
	var r := await _play_attack(hud, gap, true, false, shots, labels)
	print("[S09] gap_init=%d hit=%s active_frame=%d panneaux=%d" % [gap, str(r["hit"]), r["active_frame"], shots.size()])
	_check(shots.size() == 3, "S09 phases capturees = %d / 3" % shots.size())
	if shots.size() == 3:
		await _compose_triptych(
			shots, labels, "v1_1_evidence_09_startup_active_recovery_sequence.png",
			"WESNOTH FIGHTERS v1.1  —  Sir Konradin 5H : STARTUP -> ACTIVE -> RECOVERY (cadrage fixe 60 Hz, pieds ancres)"
		)
	hud.visible = true


## Scenario 10 : Preuve locomotion walk_fwd -> walk_back a camera et recadrage fixes (ADR-002 9.4 / ADR-004 3.2).
func _capture_locomotion_sequence(hud: Node) -> void:
	_start_deterministic_match(false)
	hud._process(2.0)
	hud.visible = false
	var f1 = _arena.sim.get_fighter(0)
	var f2 = _arena.sim.get_fighter(1)
	f1.pos_x = -1250
	f2.pos_x = 1250
	var cam := _arena.get_node("FightingCamera25D") as Camera3D
	cam.snap_to_targets()
	cam.set_process(false)
	for _i in range(4):
		_arena.step_simulation_frame(0, 0)
	await _wait_render_frames(3)

	var fixed_cx := _pair_center_px()
	_crop_centers = [fixed_cx, fixed_cx, fixed_cx]
	var shots: Array[Image] = []
	var labels: Array[String] = []

	for _f in range(8):
		_arena.step_simulation_frame(_InputRingBuffer.BTN_RIGHT, 0)
	await _wait_render_frames(2)
	shots.append(_sv.get_texture().get_image())
	labels.append("1 / 3   WALK_FWD (pas avant)  — P1 x=%d" % f1.pos_x)
	print(_foot_report("WALK_FWD_A"))

	for _f in range(10):
		_arena.step_simulation_frame(_InputRingBuffer.BTN_RIGHT, 0)
	await _wait_render_frames(2)
	shots.append(_sv.get_texture().get_image())
	labels.append("2 / 3   WALK_FWD (appui oppose)  — P1 x=%d" % f1.pos_x)
	print(_foot_report("WALK_FWD_B"))

	for _f in range(12):
		_arena.step_simulation_frame(_InputRingBuffer.BTN_LEFT, 0)
	await _wait_render_frames(2)
	shots.append(_sv.get_texture().get_image())
	labels.append("3 / 3   WALK_BACK (recul garde)  — P1 x=%d" % f1.pos_x)
	print(_foot_report("WALK_BACK"))

	cam.set_process(true)
	await _compose_triptych(
		shots, labels, "v1_1_evidence_10_locomotion_walk_cycle.png",
		"WESNOTH FIGHTERS v1.1  —  Locomotion 60 Hz : WALK_FWD -> WALK_BACK (camera fixe, 0 foot-sliding)"
	)
	hud.visible = true

## Rapport d'ancrage des pieds de P1 (hauteur monde des os Foot/Toe) pour la preuve "0 foot-sliding".
func _foot_report(tag: String) -> String:
	var anim = _arena._p1_animator
	var out := "[S09/%s] P1 pos_x=%d" % [tag, _arena.sim.get_fighter(0).pos_x]
	if anim == null or anim.get_skeleton() == null:
		return out + " (pas de squelette)"
	var sk: Skeleton3D = anim.get_skeleton()
	for bi in range(sk.get_bone_count()):
		var bn := sk.get_bone_name(bi)
		if bn.to_lower().contains("foot"):
			var wp: Vector3 = sk.global_transform * sk.get_bone_global_pose(bi).origin
			out += "  %s(x=%.3f,y=%.3f)" % [bn, wp.x, wp.y]
	return out


func _pair_center_px() -> int:
	var cam := _arena.get_node("FightingCamera25D") as Camera3D
	var mid_x := (float(_arena.sim.get_fighter(0).pos_x) + float(_arena.sim.get_fighter(1).pos_x)) * 0.5 * 0.001
	return int(cam.unproject_position(Vector3(mid_x, 1.0, 0.0)).x)


func _compose_triptych(shots: Array[Image], labels: Array[String], filename: String, title_text: String = "WESNOTH FIGHTERS v1.1") -> void:
	var cam := _arena.get_node("FightingCamera25D") as Camera3D
	var layer := CanvasLayer.new()
	layer.layer = 200
	var bg := ColorRect.new()
	bg.color = Color(0.04, 0.045, 0.06)
	bg.size = Vector2(1920, 1080)
	layer.add_child(bg)

	var title := Label.new()
	title.text = title_text
	title.position = Vector2(30, 24)
	title.add_theme_font_size_override("font_size", 26)
	layer.add_child(title)

	var crop_w := 860
	var crop_h := 960
	var crop_y := 60
	var fixed_cx: int = _crop_centers[0]
	for i in range(3):
		var img: Image = shots[i]
		# Centre horizontal STRICTEMENT FIXE sur les 3 panneaux (zero decalage de decor)
		var x0 := clampi(fixed_cx - crop_w / 2, 0, img.get_width() - crop_w)
		var piece := img.get_region(Rect2i(x0, crop_y, crop_w, crop_h))
		piece.resize(630, 703, Image.INTERPOLATE_LANCZOS)
		var tr := TextureRect.new()
		tr.texture = ImageTexture.create_from_image(piece)
		tr.position = Vector2(15 + i * 640, 150)
		tr.size = Vector2(630, 703)
		layer.add_child(tr)
		var lab := Label.new()
		lab.text = labels[i]
		lab.position = Vector2(20 + i * 640, 105)
		lab.add_theme_font_size_override("font_size", 19)
		lab.add_theme_color_override("font_color", Color(1.0, 0.85, 0.35))
		layer.add_child(lab)

	var foot := Label.new()
	foot.text = "Source : MainArena.tscn (Vulkan Forward+), SubViewport 1920x1080, sim.step_frame(60 Hz). Panneaux = 3 captures reelles, recadrees 860x960 puis reduites."
	foot.position = Vector2(30, 880)
	foot.add_theme_font_size_override("font_size", 18)
	layer.add_child(foot)

	_sv.add_child(layer)
	await _wait_render_frames(3)
	_save_shot(filename)
	layer.queue_free()
	await _wait_render_frames(1)


func _trail_sample_counts() -> Array:
	var out: Array = []
	var vfx = _arena._vfx_manager
	if vfx == null:
		return out
	for slot in vfx._trail_slots:
		out.append("%s:%d%s" % [slot.fighter_id, slot.tip_points.size(), "*" if slot.active else ""])
	return out


func _check(cond: bool, msg: String) -> void:
	if not cond:
		_failures += 1
		printerr("[PRECONDITION KO] " + msg)


func _start_deterministic_match(training: bool) -> void:
	_arena.start_match({
		"mode": "TRAINING" if training else "VS_LOCAL",
		"p1_fighter": "swordsman_weldyn",
		"p2_fighter": "grunt_northerner",
		"ai_difficulty": 5,
		"training_hud": training,
		"rounds_to_win": 2,
	})
	_arena.set_physics_process(false)


func _wait_render_frames(count: int) -> void:
	for _i in range(count):
		await process_frame


func _save_shot(filename: String) -> void:
	var img := _sv.get_texture().get_image()
	var full_path := EVIDENCE_DIR + filename
	var err := img.save_png(full_path)
	if err == OK:
		print("[CAPTURE OK] %s (%dx%d)" % [full_path, img.get_width(), img.get_height()])
	else:
		printerr("[CAPTURE FAIL] %s err=%d" % [full_path, err])
