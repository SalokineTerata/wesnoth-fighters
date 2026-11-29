class_name FighterState
extends RefCounted

## Etat complet, deterministe et serialisable d'un combattant dans la simulation 60 Hz.

const _FixedMath = preload("res://scripts/combat/FixedMath.gd")
const _FixedAABB2D = preload("res://scripts/combat/FixedAABB2D.gd")
const _InputRingBuffer = preload("res://scripts/combat/InputRingBuffer.gd")

enum State {
	IDLE,
	WALK_FWD,
	WALK_BACK,
	CROUCH,
	DASH_FWD,
	BACKDASH,
	JUMP_PRE,
	AIRBORNE,
	ATTACK_STARTUP,
	ATTACK_ACTIVE,
	ATTACK_RECOVERY,
	BLOCKSTUN_STAND,
	BLOCKSTUN_CROUCH,
	HITSTUN,
	KNOCKDOWN,
	WAKEUP,
	THROW_STARTUP,
	THROW_TECH,
	KO,
}

var slot_index: int = 0
var fighter_id: String = ""
var data: Dictionary = {}

## Etat spatial deterministe (entiers fixes : 1 m = 1000 sous-unites)
var pos_x: int = 0
var pos_y: int = 0
var vel_x: int = 0
var vel_y: int = 0
var facing: int = 1

## Points de vie et jauge Super
var hp: int = 10000
var max_hp: int = 10000
var meter: int = 0
var max_meter: int = 1000

## Machine a etats finis (FSM)
var state: int = State.IDLE
var state_frame: int = 0
var state_duration: int = 0

## Attaque courante & proprietes de combat
var current_move_id: String = ""
var move_connected: bool = false
var move_hit_applied: bool = false
var armor_hits_remaining: int = 0

## Stun, hitstop, anti-infinite et protection anti-choppe
var hitstop_frames: int = 0
var stun_frames_remaining: int = 0
var throw_invuln_frames: int = 0
var strike_invuln_frames: int = 0
var combo_count: int = 0
var combo_damage_accum: int = 0

## Gestion de choppe / tech-break 8f
var being_thrown: bool = false
var throw_tech_timer: int = 0
var throw_attacker_slot: int = -1
var pending_throw_move_id: String = ""
var holding_throw_target: bool = false

## Saut & actions aeriennes
var jump_dir: int = 0
var air_action_used: bool = false

## Tampon d'entrees 60 frames
var input_buffer: _InputRingBuffer = null


func _init(p_slot_index: int = 0) -> void:
	slot_index = p_slot_index
	input_buffer = _InputRingBuffer.new()


static func state_name(s: int) -> String:
	match s:
		State.IDLE: return "IDLE"
		State.WALK_FWD: return "WALK_FWD"
		State.WALK_BACK: return "WALK_BACK"
		State.CROUCH: return "CROUCH"
		State.DASH_FWD: return "DASH_FWD"
		State.BACKDASH: return "BACKDASH"
		State.JUMP_PRE: return "JUMP_PRE"
		State.AIRBORNE: return "AIRBORNE"
		State.ATTACK_STARTUP: return "ATTACK_STARTUP"
		State.ATTACK_ACTIVE: return "ATTACK_ACTIVE"
		State.ATTACK_RECOVERY: return "ATTACK_RECOVERY"
		State.BLOCKSTUN_STAND: return "BLOCKSTUN_STAND"
		State.BLOCKSTUN_CROUCH: return "BLOCKSTUN_CROUCH"
		State.HITSTUN: return "HITSTUN"
		State.KNOCKDOWN: return "KNOCKDOWN"
		State.WAKEUP: return "WAKEUP"
		State.THROW_STARTUP: return "THROW_STARTUP"
		State.THROW_TECH: return "THROW_TECH"
		State.KO: return "KO"
	return "UNKNOWN"


func load_from_json(res_path: String) -> bool:
	if not FileAccess.file_exists(res_path):
		push_error("FighterState: fichier introuvable: " + res_path)
		return false
	var file: FileAccess = FileAccess.open(res_path, FileAccess.READ)
	if file == null:
		push_error("FighterState: impossible d'ouvrir: " + res_path)
		return false
	var text: String = file.get_as_text()
	file.close()
	var parsed: Variant = JSON.parse_string(text)
	if typeof(parsed) != TYPE_DICTIONARY:
		push_error("FighterState: JSON invalide: " + res_path)
		return false
	set_character_data(parsed as Dictionary)
	return true


func set_character_data(char_data: Dictionary) -> void:
	data = char_data
	fighter_id = str(data.get("id", "unknown"))
	max_hp = int(data.get("max_hp", 10000))
	max_meter = int(data.get("max_meter", 1000))
	hp = max_hp


func reset_for_round(start_x: int, start_facing: int) -> void:
	pos_x = start_x
	pos_y = 0
	vel_x = 0
	vel_y = 0
	facing = 1 if start_facing >= 0 else -1
	hp = max_hp
	state = State.IDLE
	state_frame = 0
	state_duration = 0
	current_move_id = ""
	move_connected = false
	move_hit_applied = false
	armor_hits_remaining = 0
	hitstop_frames = 0
	stun_frames_remaining = 0
	throw_invuln_frames = 0
	strike_invuln_frames = 0
	combo_count = 0
	combo_damage_accum = 0
	being_thrown = false
	throw_tech_timer = 0
	throw_attacker_slot = -1
	pending_throw_move_id = ""
	holding_throw_target = false
	jump_dir = 0
	air_action_used = false
	input_buffer.clear()


func get_stat(key: String, default_val: int = 0) -> int:
	var stats: Dictionary = data.get("stats", {})
	return int(stats.get(key, default_val))


func get_move(move_id: String) -> Dictionary:
	var moves: Dictionary = data.get("moves", {})
	if moves.has(move_id):
		return moves[move_id] as Dictionary
	return {}


func get_current_move() -> Dictionary:
	if current_move_id.is_empty():
		return {}
	return get_move(current_move_id)


func is_grounded() -> bool:
	return pos_y <= 0 and state != State.AIRBORNE


func is_attacking() -> bool:
	return state == State.ATTACK_STARTUP or state == State.ATTACK_ACTIVE or state == State.ATTACK_RECOVERY


func is_stunned() -> bool:
	return state == State.HITSTUN or state == State.BLOCKSTUN_STAND or state == State.BLOCKSTUN_CROUCH


func is_crouching() -> bool:
	if state == State.CROUCH or state == State.BLOCKSTUN_CROUCH:
		return true
	if is_attacking():
		var m: Dictionary = get_current_move()
		return bool(m.get("crouching", false))
	return false


func is_turnable() -> bool:
	return state == State.IDLE or state == State.WALK_FWD or state == State.WALK_BACK or state == State.CROUCH


func is_in_frame_range(range_arr: Variant, frame_idx: int) -> bool:
	if typeof(range_arr) != TYPE_ARRAY:
		return false
	var arr: Array = range_arr as Array
	if arr.size() < 2:
		return false
	return frame_idx >= int(arr[0]) and frame_idx <= int(arr[1])


func is_invulnerable_to_strike(is_air_attack: bool) -> bool:
	if strike_invuln_frames > 0:
		return true
	if state == State.KO or state == State.KNOCKDOWN or state == State.WAKEUP or state == State.THROW_TECH or being_thrown:
		return true
	if state == State.BACKDASH and state_frame <= get_stat("backdash_invuln_frames", 8):
		return true
	if state == State.ATTACK_STARTUP or state == State.ATTACK_ACTIVE:
		var m: Dictionary = get_current_move()
		var abs_move_frame: int = state_frame if state == State.ATTACK_STARTUP else int(m.get("startup", 0)) + state_frame - 1
		if is_in_frame_range(m.get("invuln_full", null), abs_move_frame):
			return true
		if is_air_attack and is_in_frame_range(m.get("invuln_air", null), abs_move_frame):
			return true
	return false


func has_active_armor() -> bool:
	if state != State.ATTACK_STARTUP or armor_hits_remaining <= 0:
		return false
	var m: Dictionary = get_current_move()
	return is_in_frame_range(m.get("armor_frames", null), state_frame)


func can_be_thrown() -> bool:
	if throw_invuln_frames > 0:
		return false
	if being_thrown or holding_throw_target:
		return false
	if pos_y > 0:
		return false
	if state == State.AIRBORNE or state == State.JUMP_PRE:
		return false
	if state == State.HITSTUN or state == State.BLOCKSTUN_STAND or state == State.BLOCKSTUN_CROUCH:
		return false
	if state == State.KNOCKDOWN or state == State.WAKEUP or state == State.KO or state == State.THROW_TECH:
		return false
	if state == State.BACKDASH and state_frame <= get_stat("backdash_invuln_frames", 8):
		return false
	if state == State.ATTACK_STARTUP or state == State.ATTACK_ACTIVE:
		var m: Dictionary = get_current_move()
		var abs_move_frame: int = state_frame if state == State.ATTACK_STARTUP else int(m.get("startup", 0)) + state_frame - 1
		if is_in_frame_range(m.get("invuln_full", null), abs_move_frame):
			return false
	return true


func get_pushbox() -> _FixedAABB2D:
	if is_attacking():
		var m: Dictionary = get_current_move()
		if m.has("pushbox"):
			return _FixedAABB2D.from_local(pos_x, pos_y, facing, m["pushbox"] as Dictionary)
	var boxes: Dictionary = data.get("boxes", {})
	var pb: Dictionary = boxes.get("pushbox", {"x": -300, "y": 0, "w": 600, "h": 1600})
	return _FixedAABB2D.from_local(pos_x, pos_y, facing, pb)


func get_hurtboxes() -> Array:
	var result: Array = []
	if is_attacking():
		var m: Dictionary = get_current_move()
		if m.has("hurtboxes"):
			for hb in m["hurtboxes"]:
				result.append(_FixedAABB2D.from_local(pos_x, pos_y, facing, hb as Dictionary))
			return result

	var boxes: Dictionary = data.get("boxes", {})
	var raw_list: Array
	if pos_y > 0 or state == State.AIRBORNE:
		raw_list = boxes.get("hurtbox_air", [])
	elif is_crouching():
		raw_list = boxes.get("hurtbox_crouch", [])
	else:
		raw_list = boxes.get("hurtbox_stand", [])

	for hb in raw_list:
		result.append(_FixedAABB2D.from_local(pos_x, pos_y, facing, hb as Dictionary))
	return result


func get_active_hitboxes() -> Array:
	var result: Array = []
	if state != State.ATTACK_ACTIVE:
		return result
	var m: Dictionary = get_current_move()
	for hb in m.get("hitboxes", []):
		result.append(_FixedAABB2D.from_local(pos_x, pos_y, facing, hb as Dictionary))
	return result


func serialize() -> Dictionary:
	return {
		"slot_index": slot_index,
		"fighter_id": fighter_id,
		"pos_x": pos_x,
		"pos_y": pos_y,
		"vel_x": vel_x,
		"vel_y": vel_y,
		"facing": facing,
		"hp": hp,
		"max_hp": max_hp,
		"meter": meter,
		"max_meter": max_meter,
		"state": state,
		"state_frame": state_frame,
		"state_duration": state_duration,
		"current_move_id": current_move_id,
		"move_connected": move_connected,
		"move_hit_applied": move_hit_applied,
		"armor_hits_remaining": armor_hits_remaining,
		"hitstop_frames": hitstop_frames,
		"stun_frames_remaining": stun_frames_remaining,
		"throw_invuln_frames": throw_invuln_frames,
		"strike_invuln_frames": strike_invuln_frames,
		"combo_count": combo_count,
		"combo_damage_accum": combo_damage_accum,
		"being_thrown": being_thrown,
		"throw_tech_timer": throw_tech_timer,
		"throw_attacker_slot": throw_attacker_slot,
		"pending_throw_move_id": pending_throw_move_id,
		"holding_throw_target": holding_throw_target,
		"jump_dir": jump_dir,
		"air_action_used": air_action_used,
		"input_buffer": input_buffer.serialize(),
	}


func deserialize(d: Dictionary) -> void:
	slot_index = int(d.get("slot_index", 0))
	fighter_id = str(d.get("fighter_id", ""))
	pos_x = int(d.get("pos_x", 0))
	pos_y = int(d.get("pos_y", 0))
	vel_x = int(d.get("vel_x", 0))
	vel_y = int(d.get("vel_y", 0))
	facing = int(d.get("facing", 1))
	hp = int(d.get("hp", 10000))
	max_hp = int(d.get("max_hp", 10000))
	meter = int(d.get("meter", 0))
	max_meter = int(d.get("max_meter", 1000))
	state = int(d.get("state", State.IDLE))
	state_frame = int(d.get("state_frame", 0))
	state_duration = int(d.get("state_duration", 0))
	current_move_id = str(d.get("current_move_id", ""))
	move_connected = bool(d.get("move_connected", false))
	move_hit_applied = bool(d.get("move_hit_applied", false))
	armor_hits_remaining = int(d.get("armor_hits_remaining", 0))
	hitstop_frames = int(d.get("hitstop_frames", 0))
	stun_frames_remaining = int(d.get("stun_frames_remaining", 0))
	throw_invuln_frames = int(d.get("throw_invuln_frames", 0))
	strike_invuln_frames = int(d.get("strike_invuln_frames", 0))
	combo_count = int(d.get("combo_count", 0))
	combo_damage_accum = int(d.get("combo_damage_accum", 0))
	being_thrown = bool(d.get("being_thrown", false))
	throw_tech_timer = int(d.get("throw_tech_timer", 0))
	throw_attacker_slot = int(d.get("throw_attacker_slot", -1))
	pending_throw_move_id = str(d.get("pending_throw_move_id", ""))
	holding_throw_target = bool(d.get("holding_throw_target", false))
	jump_dir = int(d.get("jump_dir", 0))
	air_action_used = bool(d.get("air_action_used", false))
	if d.has("input_buffer"):
		input_buffer.deserialize(d["input_buffer"] as Dictionary)


func compute_hash(seed_h: int) -> int:
	var h: int = seed_h
	h = _FixedMath.hash_mix(h, slot_index)
	h = _FixedMath.hash_mix(h, pos_x)
	h = _FixedMath.hash_mix(h, pos_y)
	h = _FixedMath.hash_mix(h, vel_x)
	h = _FixedMath.hash_mix(h, vel_y)
	h = _FixedMath.hash_mix(h, facing)
	h = _FixedMath.hash_mix(h, hp)
	h = _FixedMath.hash_mix(h, meter)
	h = _FixedMath.hash_mix(h, state)
	h = _FixedMath.hash_mix(h, state_frame)
	h = _FixedMath.hash_mix(h, state_duration)
	h = _FixedMath.hash_mix(h, current_move_id.hash())
	h = _FixedMath.hash_mix(h, 1 if move_connected else 0)
	h = _FixedMath.hash_mix(h, 1 if move_hit_applied else 0)
	h = _FixedMath.hash_mix(h, armor_hits_remaining)
	h = _FixedMath.hash_mix(h, hitstop_frames)
	h = _FixedMath.hash_mix(h, stun_frames_remaining)
	h = _FixedMath.hash_mix(h, throw_invuln_frames)
	h = _FixedMath.hash_mix(h, strike_invuln_frames)
	h = _FixedMath.hash_mix(h, combo_count)
	h = _FixedMath.hash_mix(h, 1 if being_thrown else 0)
	h = _FixedMath.hash_mix(h, throw_tech_timer)
	h = _FixedMath.hash_mix(h, 1 if holding_throw_target else 0)
	return h
