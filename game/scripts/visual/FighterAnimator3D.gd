class_name FighterAnimator3D
extends Node3D

## Controleur d'animation 60 Hz deterministe pour combattants 3D (ADR-002 & ADR-004).
## Connecte directement un FighterState 60 Hz au Skeleton3D + AnimationPlayer du .glb riggue :
## - Recherche automatique de Skeleton3D & AnimationPlayer dans l'arborescence
## - Synchronisation exacte par phase (Startup / Active / Recovery) sur les frame data JSON
## - Gel rigoureux de la pose pendant les frames de hitstop (hitstop_frames > 0)
## - Support orientation 2.5D (+X / -X) depuis modele glTF oriente +Z
## - Ancres temps reel pour Weapon Trail & VFX sur WeaponSlot_R

const _FighterState = preload("res://scripts/combat/FighterState.gd")

const FPS_60: float = 60.0
const INV_60: float = 1.0 / 60.0
const FIXED_TO_METERS: float = 0.001

## Mapping canonique move_id JSON -> nom du clip dans le .glb
const MOVE_TO_CLIP: Dictionary = {
	"5L": "attack_light",
	"2L": "attack_crouch_light",
	"5M": "attack_medium",
	"2M": "attack_crouch_medium",
	"5H": "attack_heavy",
	"2H": "attack_anti_air",
	"j.L": "attack_air",
	"j.M": "attack_air",
	"j.H": "attack_air",
	"236L": "attack_special",
	"236M": "attack_special",
	"236H": "attack_special",
	"623L": "attack_special_2",
	"623M": "attack_special_2",
	"623H": "attack_special_2",
	"214L": "attack_special_2",
	"214M": "attack_special_2",
	"214H": "attack_special_2",
	"throw": "attack_throw",
	"236236H": "attack_super",
}

## Decoupage canonique Startup/Active/Recovery des clips embarques par combattant
const CLIP_PHASE_FRAMES: Dictionary = {
	"swordsman_weldyn": {
		"attack_light": [4, 3, 7],
		"attack_crouch_light": [5, 3, 8],
		"attack_medium": [7, 4, 13],
		"attack_crouch_medium": [8, 4, 14],
		"attack_heavy": [11, 5, 18],
		"attack_anti_air": [10, 5, 21],
		"attack_special": [11, 4, 17],
		"attack_special_2": [6, 8, 28],
		"attack_air": [6, 5, 10],
		"attack_throw": [5, 3, 22],
		"attack_super": [7, 10, 28],
	},
	"grunt_northerner": {
		"attack_light": [5, 3, 8],
		"attack_crouch_light": [6, 3, 9],
		"attack_medium": [9, 4, 15],
		"attack_crouch_medium": [10, 4, 16],
		"attack_heavy": [13, 5, 20],
		"attack_anti_air": [12, 5, 23],
		"attack_special": [15, 4, 19],
		"attack_special_2": [12, 8, 18],
		"attack_air": [7, 5, 11],
		"attack_throw": [5, 3, 24],
		"attack_super": [8, 12, 30],
	},
}

@export var fighter_id: String = "swordsman_weldyn"
@export var weapon_tip_length_m: float = 0.85
@export var hitstop_shake_amp_m: float = 0.014

var _model_root: Node3D = null
var _skeleton: Skeleton3D = null
var _anim_player: AnimationPlayer = null
var _weapon_slot_idx: int = -1

var _last_clip: String = ""
var _last_seek_sec: float = 0.0
var _local_tick: int = 0


func _ready() -> void:
	bind_rig_from_children()


## Associe un modele 3D instancie (ou le trouve parmi les enfants) et configure l'AnimationPlayer en mode manuel 60 Hz.
func bind_rig_from_children(root_node: Node3D = null) -> bool:
	_model_root = root_node if root_node != null else self
	_skeleton = _find_node_of_type(_model_root, Skeleton3D) as Skeleton3D
	_anim_player = _find_node_of_type(_model_root, AnimationPlayer) as AnimationPlayer

	if _anim_player != null:
		_anim_player.callback_mode_process = AnimationPlayer.ANIMATION_CALLBACK_MODE_PROCESS_MANUAL
		_anim_player.active = true
	if _skeleton != null:
		_weapon_slot_idx = _skeleton.find_bone("WeaponSlot_R")
		if _weapon_slot_idx < 0:
			_weapon_slot_idx = _skeleton.find_bone("RightHand")

	return _skeleton != null and _anim_player != null


func is_rig_ready() -> bool:
	return _skeleton != null and _anim_player != null


func get_available_animations() -> PackedStringArray:
	if _anim_player == null:
		return PackedStringArray()
	return _anim_player.get_animation_list()


func get_skeleton() -> Skeleton3D:
	return _skeleton


func get_animation_player() -> AnimationPlayer:
	return _anim_player


## Synchronise position 2.5D, orientation facing et pose exacte 60 Hz depuis FighterState.
func apply_fighter_state(f_state: _FighterState, is_victory: bool = false) -> void:
	if f_state == null:
		return
	if not f_state.fighter_id.is_empty():
		fighter_id = f_state.fighter_id

	# 1. Position spatiale deterministe (1000 sous-unites = 1 m)
	position = Vector3(
		float(f_state.pos_x) * FIXED_TO_METERS,
		float(f_state.pos_y) * FIXED_TO_METERS,
		0.0
	)

	# 2. Orientation facing (+1 regarde +X -> yaw +90 deg, -1 regarde -X -> yaw -90 deg)
	var target_yaw: float = (PI * 0.5) if f_state.facing >= 0 else (-PI * 0.5)
	rotation.y = target_yaw

	if _anim_player == null:
		return

	# 3. Gel strict sur Hitstop (avec micro-tremblement lisible sur le defenseur en stun)
	if f_state.hitstop_frames > 0:
		if _model_root != null and _model_root != self:
			var is_stunned: bool = (
				f_state.state == _FighterState.State.HITSTUN
				or f_state.state == _FighterState.State.BLOCKSTUN_STAND
				or f_state.state == _FighterState.State.BLOCKSTUN_CROUCH
			)
			if is_stunned:
				var sign_x: float = 1.0 if (f_state.hitstop_frames % 2 == 0) else -1.0
				_model_root.position.x = sign_x * hitstop_shake_amp_m
			else:
				_model_root.position.x = 0.0
		_apply_seek(_last_clip, _last_seek_sec)
		return

	if _model_root != null and _model_root != self:
		_model_root.position.x = 0.0

	_local_tick += 1
	var target := _resolve_clip_and_time(f_state, is_victory)
	var clip_name: String = target["clip"]
	var seek_sec: float = target["time"]
	_apply_seek(clip_name, seek_sec)


## Selectionne directement un clip et une frame 60 Hz (utile pour preview QA / selection personnage).
func set_pose_at_frame(clip_name: String, frame_index: int) -> void:
	if _anim_player == null:
		return
	var resolved: String = _resolve_existing_clip(clip_name)
	if resolved.is_empty():
		return
	var anim: Animation = _anim_player.get_animation(resolved)
	if anim == null:
		return
	var t: float = clampf(float(frame_index) * INV_60, 0.0, maxf(0.0, anim.length - 0.0001))
	_apply_seek(resolved, t)


## Retourne la position monde d'un os donne (ex: Head, Hips, WeaponSlot_R).
func get_bone_world_pos(bone_name: String) -> Vector3:
	if _skeleton == null:
		return global_position if is_inside_tree() else position
	var idx: int = _skeleton.find_bone(bone_name)
	if idx < 0:
		return global_position if is_inside_tree() else position
	var skel_xf: Transform3D = _skeleton.global_transform if _skeleton.is_inside_tree() else transform
	var bone_global: Transform3D = skel_xf * _skeleton.get_bone_global_pose(idx)
	return bone_global.origin


## Retourne la base et la pointe estimee de l'arme en espace monde pour CombatVFXManager trails.
func get_weapon_grip_and_tip_world() -> Dictionary:
	var base_origin: Vector3 = global_position if is_inside_tree() else position
	if _skeleton == null or _weapon_slot_idx < 0:
		var base_fallback := base_origin + Vector3(0.0, 1.1, 0.0)
		return {"base": base_fallback, "tip": base_fallback + Vector3(0.5, 0.2, 0.0)}
	var skel_xf: Transform3D = _skeleton.global_transform if _skeleton.is_inside_tree() else transform
	var xf: Transform3D = skel_xf * _skeleton.get_bone_global_pose(_weapon_slot_idx)
	var base_pos: Vector3 = xf.origin
	# Axe de lame dans le repere local de WeaponSlot_R (derive de la rest pose glTF)
	var dir: Vector3 = (xf.basis.x * 0.497 - xf.basis.y * 0.382 - xf.basis.z * 0.781).normalized()
	return {
		"base": base_pos,
		"tip": base_pos + dir * weapon_tip_length_m,
	}


func _resolve_clip_and_time(f_state: _FighterState, is_victory: bool) -> Dictionary:
	if is_victory and _has_clip("victory"):
		return {"clip": "victory", "time": _loop_or_clamp_time("victory", _local_tick, false)}

	var s: int = f_state.state
	var sf: int = maxi(0, f_state.state_frame - 1)

	match s:
		_FighterState.State.IDLE:
			return {"clip": "idle", "time": _loop_or_clamp_time("idle", sf, true)}
		_FighterState.State.WALK_FWD:
			return {"clip": "walk_fwd", "time": _loop_or_clamp_time("walk_fwd", sf, true)}
		_FighterState.State.WALK_BACK:
			return {"clip": "walk_back", "time": _loop_or_clamp_time("walk_back", sf, true)}
		_FighterState.State.CROUCH:
			return {"clip": "crouch", "time": _loop_or_clamp_time("crouch", sf, false)}
		_FighterState.State.DASH_FWD:
			return {"clip": "dash_fwd", "time": _loop_or_clamp_time("dash_fwd", sf, false)}
		_FighterState.State.BACKDASH:
			return {"clip": "backdash", "time": _loop_or_clamp_time("backdash", sf, false)}
		_FighterState.State.JUMP_PRE:
			return {"clip": "jump", "time": float(mini(3, sf)) * INV_60}
		_FighterState.State.AIRBORNE:
			if not f_state.current_move_id.is_empty():
				return _resolve_attack_phase_time(f_state)
			return {"clip": "jump", "time": _loop_or_clamp_time("jump", 4 + sf, false)}
		_FighterState.State.ATTACK_STARTUP, _FighterState.State.ATTACK_ACTIVE, _FighterState.State.ATTACK_RECOVERY:
			return _resolve_attack_phase_time(f_state)
		_FighterState.State.THROW_STARTUP:
			var t_clip: String = "attack_throw"
			return {"clip": t_clip, "time": _loop_or_clamp_time(t_clip, sf, false)}
		_FighterState.State.THROW_TECH:
			return {"clip": "hitstun", "time": _loop_or_clamp_time("hitstun", sf, false)}
		_FighterState.State.BLOCKSTUN_STAND:
			return {"clip": "guard_stand", "time": _loop_or_clamp_time("guard_stand", sf, false)}
		_FighterState.State.BLOCKSTUN_CROUCH:
			return {"clip": "guard_crouch", "time": _loop_or_clamp_time("guard_crouch", sf, false)}
		_FighterState.State.HITSTUN:
			return {"clip": "hitstun", "time": _loop_or_clamp_time("hitstun", sf, false)}
		_FighterState.State.KNOCKDOWN:
			return {"clip": "knockdown", "time": _loop_or_clamp_time("knockdown", sf, false)}
		_FighterState.State.WAKEUP:
			return {"clip": "wakeup", "time": _loop_or_clamp_time("wakeup", sf, false)}
		_FighterState.State.KO:
			return {"clip": "ko", "time": _loop_or_clamp_time("ko", sf, false)}

	return {"clip": "idle", "time": _loop_or_clamp_time("idle", sf, true)}


func _resolve_attack_phase_time(f_state: _FighterState) -> Dictionary:
	var move_id: String = f_state.current_move_id
	var clip_name: String = str(MOVE_TO_CLIP.get(move_id, "attack_light"))
	var resolved_clip: String = _resolve_existing_clip(clip_name)
	if resolved_clip.is_empty():
		return {"clip": "idle", "time": 0.0}

	var move_dict: Dictionary = f_state.get_current_move()
	var m_start: int = maxi(1, int(move_dict.get("startup", 5)))
	var m_act: int = maxi(1, int(move_dict.get("active", 3)))
	var m_rec: int = maxi(1, int(move_dict.get("recovery", 8)))

	var char_phases: Dictionary = CLIP_PHASE_FRAMES.get(fighter_id, CLIP_PHASE_FRAMES["swordsman_weldyn"])
	var c_sar: Array = char_phases.get(resolved_clip, [m_start, m_act, m_rec])
	var c_start: float = float(c_sar[0])
	var c_act: float = float(c_sar[1])
	var c_rec: float = float(c_sar[2])

	var sf_0: float = float(maxi(0, f_state.state_frame - 1))
	var anim_frame: float = 0.0

	if f_state.state == _FighterState.State.ATTACK_STARTUP or (f_state.state == _FighterState.State.AIRBORNE and f_state.state_frame <= m_start):
		var ratio_s: float = clampf(sf_0 / float(maxi(1, m_start - 1)), 0.0, 1.0) if m_start > 1 else 0.0
		anim_frame = ratio_s * maxf(0.0, c_start - 1.0)
	elif f_state.state == _FighterState.State.ATTACK_ACTIVE or (f_state.state == _FighterState.State.AIRBORNE and f_state.state_frame <= m_start + m_act):
		var local_a: float = sf_0 if f_state.state == _FighterState.State.ATTACK_ACTIVE else maxf(0.0, sf_0 - float(m_start))
		var ratio_a: float = clampf(local_a / float(maxi(1, m_act - 1)), 0.0, 1.0) if m_act > 1 else 0.0
		anim_frame = c_start + ratio_a * maxf(0.0, c_act - 1.0)
	else:
		var local_r: float = sf_0 if f_state.state == _FighterState.State.ATTACK_RECOVERY else maxf(0.0, sf_0 - float(m_start + m_act))
		var ratio_r: float = clampf(local_r / float(maxi(1, m_rec - 1)), 0.0, 1.0) if m_rec > 1 else 1.0
		anim_frame = c_start + c_act + ratio_r * maxf(0.0, c_rec - 1.0)

	return {"clip": resolved_clip, "time": anim_frame * INV_60}


func _loop_or_clamp_time(clip_name: String, frame_idx: int, is_loop: bool) -> float:
	var resolved: String = _resolve_existing_clip(clip_name)
	if resolved.is_empty():
		return 0.0
	var anim: Animation = _anim_player.get_animation(resolved)
	if anim == null or anim.length <= 0.0:
		return 0.0
	var raw_t: float = float(frame_idx) * INV_60
	if is_loop:
		return fmod(raw_t, anim.length)
	return clampf(raw_t, 0.0, maxf(0.0, anim.length - 0.0001))


func _has_clip(clip_name: String) -> bool:
	return _anim_player != null and _anim_player.has_animation(clip_name)


func _resolve_existing_clip(clip_name: String) -> String:
	if _anim_player == null:
		return ""
	if _anim_player.has_animation(clip_name):
		return clip_name
	# Fallback propre si un variant clip n'est pas present
	if clip_name == "attack_special_2" and _anim_player.has_animation("attack_special"):
		return "attack_special"
	if clip_name == "attack_air" and _anim_player.has_animation("attack_medium"):
		return "attack_medium"
	if _anim_player.has_animation("idle"):
		return "idle"
	return ""


func _apply_seek(clip_name: String, seek_sec: float) -> void:
	if _anim_player == null or clip_name.is_empty():
		return
	var resolved: String = _resolve_existing_clip(clip_name)
	if resolved.is_empty():
		return
	var anim: Animation = _anim_player.get_animation(resolved)
	if anim == null:
		return
	var clamped_t: float = clampf(seek_sec, 0.0, maxf(0.0, anim.length - 0.0001))
	if _anim_player.assigned_animation != resolved:
		_anim_player.assigned_animation = resolved
	_anim_player.seek(clamped_t, true)
	_anim_player.advance(0.0)
	_last_clip = resolved
	_last_seek_sec = clamped_t


func _find_node_of_type(node: Node, target_type: Variant) -> Node:
	if is_instance_of(node, target_type):
		return node
	for child in node.get_children():
		var found := _find_node_of_type(child, target_type)
		if found != null:
			return found
	return null
