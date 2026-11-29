class_name CombatSimulation60Hz
extends RefCounted

## Cœur de simulation de combat FGC 100% deterministe a 60 Hz fixes (ADR-001 & ADR-004).
## Decouple de Jolt Physics et de Node3D. Entierement serialisable pour Rollback Netcode.

const _FixedMath = preload("res://scripts/combat/FixedMath.gd")
const _FixedAABB2D = preload("res://scripts/combat/FixedAABB2D.gd")
const _InputRingBuffer = preload("res://scripts/combat/InputRingBuffer.gd")
const _FighterState = preload("res://scripts/combat/FighterState.gd")

const ROUND_TIME_FRAMES: int = 99 * 60
const DEFAULT_P1_X: int = -1500
const DEFAULT_P2_X: int = 1500
const KNOCKDOWN_FRAMES: int = 26
const WAKEUP_FRAMES: int = 10
const THROW_TECH_DURATION: int = 18
const THROW_TECH_PUSHBACK: int = 700
const THROW_RECOVERY_AFTER_SLAM: int = 16

var fighters: Array = []
var frame_count: int = 0
var round_timer_frames: int = ROUND_TIME_FRAMES
var round_over: bool = false
var winner_slot: int = -1
var rng_state: int = 0x5EED1001
var ai_levels: Array = [0, 0]
var last_frame_events: Array = []


func _init() -> void:
	fighters = [_FighterState.new(0), _FighterState.new(1)]


func setup_match(p1_json_path: String, p2_json_path: String, p_rng_seed: int = 0x5EED1001) -> bool:
	var f1: _FighterState = fighters[0] as _FighterState
	var f2: _FighterState = fighters[1] as _FighterState
	if not f1.load_from_json(p1_json_path):
		return false
	if not f2.load_from_json(p2_json_path):
		return false
	rng_state = p_rng_seed & 0xFFFFFFFF
	reset_round()
	return true


func setup_match_from_dicts(p1_data: Dictionary, p2_data: Dictionary, p_rng_seed: int = 0x5EED1001) -> void:
	var f1: _FighterState = fighters[0] as _FighterState
	var f2: _FighterState = fighters[1] as _FighterState
	f1.set_character_data(p1_data)
	f2.set_character_data(p2_data)
	rng_state = p_rng_seed & 0xFFFFFFFF
	reset_round()


func reset_round() -> void:
	frame_count = 0
	round_timer_frames = ROUND_TIME_FRAMES
	round_over = false
	winner_slot = -1
	last_frame_events.clear()
	(fighters[0] as _FighterState).meter = 0
	(fighters[1] as _FighterState).meter = 0
	(fighters[0] as _FighterState).reset_for_round(DEFAULT_P1_X, 1)
	(fighters[1] as _FighterState).reset_for_round(DEFAULT_P2_X, -1)


func set_ai_level(slot: int, level: int) -> void:
	if slot >= 0 and slot <= 1:
		ai_levels[slot] = _FixedMath.clamp_i(level, 0, 10)


func get_fighter(slot: int) -> _FighterState:
	return fighters[slot] as _FighterState


func step_frame(p1_input: int = 0, p2_input: int = 0) -> void:
	## Avance exactement d'1 frame (1/60 s). Passer -1 pour laisser l'IA calculer l'entree du slot.
	last_frame_events.clear()
	frame_count += 1

	var in1: int = compute_ai_input(0) if (p1_input < 0 and int(ai_levels[0]) > 0) else (0 if p1_input < 0 else p1_input)
	var in2: int = compute_ai_input(1) if (p2_input < 0 and int(ai_levels[1]) > 0) else (0 if p2_input < 0 else p2_input)

	var f1: _FighterState = fighters[0] as _FighterState
	var f2: _FighterState = fighters[1] as _FighterState

	# 1. Mise a jour du facing uniquement en etats neutres au sol
	_update_facing(f1, f2)
	_update_facing(f2, f1)

	# 2. Enregistrement des inputs dans les tampons circulaires (meme durant hitstop)
	f1.input_buffer.push_frame(in1, f1.facing)
	f2.input_buffer.push_frame(in2, f2.facing)

	# 3. Decompte du timer de round si le round est actif
	if not round_over and round_timer_frames > 0:
		round_timer_frames -= 1
		if round_timer_frames == 0:
			_resolve_time_over(f1, f2)

	# 4. Hitstop & evolution FSM
	var frozen1: bool = f1.hitstop_frames > 0
	var frozen2: bool = f2.hitstop_frames > 0
	if frozen1:
		f1.hitstop_frames -= 1
	if frozen2:
		f2.hitstop_frames -= 1

	# Gestion de la fenetre de dechoppe (8f) avant la FSM standard
	if not frozen1 and f1.being_thrown:
		_process_being_thrown(f1, f2)
	if not frozen2 and f2.being_thrown:
		_process_being_thrown(f2, f1)

	if not frozen1 and not f1.being_thrown:
		_process_fighter_fsm(f1, f2)
	if not frozen2 and not f2.being_thrown:
		_process_fighter_fsm(f2, f1)

	# 5. Resolution des pushboxes & limites d'arene
	_resolve_pushboxes_and_bounds(f1, f2)

	# 6. Resolution des hitbox vs hurtbox (supporte les trades simultanes)
	_resolve_hits(f1, f2)

	# 7. Decompte de l'invulnerabilite post-wakeup / post-stun (exactement 5f apres sortie)
	_tick_post_state_invuln(f1, frozen1)
	_tick_post_state_invuln(f2, frozen2)

	# 8. Verification K.O.
	_check_ko(f1, f2)


func _update_facing(f: _FighterState, opp: _FighterState) -> void:
	if not f.is_turnable():
		return
	if opp.pos_x > f.pos_x:
		f.facing = 1
	elif opp.pos_x < f.pos_x:
		f.facing = -1


func _tick_post_state_invuln(f: _FighterState, frozen: bool) -> void:
	if frozen:
		return
	# Ne decompte pas pendant les etats qui ont eux-memes octroye l'invulnerabilite
	if f.state == _FighterState.State.WAKEUP or f.state == _FighterState.State.KNOCKDOWN:
		return
	if f.state == _FighterState.State.HITSTUN or f.state == _FighterState.State.BLOCKSTUN_STAND or f.state == _FighterState.State.BLOCKSTUN_CROUCH:
		return
	if f.throw_invuln_frames > 0:
		f.throw_invuln_frames -= 1
	if f.strike_invuln_frames > 0:
		f.strike_invuln_frames -= 1


func _process_being_thrown(def: _FighterState, atk: _FighterState) -> void:
	# Fenetre de Tech Break active (8 frames)
	if def.throw_tech_timer > 0:
		if def.input_buffer.is_throw_buffered(1) >= 0:
			_trigger_throw_tech(atk, def)
			return
		def.throw_tech_timer -= 1

	if def.throw_tech_timer <= 0:
		# La dechoppe a echoue -> execution de la projection
		var move: Dictionary = atk.get_move(def.pending_throw_move_id)
		var dmg: int = int(move.get("damage", 1100))
		var meter_gain: int = int(move.get("meter_gain", 100))
		var push: int = int(move.get("pushback_hit", 750))

		def.being_thrown = false
		def.throw_attacker_slot = -1
		def.pending_throw_move_id = ""
		def.hp = _FixedMath.max_i(0, def.hp - dmg)
		def.combo_count = 1
		def.combo_damage_accum = dmg
		def.pos_x += atk.facing * push

		atk.holding_throw_target = false
		atk.meter = _FixedMath.min_i(atk.max_meter, atk.meter + meter_gain)
		atk.state = _FighterState.State.ATTACK_RECOVERY
		atk.state_frame = 0
		atk.state_duration = THROW_RECOVERY_AFTER_SLAM

		if def.hp <= 0:
			def.state = _FighterState.State.KO
			def.state_frame = 0
		else:
			def.state = _FighterState.State.KNOCKDOWN
			def.state_frame = 0
			def.state_duration = KNOCKDOWN_FRAMES

		last_frame_events.append({
			"type": "THROW_SLAM",
			"attacker": atk.slot_index,
			"defender": def.slot_index,
			"damage": dmg,
		})


func _trigger_throw_tech(f1: _FighterState, f2: _FighterState) -> void:
	for f in [f1, f2]:
		var fighter: _FighterState = f as _FighterState
		fighter.being_thrown = false
		fighter.holding_throw_target = false
		fighter.throw_tech_timer = 0
		fighter.throw_attacker_slot = -1
		fighter.pending_throw_move_id = ""
		fighter.current_move_id = ""
		fighter.move_connected = false
		fighter.move_hit_applied = false
		fighter.state = _FighterState.State.THROW_TECH
		fighter.state_frame = 0
		fighter.state_duration = THROW_TECH_DURATION
		fighter.strike_invuln_frames = THROW_TECH_DURATION
		fighter.throw_invuln_frames = THROW_TECH_DURATION + _FixedMath.EXIT_STUN_THROW_INVULN_FRAMES

	f1.pos_x -= f1.facing * (THROW_TECH_PUSHBACK / 2)
	f2.pos_x -= f2.facing * (THROW_TECH_PUSHBACK / 2)

	last_frame_events.append({
		"type": "THROW_TECH",
		"p1": f1.slot_index,
		"p2": f2.slot_index,
	})


func _process_fighter_fsm(f: _FighterState, opp: _FighterState) -> void:
	if f.holding_throw_target:
		return

	f.state_frame += 1

	match f.state:
		_FighterState.State.IDLE, _FighterState.State.WALK_FWD, _FighterState.State.WALK_BACK, _FighterState.State.CROUCH:
			_process_neutral_state(f)

		_FighterState.State.JUMP_PRE:
			if f.state_frame >= f.state_duration:
				_launch_jump(f)

		_FighterState.State.AIRBORNE:
			_process_airborne_state(f)

		_FighterState.State.DASH_FWD:
			f.pos_x += f.facing * f.get_stat("dash_fwd_speed", 140)
			if f.state_frame >= f.state_duration:
				_enter_idle_or_crouch(f)

		_FighterState.State.BACKDASH:
			f.pos_x -= f.facing * f.get_stat("backdash_speed", 125)
			if f.state_frame >= f.state_duration:
				_enter_idle_or_crouch(f)

		_FighterState.State.THROW_STARTUP:
			if f.state_frame >= f.state_duration:
				_attempt_throw(f, opp)

		_FighterState.State.THROW_TECH:
			if f.state_frame >= f.state_duration:
				_enter_idle_or_crouch(f)

		_FighterState.State.ATTACK_STARTUP:
			_apply_move_velocity(f)
			var m: Dictionary = f.get_current_move()
			var startup: int = int(m.get("startup", 5))
			if f.state_frame >= startup:
				f.state = _FighterState.State.ATTACK_ACTIVE
				f.state_frame = 1
				f.state_duration = int(m.get("active", 3))

		_FighterState.State.ATTACK_ACTIVE:
			_apply_move_velocity(f)
			if f.move_connected and _try_cancel_attack(f):
				return
			if f.pos_y > 0:
				var grav: int = f.get_stat("gravity", 11)
				f.vel_y -= grav
				f.pos_x += f.vel_x
				f.pos_y += f.vel_y
				if f.pos_y <= 0:
					_land_fighter(f)
					return
			if f.state_frame >= f.state_duration:
				var m: Dictionary = f.get_current_move()
				f.state = _FighterState.State.ATTACK_RECOVERY
				f.state_frame = 0
				f.state_duration = int(m.get("recovery", 10))

		_FighterState.State.ATTACK_RECOVERY:
			if f.move_connected and _try_cancel_attack(f):
				return
			if f.pos_y > 0:
				var grav: int = f.get_stat("gravity", 11)
				f.vel_y -= grav
				f.pos_x += f.vel_x
				f.pos_y += f.vel_y
				if f.pos_y <= 0:
					_land_fighter(f)
					return
			if f.state_frame >= f.state_duration:
				_enter_idle_or_crouch(f)

		_FighterState.State.BLOCKSTUN_STAND, _FighterState.State.BLOCKSTUN_CROUCH:
			f.stun_frames_remaining -= 1
			if f.stun_frames_remaining <= 0:
				f.throw_invuln_frames = _FixedMath.EXIT_STUN_THROW_INVULN_FRAMES
				_enter_idle_or_crouch(f)

		_FighterState.State.HITSTUN:
			if f.pos_y > 0:
				var grav: int = f.get_stat("gravity", 11)
				f.vel_y -= grav
				f.pos_x += f.vel_x
				f.pos_y += f.vel_y
				if f.pos_y <= 0:
					f.pos_y = 0
					f.vel_x = 0
					f.vel_y = 0
			f.stun_frames_remaining -= 1
			if f.stun_frames_remaining <= 0 and f.pos_y <= 0:
				f.combo_count = 0
				f.combo_damage_accum = 0
				f.throw_invuln_frames = _FixedMath.EXIT_STUN_THROW_INVULN_FRAMES
				_enter_idle_or_crouch(f)

		_FighterState.State.KNOCKDOWN:
			if f.pos_y > 0:
				var grav: int = f.get_stat("gravity", 11)
				f.vel_y -= grav
				f.pos_x += f.vel_x
				f.pos_y += f.vel_y
				if f.pos_y <= 0:
					f.pos_y = 0
					f.vel_x = 0
					f.vel_y = 0
			if f.pos_y <= 0 and f.state_frame >= f.state_duration:
				f.state = _FighterState.State.WAKEUP
				f.state_frame = 0
				f.state_duration = WAKEUP_FRAMES

		_FighterState.State.WAKEUP:
			if f.state_frame >= f.state_duration:
				f.combo_count = 0
				f.combo_damage_accum = 0
				f.throw_invuln_frames = _FixedMath.WAKEUP_THROW_INVULN_FRAMES
				_enter_idle_or_crouch(f)

		_FighterState.State.KO:
			if f.pos_y > 0:
				var grav: int = f.get_stat("gravity", 11)
				f.vel_y -= grav
				f.pos_y += f.vel_y
				if f.pos_y <= 0:
					f.pos_y = 0
					f.vel_y = 0


func _process_neutral_state(f: _FighterState) -> void:
	# 1. Super Art (RT ou 236236 + B/H)
	var super_move: Dictionary = f.get_move("236236H")
	if not super_move.is_empty() and f.meter >= int(super_move.get("meter_cost", 1000)):
		var rt_off: int = f.input_buffer.find_buffered_press(_InputRingBuffer.BTN_RT)
		var super_off: int = f.input_buffer.find_buffered_press(_InputRingBuffer.MASK_H)
		var trigger_super: bool = (rt_off >= 0) or (super_off >= 0 and f.input_buffer.detect_motion("236236", f.facing, super_off))
		if trigger_super:
			f.meter -= int(super_move.get("meter_cost", 1000))
			_start_attack(f, "236236H")
			f.input_buffer.consume_buffer()
			return

	# 2. Choppe (LB, X+A, LP+LK, L+M) — prioritaire avant raccourci Special A
	if f.input_buffer.is_throw_buffered() >= 0 and not f.get_move("throw").is_empty():
		_start_throw(f)
		f.input_buffer.consume_buffer()
		return

	# 3. Coups speciaux — Motions classiques (623 > 236 > 214 + X/Y/B) ou raccourci Xbox BTN_A
	var btn: Dictionary = f.input_buffer.get_buffered_strength()
	var strength: String = str(btn["strength"])
	var btn_off: int = int(btn["offset"])
	if not strength.is_empty():
		if f.input_buffer.detect_motion("623", f.facing, btn_off) and not f.get_move("623" + strength).is_empty():
			_start_attack(f, "623" + strength)
			f.input_buffer.consume_buffer()
			return
		if f.input_buffer.detect_motion("236", f.facing, btn_off) and not f.get_move("236" + strength).is_empty():
			_start_attack(f, "236" + strength)
			f.input_buffer.consume_buffer()
			return
		if f.input_buffer.detect_motion("214", f.facing, btn_off) and not f.get_move("214" + strength).is_empty():
			_start_attack(f, "214" + strength)
			f.input_buffer.consume_buffer()
			return

	var xbox_sp: Dictionary = f.input_buffer.get_buffered_special_shortcut(f.facing)
	var sp_motion: String = str(xbox_sp["motion"])
	if not sp_motion.is_empty():
		var sp_id: String = sp_motion + str(xbox_sp["strength"])
		if not f.get_move(sp_id).is_empty():
			_start_attack(f, sp_id)
			f.input_buffer.consume_buffer()
			return
		# Fallback si le combattant ne possede pas 623 (ex: Grashnak sur ↑+A -> 236M)
		if sp_motion == "623" and not f.get_move("236M").is_empty():
			_start_attack(f, "236M")
			f.input_buffer.consume_buffer()
			return

	# 4. Saut (7 / 8 / 9)
	var dir: int = f.input_buffer.get_current_numpad(f.facing)
	if dir == 7 or dir == 8 or dir == 9:
		f.state = _FighterState.State.JUMP_PRE
		f.state_frame = 0
		f.state_duration = f.get_stat("jump_pre_frames", 4)
		f.jump_dir = 1 if dir == 9 else (-1 if dir == 7 else 0)
		return

	# 5. Dash avant / arriere (double-tap 6,5,6 / 4,5,4 ou macro RB)
	if f.input_buffer.find_buffered_press(_InputRingBuffer.BTN_RB, 1) >= 0:
		f.input_buffer.consume_buffer()
		if dir == 4 or dir == 1:
			f.state = _FighterState.State.BACKDASH
			f.state_frame = 0
			f.state_duration = f.get_stat("backdash_frames", 18)
		else:
			f.state = _FighterState.State.DASH_FWD
			f.state_frame = 0
			f.state_duration = f.get_stat("dash_fwd_frames", 14)
		return
	if _detect_double_tap_dash(f, 6):
		f.state = _FighterState.State.DASH_FWD
		f.state_frame = 0
		f.state_duration = f.get_stat("dash_fwd_frames", 14)
		return
	if _detect_double_tap_dash(f, 4):
		f.state = _FighterState.State.BACKDASH
		f.state_frame = 0
		f.state_duration = f.get_stat("backdash_frames", 18)
		return

	# 6. Provocation (LT)
	if f.input_buffer.find_buffered_press(_InputRingBuffer.BTN_LT, 1) >= 0:
		f.input_buffer.consume_buffer()
		last_frame_events.append({
			"type": "TAUNT",
			"fighter": f.slot_index,
		})

	# 7. Coups normaux au sol (5L/2L/5M/2M/5H/2H -> X/Y/B)
	if not strength.is_empty():
		var is_crouch_dir: bool = (dir == 1 or dir == 2 or dir == 3)
		var move_id: String = ("2" if is_crouch_dir else "5") + strength
		if not f.get_move(move_id).is_empty():
			_start_attack(f, move_id)
			f.input_buffer.consume_buffer()
			return

	# 8. Deplacement neutre
	if dir == 1 or dir == 2 or dir == 3:
		f.state = _FighterState.State.CROUCH
	elif dir == 6:
		f.state = _FighterState.State.WALK_FWD
		f.pos_x += f.facing * f.get_stat("walk_fwd_speed", 60)
	elif dir == 4:
		f.state = _FighterState.State.WALK_BACK
		f.pos_x -= f.facing * f.get_stat("walk_back_speed", 48)
	else:
		f.state = _FighterState.State.IDLE


func _detect_double_tap_dash(f: _FighterState, target_dir: int) -> bool:
	if f.input_buffer.get_numpad_at(0, f.facing) != target_dir:
		return false
	if f.input_buffer.get_numpad_at(1, f.facing) == target_dir:
		return false
	var saw_neutral: bool = false
	for off in range(1, 12):
		var d: int = f.input_buffer.get_numpad_at(off, f.facing)
		if d == 5:
			saw_neutral = true
		elif d == target_dir:
			return saw_neutral
		else:
			return false
	return false


func _launch_jump(f: _FighterState) -> void:
	f.state = _FighterState.State.AIRBORNE
	f.state_frame = 0
	f.air_action_used = false
	f.vel_y = f.get_stat("jump_vel_y", 200)
	if f.jump_dir > 0:
		f.vel_x = f.facing * f.get_stat("jump_fwd_vel_x", 80)
	elif f.jump_dir < 0:
		f.vel_x = f.facing * f.get_stat("jump_back_vel_x", -70)
	else:
		f.vel_x = 0


func _process_airborne_state(f: _FighterState) -> void:
	if not f.air_action_used:
		var btn: Dictionary = f.input_buffer.get_buffered_strength()
		var strength: String = str(btn["strength"])
		if not strength.is_empty():
			var air_id: String = "j." + strength
			if not f.get_move(air_id).is_empty():
				f.air_action_used = true
				_start_attack(f, air_id)
				f.input_buffer.consume_buffer()
				return

	var grav: int = f.get_stat("gravity", 11)
	f.vel_y -= grav
	f.pos_x += f.vel_x
	f.pos_y += f.vel_y
	if f.pos_y <= 0:
		_land_fighter(f)


func _land_fighter(f: _FighterState) -> void:
	f.pos_y = 0
	f.vel_x = 0
	f.vel_y = 0
	f.air_action_used = false
	f.current_move_id = ""
	f.move_connected = false
	f.move_hit_applied = false
	_enter_idle_or_crouch(f)


func _enter_idle_or_crouch(f: _FighterState) -> void:
	f.current_move_id = ""
	f.move_connected = false
	f.move_hit_applied = false
	f.armor_hits_remaining = 0
	f.vel_x = 0
	f.vel_y = 0
	f.state_frame = 0
	f.state_duration = 0
	var dir: int = f.input_buffer.get_current_numpad(f.facing)
	if dir == 1 or dir == 2 or dir == 3:
		f.state = _FighterState.State.CROUCH
	else:
		f.state = _FighterState.State.IDLE


func _start_attack(f: _FighterState, move_id: String) -> void:
	var m: Dictionary = f.get_move(move_id)
	f.current_move_id = move_id
	f.move_connected = false
	f.move_hit_applied = false
	f.armor_hits_remaining = int(m.get("armor_hits", 0))
	f.state = _FighterState.State.ATTACK_STARTUP
	f.state_frame = 1
	f.state_duration = int(m.get("startup", 5))
	if not bool(m.get("airborne", false)):
		f.vel_x = 0
		f.vel_y = 0

	if str(m.get("move_type", "")) == "super":
		last_frame_events.append({
			"type": "SUPER_FREEZE",
			"fighter": f.slot_index,
			"move_id": move_id,
		})


func _start_throw(f: _FighterState) -> void:
	var m: Dictionary = f.get_move("throw")
	f.current_move_id = "throw"
	f.move_connected = false
	f.move_hit_applied = false
	f.vel_x = 0
	f.vel_y = 0
	f.state = _FighterState.State.THROW_STARTUP
	f.state_frame = 1
	f.state_duration = int(m.get("startup", 5))


func _attempt_throw(atk: _FighterState, def: _FighterState) -> void:
	var m: Dictionary = atk.get_move("throw")
	# Tech simultane si l'adversaire est aussi en startup de choppe et a portee
	var throw_range: int = int(m.get("throw_range", atk.get_stat("throw_range", 950)))
	var dist: int = _FixedMath.abs_i(atk.pos_x - def.pos_x)
	var in_range: bool = dist <= (throw_range + 350)

	if in_range and def.state == _FighterState.State.THROW_STARTUP:
		_trigger_throw_tech(atk, def)
		return

	if in_range and def.can_be_thrown():
		# Choppe connectee -> demarre la fenetre Tech Break de 8 frames
		atk.holding_throw_target = true
		def.being_thrown = true
		def.state = _FighterState.State.HITSTUN
		def.state_frame = 0
		def.throw_tech_timer = _FixedMath.THROW_TECH_WINDOW
		def.throw_attacker_slot = atk.slot_index
		def.pending_throw_move_id = "throw"
		last_frame_events.append({
			"type": "THROW_CONNECT",
			"attacker": atk.slot_index,
			"defender": def.slot_index,
		})
		return

	# Choppe manquee (whiff / bloque par anti-tick-throw / hors portee)
	atk.state = _FighterState.State.ATTACK_RECOVERY
	atk.state_frame = 0
	atk.state_duration = int(m.get("recovery", 22))


func _apply_move_velocity(f: _FighterState) -> void:
	var m: Dictionary = f.get_current_move()
	if m.is_empty():
		return
	var max_v_frames: int = int(m.get("velocity_active_frames", 0))
	var abs_f: int = f.state_frame if f.state == _FighterState.State.ATTACK_STARTUP else int(m.get("startup", 0)) + f.state_frame - 1
	if max_v_frames > 0 and abs_f <= max_v_frames:
		var vx: int = int(m.get("velocity_x", 0))
		var vy: int = int(m.get("velocity_y", 0))
		f.pos_x += f.facing * vx
		if vy > 0 and f.state == _FighterState.State.ATTACK_STARTUP and f.state_frame == int(m.get("startup", 1)):
			f.vel_y = vy
			f.pos_y += vy
	if f.pos_y > 0 and not bool(m.get("airborne", false)):
		var grav: int = f.get_stat("gravity", 11)
		f.vel_y -= grav
		f.pos_y += f.vel_y
		if f.pos_y < 0:
			f.pos_y = 0
			f.vel_y = 0


func _try_cancel_attack(f: _FighterState) -> bool:
	var m: Dictionary = f.get_current_move()
	var cancels: Array = m.get("cancel_into", [])
	if cancels.is_empty():
		return false

	# 1. Cancel en Super (RT ou 236236 + B/H)
	if cancels.has("super"):
		var sm: Dictionary = f.get_move("236236H")
		if not sm.is_empty() and f.meter >= int(sm.get("meter_cost", 1000)):
			var rt_off: int = f.input_buffer.find_buffered_press(_InputRingBuffer.BTN_RT)
			var super_off: int = f.input_buffer.find_buffered_press(_InputRingBuffer.MASK_H)
			if (rt_off >= 0) or (super_off >= 0 and f.input_buffer.detect_motion("236236", f.facing, super_off)):
				f.meter -= int(sm.get("meter_cost", 1000))
				_start_attack(f, "236236H")
				f.input_buffer.consume_buffer()
				return true

	# 2. Cancel en Special via raccourci Xbox BTN_A
	if cancels.has("special"):
		var xbox_sp: Dictionary = f.input_buffer.get_buffered_special_shortcut(f.facing)
		var sp_motion: String = str(xbox_sp["motion"])
		if not sp_motion.is_empty():
			var sp_id: String = sp_motion + str(xbox_sp["strength"])
			if not f.get_move(sp_id).is_empty():
				_start_attack(f, sp_id)
				f.input_buffer.consume_buffer()
				return true

	# 3. Cancel en Special classique
	var btn: Dictionary = f.input_buffer.get_buffered_strength()
	var strength: String = str(btn["strength"])
	var btn_off: int = int(btn["offset"])
	if strength.is_empty():
		return false

	if cancels.has("special"):
		if f.input_buffer.detect_motion("623", f.facing, btn_off) and not f.get_move("623" + strength).is_empty():
			_start_attack(f, "623" + strength)
			f.input_buffer.consume_buffer()
			return true
		if f.input_buffer.detect_motion("236", f.facing, btn_off) and not f.get_move("236" + strength).is_empty():
			_start_attack(f, "236" + strength)
			f.input_buffer.consume_buffer()
			return true
		if f.input_buffer.detect_motion("214", f.facing, btn_off) and not f.get_move("214" + strength).is_empty():
			_start_attack(f, "214" + strength)
			f.input_buffer.consume_buffer()
			return true

	# 4. Chain / Target Cancel entre normaux
	var dir: int = f.input_buffer.get_current_numpad(f.facing)
	var candidate: String
	if f.pos_y > 0 or bool(m.get("airborne", false)):
		candidate = "j." + strength
	else:
		candidate = ("2" if (dir == 1 or dir == 2 or dir == 3) else "5") + strength

	if cancels.has(candidate) and not f.get_move(candidate).is_empty():
		_start_attack(f, candidate)
		f.input_buffer.consume_buffer()
		return true

	return false


func _resolve_pushboxes_and_bounds(f1: _FighterState, f2: _FighterState) -> void:
	# Empecher le chevauchement au sol via pushboxes AABB
	if not f1.being_thrown and not f2.being_thrown and f1.state != _FighterState.State.KO and f2.state != _FighterState.State.KO:
		var pb1: _FixedAABB2D = f1.get_pushbox()
		var pb2: _FixedAABB2D = f2.get_pushbox()
		var ov: int = pb1.overlap_x(pb2)
		if ov > 0:
			var push_dir: int = 1 if f1.pos_x < f2.pos_x else (-1 if f1.pos_x > f2.pos_x else -f1.facing)
			var half: int = ov / 2
			var rem: int = ov - half
			f1.pos_x -= push_dir * half
			f2.pos_x += push_dir * rem

	# Clamping dans les murs de l'arene
	f1.pos_x = _FixedMath.clamp_i(f1.pos_x, _FixedMath.STAGE_MIN_X, _FixedMath.STAGE_MAX_X)
	f2.pos_x = _FixedMath.clamp_i(f2.pos_x, _FixedMath.STAGE_MIN_X, _FixedMath.STAGE_MAX_X)

	# Distance maximale entre les combattants (cadre camera 2.5D)
	var sep: int = _FixedMath.abs_i(f1.pos_x - f2.pos_x)
	if sep > _FixedMath.MAX_FIGHTER_SEPARATION:
		var excess: int = sep - _FixedMath.MAX_FIGHTER_SEPARATION
		var mid: int = (f1.pos_x + f2.pos_x) / 2
		if f1.pos_x < f2.pos_x:
			f1.pos_x += excess / 2
			f2.pos_x -= (excess - excess / 2)
		else:
			f2.pos_x += excess / 2
			f1.pos_x -= (excess - excess / 2)
		f1.pos_x = _FixedMath.clamp_i(f1.pos_x, _FixedMath.STAGE_MIN_X, _FixedMath.STAGE_MAX_X)
		f2.pos_x = _FixedMath.clamp_i(f2.pos_x, _FixedMath.STAGE_MIN_X, _FixedMath.STAGE_MAX_X)


func _resolve_hits(f1: _FighterState, f2: _FighterState) -> void:
	var hit_1_on_2: Dictionary = _check_attack_hit(f1, f2)
	var hit_2_on_1: Dictionary = _check_attack_hit(f2, f1)

	if not hit_1_on_2.is_empty():
		_apply_attack_impact(f1, f2, hit_1_on_2)
	if not hit_2_on_1.is_empty():
		_apply_attack_impact(f2, f1, hit_2_on_1)


func _check_attack_hit(atk: _FighterState, def: _FighterState) -> Dictionary:
	if atk.state != _FighterState.State.ATTACK_ACTIVE or atk.move_hit_applied:
		return {}
	if def.state == _FighterState.State.KO or def.state == _FighterState.State.KNOCKDOWN or def.state == _FighterState.State.WAKEUP or def.being_thrown:
		return {}

	var m: Dictionary = atk.get_current_move()
	if m.is_empty():
		return {}
	var is_air: bool = bool(m.get("airborne", false)) or atk.pos_y > 0
	if def.is_invulnerable_to_strike(is_air):
		return {}

	var hitboxes: Array = atk.get_active_hitboxes()
	var hurtboxes: Array = def.get_hurtboxes()
	for hb in hitboxes:
		var hbox: _FixedAABB2D = hb as _FixedAABB2D
		for hu in hurtboxes:
			var hurt: _FixedAABB2D = hu as _FixedAABB2D
			if hbox.intersects(hurt):
				return m
	return {}


func _is_blocking(def: _FighterState, atk: _FighterState, hit_level: String) -> bool:
	var can_block_state: bool = (
		def.state == _FighterState.State.IDLE
		or def.state == _FighterState.State.WALK_BACK
		or def.state == _FighterState.State.CROUCH
		or def.state == _FighterState.State.BLOCKSTUN_STAND
		or def.state == _FighterState.State.BLOCKSTUN_CROUCH
	)
	if not can_block_state or def.pos_y > 0:
		return false

	# Direction relative a l'attaquant + support macro garde RB
	var rel_facing: int = 1 if atk.pos_x >= def.pos_x else -1
	var numpad: int = def.input_buffer.get_current_numpad(rel_facing)
	var rb_guard: bool = def.input_buffer.is_held(_InputRingBuffer.BTN_RB)
	var stand_guard: bool = (numpad == 4) or (rb_guard and numpad != 1 and numpad != 2 and numpad != 3)
	var crouch_guard: bool = (numpad == 1) or (rb_guard and (numpad == 1 or numpad == 2 or numpad == 3))

	match hit_level:
		"LOW":
			return crouch_guard
		"HIGH":
			return stand_guard
		"MID":
			return stand_guard or crouch_guard
	return false


func _apply_pushback(atk: _FighterState, def: _FighterState, amount: int) -> void:
	var dir: int = atk.facing
	var target_x: int = def.pos_x + dir * amount
	if target_x < _FixedMath.STAGE_MIN_X:
		var overflow: int = _FixedMath.STAGE_MIN_X - target_x
		def.pos_x = _FixedMath.STAGE_MIN_X
		atk.pos_x = _FixedMath.clamp_i(atk.pos_x - dir * overflow, _FixedMath.STAGE_MIN_X, _FixedMath.STAGE_MAX_X)
	elif target_x > _FixedMath.STAGE_MAX_X:
		var overflow: int = target_x - _FixedMath.STAGE_MAX_X
		def.pos_x = _FixedMath.STAGE_MAX_X
		atk.pos_x = _FixedMath.clamp_i(atk.pos_x - dir * overflow, _FixedMath.STAGE_MIN_X, _FixedMath.STAGE_MAX_X)
	else:
		def.pos_x = target_x


func _apply_attack_impact(atk: _FighterState, def: _FighterState, move: Dictionary) -> void:
	atk.move_connected = true
	atk.move_hit_applied = true

	var hit_level: String = str(move.get("hit_level", "MID"))
	var move_type: String = str(move.get("move_type", "normal"))
	var base_hitstop: int = int(move.get("hitstop", 8))
	var meter_gain: int = int(move.get("meter_gain", 50))

	# 1. Verification de la garde haute (4) / basse (1) / macro RB
	if _is_blocking(def, atk, hit_level):
		var rel_facing: int = 1 if atk.pos_x >= def.pos_x else -1
		var numpad: int = def.input_buffer.get_current_numpad(rel_facing)
		var is_crouch_block: bool = (numpad == 1) or (def.input_buffer.is_held(_InputRingBuffer.BTN_RB) and (numpad == 1 or numpad == 2 or numpad == 3))
		var chip: int = int(move.get("chip_damage", 0))
		if chip > 0 and def.hp > 1:
			def.hp = _FixedMath.max_i(1, def.hp - chip)
		def.state = _FighterState.State.BLOCKSTUN_CROUCH if is_crouch_block else _FighterState.State.BLOCKSTUN_STAND
		def.state_frame = 0
		def.stun_frames_remaining = int(move.get("blockstun", 12))
		atk.hitstop_frames = base_hitstop
		def.hitstop_frames = base_hitstop
		atk.meter = _FixedMath.min_i(atk.max_meter, atk.meter + (meter_gain / 2))
		def.meter = _FixedMath.min_i(def.max_meter, def.meter + (meter_gain / 4))
		_apply_pushback(atk, def, int(move.get("pushback_block", 250)))
		last_frame_events.append({
			"type": "BLOCK",
			"attacker": atk.slot_index,
			"defender": def.slot_index,
			"move_id": atk.current_move_id,
			"hit_level": hit_level,
		})
		return

	# 2. Verification d'Armure (Super passe a travers l'armure)
	if def.has_active_armor() and move_type != "super":
		def.armor_hits_remaining -= 1
		var armor_dmg: int = _FixedMath.scaled_percent(int(move.get("damage", 500)), 50)
		def.hp = _FixedMath.max_i(1, def.hp - armor_dmg)
		var armor_hs: int = _FixedMath.min_i(8, base_hitstop)
		atk.hitstop_frames = armor_hs
		def.hitstop_frames = armor_hs
		last_frame_events.append({
			"type": "ARMOR_ABSORB",
			"attacker": atk.slot_index,
			"defender": def.slot_index,
			"move_id": atk.current_move_id,
			"damage": armor_dmg,
		})
		return

	# 3. Impact net / Counter-Hit avec Damage Scaling & Hitstun Decay anti-infinite
	var is_counter: bool = (
		def.state == _FighterState.State.ATTACK_STARTUP
		or def.state == _FighterState.State.ATTACK_ACTIVE
		or def.state == _FighterState.State.THROW_STARTUP
	)

	def.combo_count += 1
	var scale_pct: int = _FixedMath.max_i(
		_FixedMath.MAX_COMBO_SCALING_FLOOR_PCT,
		100 - (def.combo_count - 1) * 10
	)
	var raw_dmg: int = int(move.get("damage", 400))
	if is_counter:
		raw_dmg = (raw_dmg * 110) / 100
	var final_dmg: int = _FixedMath.scaled_percent(raw_dmg, scale_pct)

	def.hp = _FixedMath.max_i(0, def.hp - final_dmg)
	def.combo_damage_accum += final_dmg
	def.current_move_id = ""
	def.armor_hits_remaining = 0

	atk.meter = _FixedMath.min_i(atk.max_meter, atk.meter + meter_gain)
	def.meter = _FixedMath.min_i(def.max_meter, def.meter + (meter_gain / 2))

	var hs: int = _FixedMath.min_i(20, base_hitstop + (2 if is_counter else 0))
	atk.hitstop_frames = hs
	def.hitstop_frames = hs

	_apply_pushback(atk, def, int(move.get("pushback_hit", 300)))

	# Hitstun Decay progressif pour garantir 0 combo infini
	var decay: int = 0
	if def.combo_count >= 4:
		decay = def.combo_count - 3
	if def.combo_count >= 8:
		decay += (def.combo_count - 7) * 2
	var eff_hitstun: int = int(move.get("hitstun", 14)) + (3 if is_counter else 0) - decay

	if def.hp <= 0:
		def.state = _FighterState.State.KO
		def.state_frame = 0
	elif bool(move.get("knockdown", false)) or def.combo_count >= 12 or eff_hitstun <= 2:
		def.state = _FighterState.State.KNOCKDOWN
		def.state_frame = 0
		def.state_duration = KNOCKDOWN_FRAMES
	else:
		def.state = _FighterState.State.HITSTUN
		def.state_frame = 0
		def.stun_frames_remaining = eff_hitstun

	last_frame_events.append({
		"type": "COUNTER_HIT" if is_counter else "HIT",
		"attacker": atk.slot_index,
		"defender": def.slot_index,
		"move_id": atk.current_move_id,
		"damage": final_dmg,
		"scale_pct": scale_pct,
		"combo_count": def.combo_count,
	})


func _check_ko(f1: _FighterState, f2: _FighterState) -> void:
	if round_over:
		return
	if f1.hp <= 0 and f2.hp <= 0:
		f1.state = _FighterState.State.KO
		f2.state = _FighterState.State.KO
		round_over = true
		winner_slot = -1
		last_frame_events.append({"type": "KO", "winner": -1})
	elif f1.hp <= 0:
		f1.state = _FighterState.State.KO
		round_over = true
		winner_slot = 1
		last_frame_events.append({"type": "KO", "winner": 1})
	elif f2.hp <= 0:
		f2.state = _FighterState.State.KO
		round_over = true
		winner_slot = 0
		last_frame_events.append({"type": "KO", "winner": 0})


func _resolve_time_over(f1: _FighterState, f2: _FighterState) -> void:
	round_over = true
	if f1.hp > f2.hp:
		winner_slot = 0
	elif f2.hp > f1.hp:
		winner_slot = 1
	else:
		winner_slot = -1
	last_frame_events.append({"type": "TIME_OVER", "winner": winner_slot})


func compute_ai_input(slot: int) -> int:
	## IA modulaire 100% deterministe (niveaux 1 a 10).
	var level: int = int(ai_levels[slot])
	if level <= 0 or round_over:
		return 0

	var self_f: _FighterState = fighters[slot] as _FighterState
	var opp_f: _FighterState = fighters[1 - slot] as _FighterState
	if self_f.state == _FighterState.State.KO:
		return 0

	rng_state = _FixedMath.next_rng(rng_state)
	var roll: int = (rng_state >> 16) & 0xFF
	var dist: int = _FixedMath.abs_i(self_f.pos_x - opp_f.pos_x)

	# Cadence de reaction selon le niveau (niveau 1 = 48f, niveau 10 = 4f)
	var reaction_period: int = _FixedMath.max_i(4, 52 - level * 5)

	# Tech break automatique probabiliste selon niveau
	if self_f.being_thrown and self_f.throw_tech_timer > 0:
		if roll < (level * 22):
			return _InputRingBuffer.BTN_THROW
		return 0

	# Defense reactive face a une attaque adverse
	if opp_f.is_attacking() and dist < 1700 and (frame_count % _FixedMath.max_i(1, reaction_period / 3) == 0 or level >= 7):
		if roll < (level * 24):
			var opp_move: Dictionary = opp_f.get_current_move()
			var hl: String = str(opp_move.get("hit_level", "MID"))
			var guard_dir: int = 1 if hl == "LOW" else 4
			return _InputRingBuffer.numpad_to_mask(guard_dir, self_f.facing)

	# Anti-air si l'adversaire saute proche
	if opp_f.state == _FighterState.State.AIRBORNE and dist < 1500 and level >= 5:
		if (frame_count % reaction_period) == 0 and roll < (level * 20):
			return _InputRingBuffer.numpad_to_mask(2, self_f.facing, _InputRingBuffer.BTN_HP)

	if (frame_count % reaction_period) != 0:
		# Maintenir la marche d'approche si loin
		if dist > 1400 and roll < 160:
			return _InputRingBuffer.numpad_to_mask(6, self_f.facing)
		return 0

	# Selection d'action offensive a portee
	if dist <= 950:
		if roll < 50 and level >= 4:
			return _InputRingBuffer.BTN_THROW
		if roll < 130:
			return _InputRingBuffer.numpad_to_mask(5, self_f.facing, _InputRingBuffer.BTN_LP)
		if roll < 200:
			return _InputRingBuffer.numpad_to_mask(2, self_f.facing, _InputRingBuffer.BTN_LK)
		return _InputRingBuffer.numpad_to_mask(5, self_f.facing, _InputRingBuffer.BTN_MP)
	elif dist <= 1450:
		if roll < 110:
			return _InputRingBuffer.numpad_to_mask(5, self_f.facing, _InputRingBuffer.BTN_MP)
		if roll < 190:
			return _InputRingBuffer.numpad_to_mask(5, self_f.facing, _InputRingBuffer.BTN_HP)
		return _InputRingBuffer.numpad_to_mask(6, self_f.facing)
	else:
		return _InputRingBuffer.numpad_to_mask(6, self_f.facing)


func serialize_state() -> Dictionary:
	return {
		"frame_count": frame_count,
		"round_timer_frames": round_timer_frames,
		"round_over": round_over,
		"winner_slot": winner_slot,
		"rng_state": rng_state,
		"ai_levels": ai_levels.duplicate(),
		"f0": (fighters[0] as _FighterState).serialize(),
		"f1": (fighters[1] as _FighterState).serialize(),
	}


func deserialize_state(d: Dictionary) -> void:
	frame_count = int(d.get("frame_count", 0))
	round_timer_frames = int(d.get("round_timer_frames", ROUND_TIME_FRAMES))
	round_over = bool(d.get("round_over", false))
	winner_slot = int(d.get("winner_slot", -1))
	rng_state = int(d.get("rng_state", 0x5EED1001))
	ai_levels = (d.get("ai_levels", [0, 0]) as Array).duplicate()
	if d.has("f0"):
		(fighters[0] as _FighterState).deserialize(d["f0"] as Dictionary)
	if d.has("f1"):
		(fighters[1] as _FighterState).deserialize(d["f1"] as Dictionary)


func compute_state_hash() -> int:
	var h: int = 1469598103934665603
	h = _FixedMath.hash_mix(h, frame_count)
	h = _FixedMath.hash_mix(h, round_timer_frames)
	h = _FixedMath.hash_mix(h, 1 if round_over else 0)
	h = _FixedMath.hash_mix(h, winner_slot)
	h = _FixedMath.hash_mix(h, rng_state)
	h = (fighters[0] as _FighterState).compute_hash(h)
	h = (fighters[1] as _FighterState).compute_hash(h)
	return h


static func format_xbox_notation(move_id: String) -> String:
	## Retourne toujours la commande officielle en langage Manette Xbox (X, Y, B, A, LB, RB, LT, RT).
	return _InputRingBuffer.format_xbox_notation(move_id)


func get_move_xbox_notation(slot: int, move_id: String) -> String:
	if slot >= 0 and slot <= 1:
		var m: Dictionary = (fighters[slot] as _FighterState).get_move(move_id)
		if m.has("xbox_input"):
			return str(m["xbox_input"])
	return _InputRingBuffer.format_xbox_notation(move_id)
