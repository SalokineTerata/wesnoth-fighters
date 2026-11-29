class_name CombatVFXManager
extends Node3D

## Pooled Combat VFX Manager (ADR-004 / LookDev):
## - Zero runtime GC allocation during match via pre-allocated object pools
## - Distinct silhouette-safe readability:
##   * Hit: bright amber/gold directional sparks (#FFB347 -> #FFF0C2)
##   * Block (Guard): steel-blue shockwave ring + crisp deflections (#5BA4FF)
##   * Counter-Hit / Super: crimson/gold cross-flare & ring (#E02828 / #FFD147)
##   * Weapon Trail: lightweight active-frame ribbon behind sword/axe edge

enum SparkKind {
	HIT_LIGHT = 0,
	HIT_HEAVY = 1,
	BLOCK = 2,
	COUNTER_HIT = 3,
	SUPER = 4,
}

const COLOR_HIT_CORE := Color(1.55, 1.38, 0.92, 1.0)     # Warm HDR gold-white
const COLOR_HIT_OUTER := Color(1.45, 0.72, 0.22, 1.0)    # Vibrant amber-orange
const COLOR_BLOCK_RING := Color(0.36, 0.82, 1.65, 1.0)   # Steel blue (#5BA4FF HDR)
const COLOR_COUNTER_CORE := Color(1.75, 0.26, 0.22, 1.0) # Crimson flare
const COLOR_COUNTER_GOLD := Color(1.65, 1.18, 0.28, 1.0) # Royal gold accent

const DEFAULT_KONRADIN_TRAIL := Color(0.52, 0.74, 1.02, 0.50)
const DEFAULT_GRASHNAK_TRAIL := Color(1.02, 0.36, 0.18, 0.50)

const TRAIL_RIBBON_INNER_BLEND := 0.75  ## 0 = ruban garde-pointe complet, 0.75 = 25% distaux de la lame

@export_group("Pool Sizing")
@export var spark_pool_size: int = 16
@export var max_trail_slots: int = 4
@export var trail_max_samples: int = 12


class SparkInstance:
	var root: Node3D
	var ring_mesh: MeshInstance3D
	var ring_mat: StandardMaterial3D
	var cross_mesh: MeshInstance3D
	var cross_mat: StandardMaterial3D
	var rays: Array[MeshInstance3D] = []
	var ray_dirs: Array[Vector3] = []
	var ray_mat: StandardMaterial3D
	var active: bool = false
	var elapsed: float = 0.0
	var duration: float = 0.18
	var max_scale: float = 0.85
	var kind: int = SparkKind.HIT_LIGHT


class WeaponTrailSlot:
	var fighter_id: String = ""
	var mesh_instance: MeshInstance3D
	var immediate_mesh: ImmediateMesh
	var material: StandardMaterial3D
	var base_points: PackedVector3Array = PackedVector3Array()
	var tip_points: PackedVector3Array = PackedVector3Array()
	var color: Color = DEFAULT_KONRADIN_TRAIL
	var emitting: bool = false
	var active: bool = false
	var fade_timer: float = 0.0
	var fade_duration: float = 0.14


var _spark_pool: Array[SparkInstance] = []
var _trail_slots: Array[WeaponTrailSlot] = []
var _quad_mesh: QuadMesh
var _ring_torus: TorusMesh
var _ray_quad: QuadMesh


func _ready() -> void:
	_init_shared_meshes()
	_init_spark_pool()
	_init_trail_pool()


func _process(delta: float) -> void:
	_update_sparks(delta)
	_update_trails(delta)


## Spawns amber/gold directional sparks for normal/heavy Hit (never obscures defender pose).
func spawn_hit_spark(world_pos: Vector3, direction: Vector2 = Vector2.RIGHT, is_heavy: bool = false) -> void:
	var kind := SparkKind.HIT_HEAVY if is_heavy else SparkKind.HIT_LIGHT
	var dur := 0.24 if is_heavy else 0.18
	var scale := 1.05 if is_heavy else 0.85
	_activate_spark(kind, world_pos, direction, dur, scale)


## Spawns unmistakable steel-blue shield ring + sparks on Block (Guard).
func spawn_block_spark(world_pos: Vector3, facing_sign: float = 1.0, is_heavy: bool = false) -> void:
	var dir := Vector2(-facing_sign, 0.15).normalized()
	var dur := 0.24 if is_heavy else 0.22
	var scale := 1.05 if is_heavy else 0.90
	_activate_spark(SparkKind.BLOCK, world_pos, dir, dur, scale)


## Spawns crimson/gold cross-flare for Counter-Hit.
func spawn_counter_spark(world_pos: Vector3, direction: Vector2 = Vector2.RIGHT) -> void:
	_activate_spark(SparkKind.COUNTER_HIT, world_pos, direction, 0.26, 1.15)


## Spawns crimson/gold Super Art burst flare.
func spawn_super_flash(world_pos: Vector3) -> void:
	_activate_spark(SparkKind.SUPER, world_pos, Vector2.UP, 0.28, 1.25)


## Starts recording a weapon ribbon trail during Active attack frames.
func begin_weapon_trail(fighter_id: String, trail_color: Color = DEFAULT_KONRADIN_TRAIL) -> void:
	var slot := _get_or_assign_trail_slot(fighter_id)
	if slot == null:
		return
	slot.fighter_id = fighter_id
	slot.color = trail_color
	slot.emitting = true
	slot.active = true
	slot.fade_timer = 0.0
	slot.base_points.clear()
	slot.tip_points.clear()
	slot.immediate_mesh.clear_surfaces()
	slot.mesh_instance.visible = true


## Appends weapon hilt/tip samples while an attack's Active frames are running.
func update_weapon_trail(fighter_id: String, base_world_pos: Vector3, tip_world_pos: Vector3) -> void:
	var slot := _find_trail_slot(fighter_id)
	if slot == null or not slot.emitting:
		return

	if slot.tip_points.size() > 0:
		var last_tip := slot.tip_points[slot.tip_points.size() - 1]
		if last_tip.distance_squared_to(tip_world_pos) < 0.0004:
			return

	# Ruban limite au tiers distal de la lame : lecture nette sans masquer visages/torses des combattants.
	slot.base_points.append(base_world_pos.lerp(tip_world_pos, TRAIL_RIBBON_INNER_BLEND))
	slot.tip_points.append(tip_world_pos)
	if slot.base_points.size() > trail_max_samples:
		slot.base_points.remove_at(0)
		slot.tip_points.remove_at(0)


## Coupe net tous les rubans (nouveau round / nouveau match) : aucun ruban residuel d'une partie precedente.
func reset_trails() -> void:
	for slot in _trail_slots:
		slot.emitting = false
		slot.active = false
		slot.fade_timer = 0.0
		slot.base_points.clear()
		slot.tip_points.clear()
		slot.immediate_mesh.clear_surfaces()
		slot.mesh_instance.visible = false


## Ends Active weapon trail emission and lets existing ribbon fade out cleanly.
func end_weapon_trail(fighter_id: String) -> void:
	var slot := _find_trail_slot(fighter_id)
	if slot == null:
		return
	slot.emitting = false
	slot.fade_timer = slot.fade_duration


func _init_shared_meshes() -> void:
	_quad_mesh = QuadMesh.new()
	_quad_mesh.size = Vector2(0.42, 0.42)

	_ring_torus = TorusMesh.new()
	_ring_torus.inner_radius = 0.34
	_ring_torus.outer_radius = 0.42
	_ring_torus.rings = 24
	_ring_torus.ring_segments = 8

	_ray_quad = QuadMesh.new()
	_ray_quad.size = Vector2(0.28, 0.045)


func _init_spark_pool() -> void:
	for i in range(spark_pool_size):
		var inst := SparkInstance.new()
		inst.root = Node3D.new()
		inst.root.name = "SparkPool_%d" % i
		inst.root.visible = false
		add_child(inst.root)

		inst.ring_mat = _create_vfx_material(COLOR_HIT_CORE)
		inst.ring_mesh = MeshInstance3D.new()
		inst.ring_mesh.mesh = _ring_torus
		inst.ring_mesh.material_override = inst.ring_mat
		inst.ring_mesh.rotation_degrees = Vector3(90.0, 0.0, 0.0)
		inst.root.add_child(inst.ring_mesh)

		inst.cross_mat = _create_vfx_material(COLOR_HIT_CORE)
		inst.cross_mesh = MeshInstance3D.new()
		inst.cross_mesh.mesh = _quad_mesh
		inst.cross_mesh.material_override = inst.cross_mat
		inst.root.add_child(inst.cross_mesh)

		inst.ray_mat = _create_vfx_material(COLOR_HIT_OUTER)
		for r in range(6):
			var ray := MeshInstance3D.new()
			ray.mesh = _ray_quad
			ray.material_override = inst.ray_mat
			inst.root.add_child(ray)
			inst.rays.append(ray)
			inst.ray_dirs.append(Vector3.RIGHT)

		_spark_pool.append(inst)


func _init_trail_pool() -> void:
	for i in range(max_trail_slots):
		var slot := WeaponTrailSlot.new()
		slot.immediate_mesh = ImmediateMesh.new()
		slot.material = _create_vfx_material(DEFAULT_KONRADIN_TRAIL)
		slot.material.cull_mode = BaseMaterial3D.CULL_DISABLED
		slot.material.vertex_color_use_as_albedo = true

		slot.mesh_instance = MeshInstance3D.new()
		slot.mesh_instance.name = "WeaponTrail_%d" % i
		slot.mesh_instance.mesh = slot.immediate_mesh
		slot.mesh_instance.material_override = slot.material
		slot.mesh_instance.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		slot.mesh_instance.visible = false
		add_child(slot.mesh_instance)

		_trail_slots.append(slot)


func _create_vfx_material(base_color: Color) -> StandardMaterial3D:
	var mat := StandardMaterial3D.new()
	mat.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	mat.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
	mat.blend_mode = BaseMaterial3D.BLEND_MODE_ADD
	mat.depth_draw_mode = BaseMaterial3D.DEPTH_DRAW_DISABLED
	mat.no_depth_test = true
	mat.render_priority = 4
	mat.albedo_color = base_color
	return mat


func _activate_spark(kind: int, world_pos: Vector3, dir_2d: Vector2, duration: float, max_scale: float) -> void:
	var inst := _acquire_spark_slot()
	if inst == null:
		return

	inst.active = true
	inst.elapsed = 0.0
	inst.duration = duration
	inst.max_scale = max_scale
	inst.kind = kind

	# Place slightly in front of Z=0 plane (+0.18m) so sparks read crisply without z-fighting.
	inst.root.global_position = Vector3(world_pos.x, world_pos.y, world_pos.z + 0.18)
	inst.root.visible = true

	var base_dir := dir_2d.normalized() if dir_2d.length_squared() > 0.0001 else Vector2.RIGHT
	var base_angle := atan2(base_dir.y, base_dir.x)

	match kind:
		SparkKind.BLOCK:
			inst.ring_mesh.visible = true
			inst.ring_mat.albedo_color = COLOR_BLOCK_RING
			inst.cross_mat.albedo_color = COLOR_BLOCK_RING
			inst.ray_mat.albedo_color = COLOR_BLOCK_RING
		SparkKind.COUNTER_HIT, SparkKind.SUPER:
			inst.ring_mesh.visible = true
			inst.ring_mat.albedo_color = COLOR_COUNTER_GOLD
			inst.cross_mat.albedo_color = COLOR_COUNTER_CORE
			inst.ray_mat.albedo_color = COLOR_COUNTER_GOLD
		_:
			inst.ring_mesh.visible = true
			inst.ring_mat.albedo_color = COLOR_HIT_OUTER
			inst.cross_mat.albedo_color = COLOR_HIT_CORE
			inst.ray_mat.albedo_color = COLOR_HIT_OUTER

	# Configure directional rays radiating outward so center silhouette stays clear.
	for i in range(inst.rays.size()):
		var spread := (float(i) - 2.5) * (0.42 if kind == SparkKind.BLOCK else 0.28)
		var angle := base_angle + spread
		var ray_dir := Vector3(cos(angle), sin(angle), 0.0)
		inst.ray_dirs[i] = ray_dir
		inst.rays[i].rotation = Vector3(0.0, 0.0, angle)
		inst.rays[i].position = ray_dir * 0.12
		inst.rays[i].scale = Vector3(1.0, 1.0, 1.0)


func _acquire_spark_slot() -> SparkInstance:
	var oldest: SparkInstance = _spark_pool[0] if _spark_pool.size() > 0 else null
	for inst in _spark_pool:
		if not inst.active:
			return inst
		if inst.elapsed > oldest.elapsed:
			oldest = inst
	return oldest


func _update_sparks(delta: float) -> void:
	for inst in _spark_pool:
		if not inst.active:
			continue

		inst.elapsed += delta
		var t := clampf(inst.elapsed / maxf(inst.duration, 0.001), 0.0, 1.0)
		if t >= 1.0:
			inst.active = false
			inst.root.visible = false
			continue

		var ease_out := 1.0 - pow(1.0 - t, 2.5)
		var fade := pow(1.0 - t, 1.6)

		# Sharp center flash that shrinks smoothly so impact reads clearly while keeping defender pose visible.
		var core_scale := lerpf(inst.max_scale * 0.72, 0.10, ease_out)
		inst.cross_mesh.scale = Vector3(core_scale, core_scale * 0.45, 1.0)
		inst.cross_mesh.rotation.z = t * 1.4
		inst.cross_mat.albedo_color.a = fade

		if inst.ring_mesh.visible:
			var ring_scale := lerpf(0.25, inst.max_scale * 1.35, ease_out)
			inst.ring_mesh.scale = Vector3(ring_scale, ring_scale, ring_scale)
			inst.ring_mat.albedo_color.a = fade * 0.9

		inst.ray_mat.albedo_color.a = fade
		for i in range(inst.rays.size()):
			var ray_travel := lerpf(0.10, inst.max_scale * 1.15, ease_out)
			inst.rays[i].position = inst.ray_dirs[i] * ray_travel
			inst.rays[i].scale = Vector3(lerpf(1.25, 0.45, t), lerpf(1.0, 0.25, t), 1.0)


func _find_trail_slot(fighter_id: String) -> WeaponTrailSlot:
	for slot in _trail_slots:
		if slot.active and slot.fighter_id == fighter_id:
			return slot
	return null


func _get_or_assign_trail_slot(fighter_id: String) -> WeaponTrailSlot:
	var existing := _find_trail_slot(fighter_id)
	if existing != null:
		return existing
	for slot in _trail_slots:
		if not slot.active:
			return slot
	return _trail_slots[0] if _trail_slots.size() > 0 else null


func _update_trails(delta: float) -> void:
	for slot in _trail_slots:
		if not slot.active:
			continue

		var global_alpha := 1.0
		if not slot.emitting:
			slot.fade_timer = maxf(0.0, slot.fade_timer - delta)
			global_alpha = slot.fade_timer / maxf(slot.fade_duration, 0.001)
			if slot.fade_timer <= 0.0:
				slot.active = false
				slot.mesh_instance.visible = false
				slot.immediate_mesh.clear_surfaces()
				continue

		_rebuild_trail_mesh(slot, global_alpha)


func _catmull_rom(p0: Vector3, p1: Vector3, p2: Vector3, p3: Vector3, t: float) -> Vector3:
	var t2 := t * t
	var t3 := t2 * t
	return 0.5 * (
		(2.0 * p1)
		+ (-p0 + p2) * t
		+ (2.0 * p0 - 5.0 * p1 + 4.0 * p2 - p3) * t2
		+ (-p0 + 3.0 * p1 - 3.0 * p2 + p3) * t3
	)


func _rebuild_trail_mesh(slot: WeaponTrailSlot, global_alpha: float) -> void:
	slot.immediate_mesh.clear_surfaces()
	var count := slot.base_points.size()
	if count < 2:
		return

	# Subdivide into >= 6 smooth Catmull-Rom curved segments with tapered tail width (0% -> 100%)
	var seg_sub := maxi(2, ceili(6.0 / float(count - 1)))
	var total_steps := (count - 1) * seg_sub

	slot.immediate_mesh.surface_begin(Mesh.PRIMITIVE_TRIANGLE_STRIP)
	for s in range(total_steps + 1):
		var u := float(s) / float(total_steps)
		var f_idx := u * float(count - 1)
		var i1 := mini(int(floor(f_idx)), count - 2)
		var lt := f_idx - float(i1)
		var i0 := maxi(0, i1 - 1)
		var i2 := i1 + 1
		var i3 := mini(count - 1, i1 + 2)

		var tip_p := _catmull_rom(slot.tip_points[i0], slot.tip_points[i1], slot.tip_points[i2], slot.tip_points[i3], lt)
		var inner_p := _catmull_rom(slot.base_points[i0], slot.base_points[i1], slot.base_points[i2], slot.base_points[i3], lt)

		# Taper ribbon width cleanly to 0 at tail (u=0 -> tip_p, u>=0.35 -> full 25% distal width)
		var width_taper := clampf(u / 0.35, 0.0, 1.0)
		var tapered_base := tip_p.lerp(inner_p, width_taper)

		var tip_col := slot.color
		tip_col.a = slot.color.a * u * global_alpha

		var base_col := slot.color
		base_col.a = slot.color.a * u * 0.18 * global_alpha

		slot.immediate_mesh.surface_set_color(base_col)
		slot.immediate_mesh.surface_add_vertex(tapered_base)

		slot.immediate_mesh.surface_set_color(tip_col)
		slot.immediate_mesh.surface_add_vertex(tip_p)
	slot.immediate_mesh.surface_end()
