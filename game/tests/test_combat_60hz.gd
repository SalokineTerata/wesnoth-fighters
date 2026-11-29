extends SceneTree

## Suite de tests unitaires headless 60 Hz pour Wesnoth Fighters (ADR-001 & ADR-004).
## Execution : godot_console.exe --headless --path D:\dev\wesnoth-fighters\game --script res://tests/test_combat_60hz.gd

const _FixedMath = preload("res://scripts/combat/FixedMath.gd")
const _FixedAABB2D = preload("res://scripts/combat/FixedAABB2D.gd")
const _InputRingBuffer = preload("res://scripts/combat/InputRingBuffer.gd")
const _FighterState = preload("res://scripts/combat/FighterState.gd")
const _CombatSimulation60Hz = preload("res://scripts/combat/CombatSimulation60Hz.gd")

const SWORDSMAN_JSON: String = "res://data/fighters/swordsman_weldyn.json"
const GRUNT_JSON: String = "res://data/fighters/grunt_northerner.json"

var _failures: int = 0
var _passes: int = 0


func _init() -> void:
	print("=== WESNOTH FIGHTERS — TEST SUITE COMBAT 60 HZ ===")
	_run_all()
	print("=== RESUME : %d PASS | %d FAIL ===" % [_passes, _failures])
	quit(1 if _failures > 0 else 0)


func _assert(cond: bool, label: String) -> void:
	if cond:
		_passes += 1
		print("[PASS] " + label)
	else:
		_failures += 1
		printerr("[FAIL] " + label)


func _new_sim(p1_path: String = SWORDSMAN_JSON, p2_path: String = GRUNT_JSON) -> _CombatSimulation60Hz:
	var sim := _CombatSimulation60Hz.new()
	var ok: bool = sim.setup_match(p1_path, p2_path, 0xCAFEBABE)
	if not ok:
		_failures += 1
		printerr("[FAIL] Chargement JSON combattants echoue")
	return sim


func _feed_motion(sim: _CombatSimulation60Hz, slot: int, numpads: Array, final_btn: int, facing: int) -> void:
	for i in range(numpads.size()):
		var btn: int = final_btn if (i == numpads.size() - 1) else 0
		var mask: int = _InputRingBuffer.numpad_to_mask(int(numpads[i]), facing, btn)
		if slot == 0:
			sim.step_frame(mask, 0)
		else:
			sim.step_frame(0, mask)


func _run_all() -> void:
	_test_determinism_and_rollback_serialization()
	_test_motion_recognition_and_5f_buffer()
	_test_frame_data_5l_5m_5h_and_dp_armor()
	_test_high_low_mid_guard()
	_test_throw_tech_8f_and_wakeup_5f_invuln()
	_test_anti_infinite_scaling_and_hitstun_decay()
	_test_xbox_controller_first()


func _test_determinism_and_rollback_serialization() -> void:
	var sim_a := _new_sim()
	var sim_b := _new_sim()
	sim_a.set_ai_level(0, 7)
	sim_a.set_ai_level(1, 8)
	sim_b.set_ai_level(0, 7)
	sim_b.set_ai_level(1, 8)

	var all_equal: bool = true
	var snapshot_at_120: Dictionary = {}
	var hash_at_120: int = 0
	var hash_at_240: int = 0

	for f in range(360):
		sim_a.step_frame(-1, -1)
		sim_b.step_frame(-1, -1)
		if sim_a.compute_state_hash() != sim_b.compute_state_hash():
			all_equal = false
			break
		if f == 120:
			snapshot_at_120 = sim_a.serialize_state()
			hash_at_120 = sim_a.compute_state_hash()
		elif f == 240:
			hash_at_240 = sim_a.compute_state_hash()

	_assert(all_equal, "Determinisme bit-exact entre 2 simulations paralleles (360 frames IA vs IA)")

	# Test Rollback : restaurer l'etat a la frame 120 puis re-simuler jusqu'a 240
	sim_b.deserialize_state(snapshot_at_120)
	var restored_hash_120: int = sim_b.compute_state_hash()
	for _i in range(120):
		sim_b.step_frame(-1, -1)
	var replayed_hash_240: int = sim_b.compute_state_hash()

	_assert(
		restored_hash_120 == hash_at_120 and replayed_hash_240 == hash_at_240,
		"Serialisation / Deserialisation + Rollback bit-exact (hash frame 120 & 240)"
	)


func _test_motion_recognition_and_5f_buffer() -> void:
	# Test reconnaissance 236, 623, 214, 236236 pour facing +1 et facing -1
	var buf := _InputRingBuffer.new()
	for facing in [1, -1]:
		buf.clear()
		for d in [2, 3, 6]:
			buf.push_frame(_InputRingBuffer.numpad_to_mask(d, facing, _InputRingBuffer.BTN_HP if d == 6 else 0), facing)
		_assert(buf.detect_motion("236", facing, 0), "Reconnaissance motion 236 (QCF) facing=%d" % facing)

		buf.clear()
		for d in [6, 2, 3]:
			buf.push_frame(_InputRingBuffer.numpad_to_mask(d, facing, _InputRingBuffer.BTN_HP if d == 3 else 0), facing)
		_assert(buf.detect_motion("623", facing, 0), "Reconnaissance motion 623 (DP) facing=%d" % facing)

		buf.clear()
		for d in [2, 1, 4]:
			buf.push_frame(_InputRingBuffer.numpad_to_mask(d, facing, _InputRingBuffer.BTN_MP if d == 4 else 0), facing)
		_assert(buf.detect_motion("214", facing, 0), "Reconnaissance motion 214 (QCB) facing=%d" % facing)

		buf.clear()
		for d in [2, 3, 6, 2, 3, 6]:
			buf.push_frame(_InputRingBuffer.numpad_to_mask(d, facing, _InputRingBuffer.BTN_HP if d == 6 else 0), facing)
		_assert(buf.detect_motion("236236", facing, 0), "Reconnaissance motion 236236 (Super) facing=%d" % facing)

	# Test execution reelle dans la simulation + Input Buffer 5 frames (ADR-004)
	var sim := _new_sim()
	var f1: _FighterState = sim.get_fighter(0)
	f1.meter = 1000
	_feed_motion(sim, 0, [2, 3, 6], _InputRingBuffer.BTN_HP, 1)
	_assert(f1.current_move_id == "236H", "Execution Fente Solaire de Weldyn (236H) dans CombatSimulation60Hz")

	# Reinitialiser et tester 623H
	sim.reset_round()
	_feed_motion(sim, 0, [6, 2, 3], _InputRingBuffer.BTN_HP, 1)
	_assert(f1.current_move_id == "623H", "Execution Garde Montante d'Halstead (623H) dans CombatSimulation60Hz")

	# Reinitialiser et tester Super 236236H
	sim.reset_round()
	f1.meter = 1000
	_feed_motion(sim, 0, [2, 3, 6, 2, 3, 6], _InputRingBuffer.BTN_HP, 1)
	_assert(f1.current_move_id == "236236H" and f1.meter == 0, "Execution Super 236236H (Jugement de la Couronne)")

	# Reinitialiser et tester Grashnak 214H (Charge de Loup Noir)
	sim.reset_round()
	_feed_motion(sim, 1, [2, 1, 4], _InputRingBuffer.BTN_HP, -1)
	_assert(sim.get_fighter(1).current_move_id == "214H", "Execution Charge de Loup Noir (214H) pour Grashnak facing=-1")

	# Test Input Buffer 5 frames : P1 whiff 5L et presse 5M 3 frames avant la fin du recovery
	sim.reset_round()
	sim.step_frame(_InputRingBuffer.BTN_LP, 0) # frame 1 de 5L (startup 4, active 3, recovery 7 -> total 13f)
	for _i in range(9):
		sim.step_frame(0, 0)
	# Ici on est a 3 frames de la fin du recovery ; on appuie MP maintenant et on relache ensuite
	sim.step_frame(_InputRingBuffer.BTN_MP, 0)
	for _i in range(4):
		sim.step_frame(0, 0)
	_assert(f1.current_move_id == "5M", "Input Buffer 5 frames (ADR-004) : 5M buffere en recovery sort frame 1 de IDLE")


func _test_frame_data_5l_5m_5h_and_dp_armor() -> void:
	var sim := _new_sim()
	var f1: _FighterState = sim.get_fighter(0)
	var f2: _FighterState = sim.get_fighter(1)

	# Rapprocher les combattants a portee de 5L (distance 600)
	f1.pos_x = -300
	f2.pos_x = 300

	# Verifier 5L : startup 4 (touche a la frame 4)
	sim.step_frame(_InputRingBuffer.BTN_LP, 0) # f1: ATTACK_STARTUP state_frame=1
	sim.step_frame(0, 0) # f2: startup 2
	sim.step_frame(0, 0) # f3: startup 3
	_assert(f1.state == _FighterState.State.ATTACK_STARTUP and f2.hp == f2.max_hp, "5L pas encore actif avant frame 4")
	sim.step_frame(0, 0) # f4: devient ATTACK_ACTIVE et touche !
	_assert(f1.state == _FighterState.State.ATTACK_ACTIVE and f2.hp == f2.max_hp - 400 and f1.hitstop_frames == 6,
		"5L frame-data exacte : actif frame 4, 400 dmg, hitstop 6f")

	# Laisser recuperer et verifier 5M (startup 7, 700 dmg, hitstop 10f)
	for _i in range(40):
		sim.step_frame(0, 0)
	f1.pos_x = -400
	f2.pos_x = 400
	sim.step_frame(_InputRingBuffer.BTN_MP, 0)
	for _i in range(5):
		sim.step_frame(0, 0)
	_assert(f1.state == _FighterState.State.ATTACK_STARTUP, "5M encore en startup a frame 6")
	sim.step_frame(0, 0) # frame 7
	_assert(f1.state == _FighterState.State.ATTACK_ACTIVE and f1.hitstop_frames == 10,
		"5M frame-data exacte : actif frame 7, hitstop 10f")

	# Verifier 5H (startup 11, hitstop 14f)
	for _i in range(50):
		sim.step_frame(0, 0)
	f1.pos_x = -450
	f2.pos_x = 450
	sim.step_frame(_InputRingBuffer.BTN_HP, 0)
	for _i in range(9):
		sim.step_frame(0, 0)
	_assert(f1.state == _FighterState.State.ATTACK_STARTUP, "5H encore en startup a frame 10")
	sim.step_frame(0, 0) # frame 11
	_assert(f1.state == _FighterState.State.ATTACK_ACTIVE and f1.hitstop_frames == 14,
		"5H frame-data exacte : actif frame 11, hitstop 14f")

	# Verifier invulnerabilite 623H frames 1-6 contre attaque adverse
	sim.reset_round()
	f1.pos_x = -350
	f2.pos_x = 350
	# P2 lance 5L (actif frame 4). P1 lance 623H de sorte que frame 4 de P2 tombe dans frames 1-6 de 623H
	sim.step_frame(_InputRingBuffer.numpad_to_mask(6, 1), _InputRingBuffer.BTN_LP) # P2 frame 1
	sim.step_frame(_InputRingBuffer.numpad_to_mask(2, 1), 0)                      # P2 frame 2
	sim.step_frame(_InputRingBuffer.numpad_to_mask(3, 1, _InputRingBuffer.BTN_HP), 0) # P1 frame 1 de 623H, P2 frame 3
	sim.step_frame(0, 0) # P1 frame 2 de 623H (invuln [1..6]), P2 frame 4 (5L actif !)
	_assert(f1.hp == f1.max_hp and f1.state == _FighterState.State.ATTACK_STARTUP,
		"623H invulnerable frames 1-6 esquive le 5L actif adverse")

	# Verifier Armure sur Grashnak 214H (armor frames [3..17])
	sim.reset_round()
	f1.pos_x = -380
	f2.pos_x = 380
	sim.step_frame(0, _InputRingBuffer.numpad_to_mask(2, -1))
	sim.step_frame(0, _InputRingBuffer.numpad_to_mask(1, -1))
	sim.step_frame(_InputRingBuffer.BTN_LP, _InputRingBuffer.numpad_to_mask(4, -1, _InputRingBuffer.BTN_HP)) # P1 5L f1, P2 214H f1
	for _i in range(3):
		sim.step_frame(0, 0) # P1 5L actif a f4, P2 214H en f4 (armure active [3..17])
	_assert(f2.state == _FighterState.State.ATTACK_STARTUP and f2.armor_hits_remaining == 1,
		"Grashnak 214H absorbe 1 coup par Armure sans passer en HITSTUN")


func _test_high_low_mid_guard() -> void:
	var sim := _new_sim()
	var f1: _FighterState = sim.get_fighter(0)
	var f2: _FighterState = sim.get_fighter(1)

	# 1. LOW (2L) bat Garde Debout (4)
	f1.pos_x = -350
	f2.pos_x = 350
	var guard_stand_p2: int = _InputRingBuffer.numpad_to_mask(4, -1)
	var crouch_lp_p1: int = _InputRingBuffer.numpad_to_mask(2, 1, _InputRingBuffer.BTN_LP)
	sim.step_frame(crouch_lp_p1, guard_stand_p2)
	for _i in range(6):
		sim.step_frame(0, guard_stand_p2)
	_assert(f2.state == _FighterState.State.HITSTUN and f2.hp < f2.max_hp,
		"Garde haute/basse : attaque LOW (2L) bat la garde debout (4)")

	# 2. LOW (2L) est bloquee par Garde Basse (1)
	sim.reset_round()
	f1.pos_x = -350
	f2.pos_x = 350
	var guard_crouch_p2: int = _InputRingBuffer.numpad_to_mask(1, -1)
	sim.step_frame(crouch_lp_p1, guard_crouch_p2)
	for _i in range(6):
		sim.step_frame(0, guard_crouch_p2)
	_assert(f2.state == _FighterState.State.BLOCKSTUN_CROUCH and f2.hp == f2.max_hp,
		"Garde haute/basse : attaque LOW (2L) bloquee par la garde basse (1)")

	# 3. HIGH (Grashnak 236M Fendoir overhead) bat Garde Basse (1)
	sim.reset_round()
	f1.pos_x = -380
	f2.pos_x = 380
	var guard_crouch_p1: int = _InputRingBuffer.numpad_to_mask(1, 1)
	sim.step_frame(guard_crouch_p1, _InputRingBuffer.numpad_to_mask(2, -1))
	sim.step_frame(guard_crouch_p1, _InputRingBuffer.numpad_to_mask(3, -1))
	sim.step_frame(guard_crouch_p1, _InputRingBuffer.numpad_to_mask(6, -1, _InputRingBuffer.BTN_MP))
	for _i in range(20):
		sim.step_frame(guard_crouch_p1, 0)
	_assert(f1.state == _FighterState.State.HITSTUN and f1.hp < f1.max_hp,
		"Garde haute/basse : attaque HIGH (236M overhead) bat la garde basse (1)")

	# 4. HIGH (Grashnak 236M) est bloquee par Garde Debout (4)
	sim.reset_round()
	f1.pos_x = -380
	f2.pos_x = 380
	var guard_stand_p1: int = _InputRingBuffer.numpad_to_mask(4, 1)
	sim.step_frame(guard_stand_p1, _InputRingBuffer.numpad_to_mask(2, -1))
	sim.step_frame(guard_stand_p1, _InputRingBuffer.numpad_to_mask(3, -1))
	sim.step_frame(guard_stand_p1, _InputRingBuffer.numpad_to_mask(6, -1, _InputRingBuffer.BTN_MP))
	for _i in range(20):
		sim.step_frame(guard_stand_p1, 0)
	_assert(f1.state == _FighterState.State.BLOCKSTUN_STAND,
		"Garde haute/basse : attaque HIGH (236M overhead) bloquee par la garde debout (4)")

	# 5. MID (5M) bloquee par Garde Debout (4) ET Garde Basse (1)
	sim.reset_round()
	f1.pos_x = -350
	f2.pos_x = 350
	sim.step_frame(_InputRingBuffer.BTN_MP, guard_crouch_p2)
	for _i in range(8):
		sim.step_frame(0, guard_crouch_p2)
	_assert(f2.state == _FighterState.State.BLOCKSTUN_CROUCH and f2.hp == f2.max_hp,
		"Garde haute/basse : attaque MID (5M) bloquee par la garde basse (1)")


func _test_throw_tech_8f_and_wakeup_5f_invuln() -> void:
	# A. Choppe reussie sans tech (fenetre 8f expire)
	var sim := _new_sim()
	var f1: _FighterState = sim.get_fighter(0)
	var f2: _FighterState = sim.get_fighter(1)
	f1.pos_x = -350
	f2.pos_x = 350

	sim.step_frame(_InputRingBuffer.BTN_LP | _InputRingBuffer.BTN_LK, 0) # f1: THROW_STARTUP f1
	for _i in range(4):
		sim.step_frame(0, 0) # f5: choppe connecte -> f2.being_thrown = true, tech_timer = 8
	_assert(f2.being_thrown and f2.throw_tech_timer == 8, "Choppe startup 5f connecte et ouvre fenetre tech 8f")

	for _i in range(8):
		sim.step_frame(0, 0)
	_assert(f2.hp == f2.max_hp - 1100 and f2.state == _FighterState.State.KNOCKDOWN,
		"Sans Tech Break dans les 8f, la choppe projette et inflige 1100 dmg + KNOCKDOWN")

	# B. Tech Break sur frame 7 de la fenetre 8f
	sim.reset_round()
	f1.pos_x = -350
	f2.pos_x = 350
	sim.step_frame(_InputRingBuffer.BTN_LP | _InputRingBuffer.BTN_MP, 0) # L+M shortcut
	for _i in range(4):
		sim.step_frame(0, 0)
	# Attendre 6 frames sans tech puis presser Throw a la 7eme frame de la fenetre
	for _i in range(6):
		sim.step_frame(0, 0)
	sim.step_frame(0, _InputRingBuffer.BTN_THROW)
	_assert(f1.state == _FighterState.State.THROW_TECH and f2.state == _FighterState.State.THROW_TECH and f2.hp == f2.max_hp,
		"Dechoppe (Tech Break) validee a la frame 7/8 : 0 degats + etat THROW_TECH")

	# C. Verification anti-tick-throw en BLOCKSTUN et 5 frames post-blockstun
	sim.reset_round()
	f1.pos_x = -350
	f2.pos_x = 350
	var guard_p2: int = _InputRingBuffer.numpad_to_mask(4, -1)
	sim.step_frame(_InputRingBuffer.BTN_LP, guard_p2) # 5L bloque (blockstun 11f, hitstop 6f)
	for _i in range(3):
		sim.step_frame(0, guard_p2)
	# P2 est maintenant en hitstop puis BLOCKSTUN_STAND ; attendre sortie de hitstop et tester can_be_thrown()
	for _i in range(10):
		sim.step_frame(0, 0)
	_assert(f2.state == _FighterState.State.BLOCKSTUN_STAND and not f2.can_be_thrown(),
		"Anti-tick-throw : impossible de chopper pendant BLOCKSTUN")

	# Avancer jusqu'au premier tick ou P2 sort de BLOCKSTUN_STAND
	var safety: int = 0
	while f2.state == _FighterState.State.BLOCKSTUN_STAND and safety < 30:
		sim.step_frame(0, 0)
		safety += 1
	_assert(f2.throw_invuln_frames == 4 or f2.throw_invuln_frames == 5,
		"Protection post-blockstun active (%d frames restantes apres 1ere frame de sortie)" % f2.throw_invuln_frames)
	# Note : sur la frame meme de sortie, throw_invuln est mis a 5 puis decremente a 4 en fin de frame,
	# donc il a bloque la choppe sur la frame de sortie + 4 frames suivantes = 5 frames totales !
	# Verifions exactement avec une tentative de choppe pendant cette fenetre :
	sim.reset_round()
	f1.pos_x = -350
	f2.pos_x = 350
	sim.step_frame(_InputRingBuffer.BTN_LP, guard_p2)
	# Attendre jusqu'a etre a exactement 4 frames de la sortie de blockstun puis lancer choppe (startup 5f)
	while f2.state != _FighterState.State.BLOCKSTUN_STAND:
		sim.step_frame(0, guard_p2)
	while f2.stun_frames_remaining > 2:
		sim.step_frame(0, 0)
	# Ici stun_frames_remaining <= 2 : P1 lance throw (startup 5f) qui arrive a frame +3 post-blockstun -> doit WHIFF !
	sim.step_frame(_InputRingBuffer.BTN_THROW, 0)
	for _i in range(5):
		sim.step_frame(0, 0)
	_assert(not f2.being_thrown and f2.hp == f2.max_hp,
		"Anti-tick-throw : choppe dans les 5 frames post-blockstun echoue (0 tick-throw)")

	# D. Protection Wakeup 5 frames post-wakeup
	sim.reset_round()
	f1.pos_x = -350
	f2.pos_x = 350
	f2.state = _FighterState.State.WAKEUP
	f2.state_frame = 0
	f2.state_duration = 10
	# Avancer 7 frames (il reste 3 frames de wakeup), puis lancer choppe startup 5f -> arrive frame 2 post-wakeup -> doit WHIFF !
	for _i in range(7):
		sim.step_frame(0, 0)
	sim.step_frame(_InputRingBuffer.BTN_THROW, 0)
	for _i in range(5):
		sim.step_frame(0, 0)
	_assert(not f2.being_thrown and f2.hp == f2.max_hp,
		"Anti-vortex Wakeup : choppe dans les 5 frames post-wakeup echoue")

	# Verifier qu'apres expiration des 5 frames (frame 6+), la choppe reussit bien
	for _i in range(30):
		sim.step_frame(0, 0)
	f1.pos_x = -350
	f2.pos_x = 350
	sim.step_frame(_InputRingBuffer.BTN_THROW, 0)
	for _i in range(4):
		sim.step_frame(0, 0)
	_assert(f2.being_thrown, "Choppe reussit normalement une fois l'invulnerabilite 5f expiree")


func _test_anti_infinite_scaling_and_hitstun_decay() -> void:
	# 1. Boucle reelle de spam 5L au coin : Hitstun Decay doit casser l'infinite naturellement (< 12 hits)
	var sim := _new_sim()
	var f1: _FighterState = sim.get_fighter(0)
	var f2: _FighterState = sim.get_fighter(1)
	f1.pos_x = -350
	f2.pos_x = 350

	var max_combo_reached: int = 0
	var combo_dropped_naturally: bool = false
	var saw_combo_start: bool = false

	for _frame in range(400):
		var inp: int = 0
		if f1.state == _FighterState.State.IDLE or f1.state == _FighterState.State.ATTACK_RECOVERY:
			inp = _InputRingBuffer.BTN_LP
		# Maintenir la portee pour tenter de forcer un loop infini
		if f2.pos_x - f1.pos_x > 700:
			f2.pos_x = f1.pos_x + 650
		sim.step_frame(inp, 0)
		if f2.combo_count > 0:
			saw_combo_start = true
		max_combo_reached = _FixedMath.max_i(max_combo_reached, f2.combo_count)
		if saw_combo_start and f2.combo_count == 0 and f2.state == _FighterState.State.IDLE:
			combo_dropped_naturally = true
			break

	_assert(
		combo_dropped_naturally and max_combo_reached <= 10,
		"Plafond Anti-Infinite (Hitstun Decay) casse le loop 5L naturellement (max_combo=%d)" % max_combo_reached
	)

	# 2. Verification du Damage Scaling (100% -> 90% -> 80% -> ... -> plancher 20%) et Knockdown force
	var sim_scale := _new_sim()
	var s1: _FighterState = sim_scale.get_fighter(0)
	var s2: _FighterState = sim_scale.get_fighter(1)
	var scales_chain: Array = []
	var forced_knockdown: bool = false

	for hit_idx in range(12):
		s1.pos_x = -350
		s2.pos_x = 350
		s1.state = _FighterState.State.IDLE
		s1.current_move_id = ""
		s1.hitstop_frames = 0
		s2.hitstop_frames = 0
		if s2.state == _FighterState.State.KNOCKDOWN:
			forced_knockdown = true
			break
		if hit_idx > 0:
			s2.state = _FighterState.State.HITSTUN
			s2.stun_frames_remaining = 30
		sim_scale.step_frame(_InputRingBuffer.BTN_LP, 0)
		for _t in range(4):
			sim_scale.step_frame(0, 0)
			for ev in sim_scale.last_frame_events:
				if ev.get("type", "") == "HIT" or ev.get("type", "") == "COUNTER_HIT":
					scales_chain.append(int(ev.get("scale_pct", 100)))
		if s2.state == _FighterState.State.KNOCKDOWN:
			forced_knockdown = true
			break

	_assert(
		scales_chain.size() >= 10 and scales_chain[0] == 100 and scales_chain[1] == 90 and scales_chain[2] == 80 and scales_chain[8] == 20 and scales_chain[9] == 20 and forced_knockdown,
		"Damage Scaling 100->90->80..20%% + Knockdown force anti-infinite (observe: %s)" % str(scales_chain)
	)


func _test_xbox_controller_first() -> void:
	var sim := _new_sim()
	var f1: _FighterState = sim.get_fighter(0)
	var f2: _FighterState = sim.get_fighter(1)

	# 1. Verifier que tous les coups JSON exposent xbox_input et format_xbox_notation()
	var all_json_xbox_ok: bool = true
	for fighter in [f1, f2]:
		var moves: Dictionary = fighter.data.get("moves", {})
		for mid in moves.keys():
			var m: Dictionary = moves[mid] as Dictionary
			var xi: String = str(m.get("xbox_input", ""))
			if xi.is_empty():
				all_json_xbox_ok = false
	_assert(all_json_xbox_ok, "Tous les coups JSON exposent le champ xbox_input en langage Manette Xbox")

	_assert(
		_CombatSimulation60Hz.format_xbox_notation("5L") == "Neutre + X (Rapide)"
		and _CombatSimulation60Hz.format_xbox_notation("throw") == "LB (ou X + A)"
		and _CombatSimulation60Hz.format_xbox_notation("236236H") == "RT (ou ↓ ↘ → ↓ ↘ → + B / RT)"
		and sim.get_move_xbox_notation(0, "623H") == "→ ↓ ↘ + B (ou ↑ + A)",
		"format_xbox_notation() et get_move_xbox_notation() conformes au standard Xbox"
	)

	# 2. BTN_X / BTN_Y / BTN_B
	sim.step_frame(_InputRingBuffer.BTN_X, 0)
	_assert(f1.current_move_id == "5L", "Manette Xbox BTN_X declenche 5L")
	sim.reset_round()
	sim.step_frame(_InputRingBuffer.BTN_Y, 0)
	_assert(f1.current_move_id == "5M", "Manette Xbox BTN_Y declenche 5M")
	sim.reset_round()
	sim.step_frame(_InputRingBuffer.BTN_B, 0)
	_assert(f1.current_move_id == "5H", "Manette Xbox BTN_B declenche 5H")

	# 3. Raccourcis BTN_A : →+A = 236M, ↑+A = 623M (Konradin), ←+A = 214M (Grashnak)
	sim.reset_round()
	sim.step_frame(_InputRingBuffer.numpad_to_mask(6, 1, _InputRingBuffer.BTN_A), 0)
	_assert(f1.current_move_id == "236M", "Raccourci Xbox → + A declenche 236M (Fente Solaire)")

	sim.reset_round()
	sim.step_frame(_InputRingBuffer.numpad_to_mask(8, 1, _InputRingBuffer.BTN_A), 0)
	_assert(f1.current_move_id == "623M", "Raccourci Xbox ↑ + A declenche 623M (Garde Montante d'Halstead)")

	sim.reset_round()
	sim.step_frame(0, _InputRingBuffer.numpad_to_mask(4, -1, _InputRingBuffer.BTN_A))
	_assert(f2.current_move_id == "214M", "Raccourci Xbox ← + A declenche 214M (Charge de Loup Noir)")

	# 4. Choppe Xbox : BTN_LB et X + A
	sim.reset_round()
	sim.step_frame(_InputRingBuffer.BTN_LB, 0)
	_assert(f1.state == _FighterState.State.THROW_STARTUP, "Raccourci Xbox BTN_LB declenche THROW_STARTUP")

	sim.reset_round()
	sim.step_frame(_InputRingBuffer.BTN_X | _InputRingBuffer.BTN_A, 0)
	_assert(f1.state == _FighterState.State.THROW_STARTUP, "Raccourci Xbox X + A declenche THROW_STARTUP")

	# 5. Super Art Xbox : BTN_RT
	sim.reset_round()
	f1.meter = 1000
	sim.step_frame(_InputRingBuffer.BTN_RT, 0)
	_assert(f1.current_move_id == "236236H" and f1.meter == 0, "Raccourci Xbox BTN_RT declenche Super Art 236236H")

	# 6. Macro Dash / Garde BTN_RB + Taunt BTN_LT
	sim.reset_round()
	sim.step_frame(_InputRingBuffer.BTN_RB, 0)
	_assert(f1.state == _FighterState.State.DASH_FWD, "Macro Xbox BTN_RB declenche DASH_FWD")

	sim.reset_round()
	sim.step_frame(_InputRingBuffer.numpad_to_mask(4, 1, _InputRingBuffer.BTN_RB), 0)
	_assert(f1.state == _FighterState.State.BACKDASH, "Macro Xbox ← + BTN_RB declenche BACKDASH")

	sim.reset_round()
	sim.step_frame(_InputRingBuffer.BTN_LT, 0)
	var saw_taunt: bool = false
	for ev in sim.last_frame_events:
		if ev.get("type", "") == "TAUNT":
			saw_taunt = true
	_assert(saw_taunt, "Bouton Xbox BTN_LT emet l'evenement TAUNT")
