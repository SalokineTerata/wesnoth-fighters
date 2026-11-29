class_name FightingCamera25D
extends Camera3D

## 2.5D Fighting Game Camera (ADR-004):
## - Narrow 24 deg perspective FOV (quasi-orthographic read on footsies/ranges)
## - Smooth midpoint tracking on (P1.x + P2.x) * 0.5 with bounded dynamic zoom
## - Neutral standing fighter occupies 45% of vertical screen height
## - Directional micro camera shake proportional to hitstop (Light / Medium / Heavy / Super)

enum HitImpactWeight {
	LIGHT = 0,
	MEDIUM = 1,
	HEAVY = 2,
	SUPER = 3,
}

@export_group("Fighters & Framing")
@export var p1_target_path: NodePath
@export var p2_target_path: NodePath
@export var reference_fighter_height: float = 1.85
@export var target_screen_height_ratio: float = 0.45
@export var target_fov_deg: float = 24.0
@export var stage_half_width: float = 7.5
@export var base_look_height: float = 1.08
@export var camera_height_offset: float = 1.52

@export_group("Dynamic Zoom & Smoothing")
@export var horizontal_padding_meters: float = 2.4
@export var max_zoom_out_distance: float = 13.8
@export var follow_speed: float = 11.0
@export var zoom_speed: float = 8.0
@export var jump_follow_weight: float = 0.28

var _p1_target: Node3D
var _p2_target: Node3D

var _neutral_distance: float = 9.67
var _current_focus: Vector3 = Vector3(0.0, 1.08, 0.0)
var _current_distance: float = 9.67

var _shake_timer: float = 0.0
var _shake_duration: float = 0.0
var _shake_amplitude: float = 0.0
var _shake_direction: Vector2 = Vector2.RIGHT

var _super_zoom_timer: float = 0.0
var _super_focus_point: Vector3 = Vector3.ZERO
var _super_zoom_distance: float = 6.8


func _ready() -> void:
	fov = target_fov_deg
	keep_aspect = Camera3D.KEEP_HEIGHT
	_neutral_distance = compute_neutral_distance(reference_fighter_height, target_screen_height_ratio, fov)
	_current_distance = _neutral_distance

	if not p1_target_path.is_empty():
		_p1_target = get_node_or_null(p1_target_path) as Node3D
	if not p2_target_path.is_empty():
		_p2_target = get_node_or_null(p2_target_path) as Node3D

	snap_to_targets()


func _process(delta: float) -> void:
	_update_framing(delta)
	_update_shake(delta)


## Assigns fighter Node3D references at runtime.
func set_fighters(p1: Node3D, p2: Node3D) -> void:
	_p1_target = p1
	_p2_target = p2
	if is_inside_tree():
		snap_to_targets()


## Snaps camera immediately to current fighter midpoint without damping.
func snap_to_targets() -> void:
	var target_state := _compute_target_focus_and_distance()
	_current_focus = target_state["focus"]
	_current_distance = target_state["distance"]
	_apply_camera_transform()


## Triggers directional micro screen-shake scaled to impact weight and hitstop frames.
func trigger_hit_shake(weight: int, direction: Vector2 = Vector2.RIGHT, hitstop_frames: int = 0) -> void:
	var base_amp := 0.025
	var default_frames := 6

	match weight:
		HitImpactWeight.LIGHT:
			base_amp = 0.025
			default_frames = 6
		HitImpactWeight.MEDIUM:
			base_amp = 0.055
			default_frames = 10
		HitImpactWeight.HEAVY:
			base_amp = 0.105
			default_frames = 15
		HitImpactWeight.SUPER:
			base_amp = 0.175
			default_frames = 22

	var effective_frames := hitstop_frames if hitstop_frames > 0 else default_frames
	var hitstop_scale := clampf(float(effective_frames) / float(maxi(default_frames, 1)), 0.75, 1.45)

	_shake_amplitude = base_amp * hitstop_scale
	_shake_duration = clampf((float(effective_frames) + 3.0) / 60.0, 0.08, 0.45)
	_shake_timer = _shake_duration
	_shake_direction = direction.normalized() if direction.length_squared() > 0.0001 else Vector2.RIGHT


## Temporarily zooms in during a Super Art activation flash.
func trigger_super_zoom(focus_world_pos: Vector3, duration_sec: float = 0.45, distance: float = 6.6) -> void:
	_super_focus_point = focus_world_pos
	_super_zoom_timer = maxf(duration_sec, 0.05)
	_super_zoom_distance = clampf(distance, 4.5, _neutral_distance)


## Computes exact camera distance so a fighter occupies target_ratio of vertical screen height.
static func compute_neutral_distance(fighter_height: float, target_ratio: float, vertical_fov_deg: float) -> float:
	var safe_ratio := clampf(target_ratio, 0.25, 0.85)
	var half_fov_rad := deg_to_rad(clampf(vertical_fov_deg, 12.0, 75.0) * 0.5)
	var view_height := fighter_height / safe_ratio
	return view_height / (2.0 * tan(half_fov_rad))


## Returns the current vertical screen fraction occupied by a standing fighter at Z=0.
func compute_screen_height_ratio(fighter_height: float = -1.0) -> float:
	var h := reference_fighter_height if fighter_height <= 0.0 else fighter_height
	var half_fov_rad := deg_to_rad(fov * 0.5)
	var visible_height := 2.0 * _current_distance * tan(half_fov_rad)
	return h / maxf(visible_height, 0.001)


func _update_framing(delta: float) -> void:
	var target_state := _compute_target_focus_and_distance()
	var target_focus: Vector3 = target_state["focus"]
	var target_distance: float = target_state["distance"]

	if _super_zoom_timer > 0.0:
		_super_zoom_timer = maxf(0.0, _super_zoom_timer - delta)
		target_focus = _super_focus_point
		target_distance = _super_zoom_distance

	var pos_alpha := 1.0 - exp(-follow_speed * delta)
	var zoom_alpha := 1.0 - exp(-zoom_speed * delta)
	_current_focus = _current_focus.lerp(target_focus, pos_alpha)
	_current_distance = lerpf(_current_distance, target_distance, zoom_alpha)

	_apply_camera_transform()


func _compute_target_focus_and_distance() -> Dictionary:
	if (
		_p1_target == null
		or not is_instance_valid(_p1_target)
		or _p2_target == null
		or not is_instance_valid(_p2_target)
		or not _p1_target.is_inside_tree()
		or not _p2_target.is_inside_tree()
	):
		return {
			"focus": Vector3(0.0, base_look_height, 0.0),
			"distance": _neutral_distance,
		}

	var p1_pos := _p1_target.global_position
	var p2_pos := _p2_target.global_position
	var mid_x := (p1_pos.x + p2_pos.x) * 0.5
	var max_y := maxf(p1_pos.y, p2_pos.y)
	var focus_y := base_look_height + maxf(0.0, max_y) * jump_follow_weight

	var separation := absf(p1_pos.x - p2_pos.x)
	var required_width := separation + horizontal_padding_meters
	var aspect := _get_viewport_aspect()
	var half_fov_rad := deg_to_rad(fov * 0.5)
	var width_distance := required_width / (2.0 * aspect * tan(half_fov_rad))
	var desired_distance := clampf(maxf(_neutral_distance, width_distance), _neutral_distance, max_zoom_out_distance)

	# Keep camera inside arena edges based on current half visible width.
	var half_visible_width := desired_distance * aspect * tan(half_fov_rad)
	var max_center_x := maxf(0.0, stage_half_width - half_visible_width * 0.85)
	mid_x = clampf(mid_x, -max_center_x, max_center_x)

	return {
		"focus": Vector3(mid_x, focus_y, 0.0),
		"distance": desired_distance,
	}


func _apply_camera_transform() -> void:
	var cam_pos := Vector3(_current_focus.x, camera_height_offset + (_current_focus.y - base_look_height), _current_distance)
	if is_inside_tree():
		look_at_from_position(cam_pos, _current_focus, Vector3.UP)
	else:
		position = cam_pos


func _update_shake(delta: float) -> void:
	if _shake_timer <= 0.0:
		h_offset = 0.0
		v_offset = 0.0
		return

	_shake_timer = maxf(0.0, _shake_timer - delta)
	var progress := 1.0 - (_shake_timer / maxf(_shake_duration, 0.001))
	var decay := (1.0 - progress) * (1.0 - progress)
	var osc := cos(progress * TAU * 3.5)

	h_offset = _shake_direction.x * _shake_amplitude * decay * osc
	v_offset = (_shake_direction.y * 0.7 + 0.3) * _shake_amplitude * decay * osc


func _get_viewport_aspect() -> float:
	var vp := get_viewport()
	if vp != null:
		var rect_size := vp.get_visible_rect().size
		# Fallback to 16:9 in headless mode where dummy viewports may report tiny/square sizes.
		if rect_size.x > 64.0 and rect_size.y > 64.0:
			return rect_size.x / rect_size.y
	return 16.0 / 9.0
