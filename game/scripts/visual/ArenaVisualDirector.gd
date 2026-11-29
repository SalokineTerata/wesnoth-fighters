class_name ArenaVisualDirector
extends Node3D

## Configures Godot 4.7 Forward+ LookDev for Weldyn Courtyard (ADR-001 / ADR-004):
## - ACES Filmic tonemapping + subtle pre-tonemapping glow
## - Strict ban on SDFGI / VoxelGI (RTX 2060 6GB VRAM & thermal protection)
## - Twilight directional arena light + dedicated 3-point lighting rigs for P1 & P2

const KEY_LIGHT_COLOR := Color("#FFF0D6")
const FILL_LIGHT_COLOR := Color("#7A9CC6")
const RIM_LIGHT_COLOR := Color("#DCEEFF")
const TWILIGHT_SUN_COLOR := Color("#F4C48E")
const SKY_TOP_COLOR := Color("#2D394B")
const SKY_HORIZON_COLOR := Color("#6D5B57")
const GROUND_BOUNCE_COLOR := Color("#3B4454")

@export_group("Fighters Tracking")
@export var p1_target_path: NodePath
@export var p2_target_path: NodePath
@export var fighter_chest_height: float = 1.28
@export var rig_follow_smoothing: float = 18.0

@export_group("RTX 2060 LookDev Budget")
@export var enable_lightweight_ssao: bool = true
@export var tonemap_exposure: float = 1.02
@export var glow_intensity: float = 0.25
@export var glow_hdr_threshold: float = 1.18
@export var arena_sun_energy: float = 1.35

@export_group("3-Point Fighter Rig")
@export var fighter_key_energy: float = 1.15
@export var fighter_fill_energy: float = 0.48
@export var fighter_rim_energy: float = 1.45
@export var rig_light_range: float = 6.2

var _world_environment: WorldEnvironment
var _environment: Environment
var _twilight_sun: DirectionalLight3D

var _p1_target: Node3D
var _p2_target: Node3D
var _p1_rig: Dictionary = {}
var _p2_rig: Dictionary = {}

var _base_sun_energy: float = 1.35
var _base_ambient_energy: float = 0.35


func _ready() -> void:
	_base_sun_energy = arena_sun_energy
	_setup_world_environment()
	_setup_twilight_sun()
	_p1_rig = _create_or_bind_fighter_rig("P1_LightRig", 1.0)
	_p2_rig = _create_or_bind_fighter_rig("P2_LightRig", -1.0)

	if not p1_target_path.is_empty():
		_p1_target = get_node_or_null(p1_target_path) as Node3D
	if not p2_target_path.is_empty():
		_p2_target = get_node_or_null(p2_target_path) as Node3D

	_update_rig_Immediate()


func _process(delta: float) -> void:
	_update_fighter_rig(_p1_rig, _p1_target, delta)
	_update_fighter_rig(_p2_rig, _p2_target, delta)


## Binds fighter roots dynamically at match initialization.
func set_fighters(p1: Node3D, p2: Node3D) -> void:
	_p1_target = p1
	_p2_target = p2
	if is_inside_tree():
		_update_rig_Immediate()


## Dims arena backdrop lighting during Super Art cinematics while keeping fighters crisp.
func set_super_dim(active: bool, dim_factor: float = 0.38) -> void:
	if _twilight_sun != null:
		_twilight_sun.light_energy = _base_sun_energy * (dim_factor if active else 1.0)
	if _environment != null:
		_environment.ambient_light_energy = _base_ambient_energy * (dim_factor if active else 1.0)


## Verifies ADR-001 RTX 2060 compliance (ACES active, SDFGI/VoxelGI strictly disabled).
func ensure_rtx2060_compliance() -> Dictionary:
	var voxel_gi_nodes := _find_voxel_gi_nodes(get_tree().root if is_inside_tree() else self)
	if _environment != null:
		_environment.sdfgi_enabled = false
		_environment.ssil_enabled = false
		_environment.ssr_enabled = false
		_environment.tonemap_mode = Environment.TONE_MAPPER_ACES

	return {
		"tonemap_aces": _environment != null and _environment.tonemap_mode == Environment.TONE_MAPPER_ACES,
		"sdfgi_disabled": _environment == null or not _environment.sdfgi_enabled,
		"voxel_gi_count": voxel_gi_nodes.size(),
		"compliant": (
			_environment != null
			and _environment.tonemap_mode == Environment.TONE_MAPPER_ACES
			and not _environment.sdfgi_enabled
			and voxel_gi_nodes.is_empty()
		)
	}


func _setup_world_environment() -> void:
	_world_environment = get_node_or_null("WorldEnvironment") as WorldEnvironment
	if _world_environment == null:
		_world_environment = WorldEnvironment.new()
		_world_environment.name = "WorldEnvironment"
		add_child(_world_environment)

	_environment = _world_environment.environment
	if _environment == null:
		_environment = Environment.new()
		_world_environment.environment = _environment

	var sky := Sky.new()
	var sky_mat := ProceduralSkyMaterial.new()
	sky_mat.sky_top_color = SKY_TOP_COLOR
	sky_mat.sky_horizon_color = SKY_HORIZON_COLOR
	sky_mat.ground_bottom_color = GROUND_BOUNCE_COLOR
	sky_mat.ground_horizon_color = SKY_HORIZON_COLOR
	sky_mat.sky_curve = 0.22
	sky_mat.sun_angle_max = 18.0
	sky.sky_material = sky_mat

	_environment.background_mode = Environment.BG_SKY
	_environment.sky = sky
	_environment.ambient_light_source = Environment.AMBIENT_SOURCE_SKY
	_environment.ambient_light_energy = _base_ambient_energy
	_environment.reflected_light_source = Environment.REFLECTION_SOURCE_SKY

	# ACES Filmic tonemapping (ADR-001 / ADR-004).
	_environment.tonemap_mode = Environment.TONE_MAPPER_ACES
	_environment.tonemap_exposure = tonemap_exposure
	_environment.tonemap_white = 6.0

	# Subtle pre-tonemapping glow restricted to HDR emissives (sparks, embers, magic).
	_environment.glow_enabled = true
	_environment.glow_intensity = glow_intensity
	_environment.glow_strength = 0.72
	_environment.glow_bloom = 0.06
	_environment.glow_hdr_threshold = glow_hdr_threshold
	_environment.glow_hdr_scale = 1.5
	_environment.glow_blend_mode = Environment.GLOW_BLEND_MODE_SOFTLIGHT

	# Hard thermal & VRAM guard for RTX 2060 6GB: zero SDFGI / SSIL / SSR.
	_environment.sdfgi_enabled = false
	_environment.ssil_enabled = false
	_environment.ssr_enabled = false

	_environment.ssao_enabled = enable_lightweight_ssao
	if enable_lightweight_ssao:
		_environment.ssao_radius = 0.65
		_environment.ssao_intensity = 1.1
		_environment.ssao_power = 1.4
		_environment.ssao_detail = 0.25


func _setup_twilight_sun() -> void:
	_twilight_sun = get_node_or_null("WeldynTwilightSun") as DirectionalLight3D
	if _twilight_sun == null:
		_twilight_sun = DirectionalLight3D.new()
		_twilight_sun.name = "WeldynTwilightSun"
		add_child(_twilight_sun)

	_twilight_sun.light_color = TWILIGHT_SUN_COLOR
	_twilight_sun.light_energy = arena_sun_energy
	_twilight_sun.light_indirect_energy = 0.35
	_twilight_sun.rotation_degrees = Vector3(-34.0, 28.0, 0.0)

	# Tight shadow frustum prevents peter-panning at fighter boots on Z=0 stone floor.
	_twilight_sun.shadow_enabled = true
	_twilight_sun.directional_shadow_mode = DirectionalLight3D.SHADOW_PARALLEL_2_SPLITS
	_twilight_sun.directional_shadow_max_distance = 32.0
	_twilight_sun.shadow_bias = 0.02
	_twilight_sun.shadow_normal_bias = 1.0


func _create_or_bind_fighter_rig(rig_name: String, default_side: float) -> Dictionary:
	var rig_root := get_node_or_null(rig_name) as Node3D
	if rig_root == null:
		rig_root = Node3D.new()
		rig_root.name = rig_name
		add_child(rig_root)

	var key_light := _ensure_spot(rig_root, "KeyLight", KEY_LIGHT_COLOR, fighter_key_energy, 44.0)
	var fill_light := _ensure_spot(rig_root, "FillLight", FILL_LIGHT_COLOR, fighter_fill_energy, 56.0)
	var rim_light := _ensure_spot(rig_root, "RimLight", RIM_LIGHT_COLOR, fighter_rim_energy, 40.0)

	# Key from horizontal front-upper camera side aiming at upper chest (avoids burning Y=0 floor).
	var key_offset := Vector3(-default_side * 1.85, 1.65, 3.20)
	var fill_offset := Vector3(default_side * 2.15, 1.35, 2.95)
	var rim_offset := Vector3(-default_side * 1.35, 2.15, -2.55)

	return {
		"root": rig_root,
		"key": key_light,
		"fill": fill_light,
		"rim": rim_light,
		"key_offset": key_offset,
		"fill_offset": fill_offset,
		"rim_offset": rim_offset,
	}


func _ensure_spot(parent: Node3D, node_name: String, color: Color, energy: float, angle: float) -> SpotLight3D:
	var light := parent.get_node_or_null(node_name) as SpotLight3D
	if light == null:
		light = SpotLight3D.new()
		light.name = node_name
		parent.add_child(light)

	light.light_color = color
	light.light_energy = energy
	light.light_indirect_energy = 0.0
	light.spot_range = rig_light_range
	light.spot_angle = angle
	light.spot_angle_attenuation = 1.35
	light.spot_attenuation = 1.25
	light.shadow_enabled = false
	return light


func _update_rig_Immediate() -> void:
	if not is_inside_tree():
		return
	_update_fighter_rig(_p1_rig, _p1_target, 1.0)
	_update_fighter_rig(_p2_rig, _p2_target, 1.0)


func _update_fighter_rig(rig: Dictionary, target: Node3D, delta: float) -> void:
	if rig.is_empty() or target == null or not is_instance_valid(target):
		return
	if not is_inside_tree() or not target.is_inside_tree():
		return

	var rig_root := rig["root"] as Node3D
	var focus_pos := target.global_position + Vector3(0.0, fighter_chest_height, 0.0)
	var alpha := clampf(rig_follow_smoothing * delta, 0.0, 1.0)
	rig_root.global_position = rig_root.global_position.lerp(target.global_position, alpha)

	_aim_light(rig["key"] as SpotLight3D, target.global_position + (rig["key_offset"] as Vector3), focus_pos)
	_aim_light(rig["fill"] as SpotLight3D, target.global_position + (rig["fill_offset"] as Vector3), focus_pos)
	_aim_light(rig["rim"] as SpotLight3D, target.global_position + (rig["rim_offset"] as Vector3), focus_pos)


func _aim_light(light: SpotLight3D, world_origin: Vector3, focus_pos: Vector3) -> void:
	if light == null:
		return
	light.global_position = world_origin
	if world_origin.distance_squared_to(focus_pos) > 0.001:
		light.look_at(focus_pos, Vector3.UP)


func _find_voxel_gi_nodes(node: Node) -> Array[Node]:
	var found: Array[Node] = []
	if node is VoxelGI:
		found.append(node)
	for child in node.get_children():
		found.append_array(_find_voxel_gi_nodes(child))
	return found
