class_name MainArenaController
extends Node3D

## Controleur principal de l'Arene 3D Wesnoth Fighters v1.1 (ADR-001 & ADR-004).
## Assemble et orchestre a 60 Hz deterministes :
## - CombatSimulation60Hz (moteur deterministe entiers fixes)
## - FighterAnimator3D x2 (squelettes 24 os & clips 60 Hz)
## - ArenaVisualDirector (ACES Filmic, eclairage 3-points, ciel de Weldyn)
## - FightingCamera25D (FOV 24 deg, cadrage auto 45 %, hit-shake, super-zoom)
## - CombatVFXManager (hit sparks, block sparks, slash trails, super flash)
## - CombatAudioManager (bus Master+Limiteur, BGM, SFX, sidechain ducking)
## - CombatHUD, FrameDataOverlay & TitleAndSelectOverlay (100 % Manette Xbox First)

const _CombatSimulation60Hz = preload("res://scripts/combat/CombatSimulation60Hz.gd")
const _FighterState = preload("res://scripts/combat/FighterState.gd")
const _FixedAABB2D = preload("res://scripts/combat/FixedAABB2D.gd")
const _InputRingBuffer = preload("res://scripts/combat/InputRingBuffer.gd")
const _FighterAnimator3D = preload("res://scripts/visual/FighterAnimator3D.gd")
const _ArenaVisualDirector = preload("res://scripts/visual/ArenaVisualDirector.gd")
const _FightingCamera25D = preload("res://scripts/visual/FightingCamera25D.gd")
const _CombatVFXManager = preload("res://scripts/visual/CombatVFXManager.gd")
const _CombatAudioManager = preload("res://scripts/audio/CombatAudioManager.gd")
const _CombatHUD = preload("res://scripts/ui/CombatHUD.gd")
const _FrameDataOverlay = preload("res://scripts/ui/FrameDataOverlay.gd")
const _TitleAndSelectOverlay = preload("res://scripts/ui/TitleAndSelectOverlay.gd")

const FIXED_TO_METERS: float = 0.001
const SHADER_FIGHTER := preload("res://shaders/wesnoth_stylized_pbr.gdshader")
const SHADER_STAGE := preload("res://shaders/wesnoth_stage_pbr.gdshader")

const FIGHTER_GLB_PATHS: Dictionary = {
	"swordsman_weldyn": "res://assets/characters/char_swordsman_weldyn.glb",
	"grunt_northerner": "res://assets/characters/char_grunt_northerner.glb",
}

const FIGHTER_JSON_PATHS: Dictionary = {
	"swordsman_weldyn": "res://data/fighters/swordsman_weldyn.json",
	"grunt_northerner": "res://data/fighters/grunt_northerner.json",
}

const FIGHTER_RIM_COLORS: Dictionary = {
	"swordsman_weldyn": Color("#DCEEFF"), # Rim bleu-blanc froid (ADR-002 8.4)
	"grunt_northerner": Color("#DCEEFF"), # Rim bleu-blanc froid (ADR-002 8.4)
}

const TRAIL_PRESEED_SAMPLES: int = 2

const FIGHTER_TRAIL_COLORS: Dictionary = {
	"swordsman_weldyn": Color(0.62, 0.82, 1.05, 0.50),
	"grunt_northerner": Color(1.02, 0.36, 0.18, 0.50),
}

const STAGE_GLB_PATH: String = "res://assets/stages/stage_weldyn_courtyard.glb"

var sim: _CombatSimulation60Hz = null

var _stage_root: Node3D
var _visual_director: _ArenaVisualDirector
var _camera: _FightingCamera25D
var _fighters_root: Node3D
var _p1_animator: _FighterAnimator3D
var _p2_animator: _FighterAnimator3D
var _vfx_manager: _CombatVFXManager
var _audio_manager: _CombatAudioManager
var _hud: _CombatHUD
var _frame_data_overlay: _FrameDataOverlay
var _title_overlay: _TitleAndSelectOverlay

var _debug_boxes_fill_inst: MeshInstance3D
var _debug_boxes_fill_mesh: ImmediateMesh
var _debug_boxes_wire_inst: MeshInstance3D
var _debug_boxes_wire_mesh: ImmediateMesh

var _p1_shader_mats: Array[ShaderMaterial] = []
var _p2_shader_mats: Array[ShaderMaterial] = []

var _match_active: bool = false
var _demo_mode: bool = false
var _training_mode: bool = false
var _match_over: bool = false
var _waiting_next_round: bool = false
var _round_transition_timer: float = 0.0
var _demo_rematch_timer: float = 0.0
var _rounds_to_win: int = 2
var _p1_rounds_won: int = 0
var _p2_rounds_won: int = 0
var _round_number: int = 1
var _current_config: Dictionary = {}

var _demo_banner_layer: CanvasLayer
var _demo_banner_panel: PanelContainer
var _demo_banner_label: Label
var _demo_pulse_clock: float = 0.0

var _hitboxes_visible: bool = false
var _step_mode_paused: bool = false
var _training_regen_idle_frames: int = 0

var _p1_prev_state: int = -1
var _p2_prev_state: int = -1
var _p1_trail_active: bool = false
var _trail_pre_samples: Array = [[], []]  ## derniers echantillons arme (STARTUP) par slot
var _p2_trail_active: bool = false

var _p1_hit_flash: float = 0.0
var _p2_hit_flash: float = 0.0
var _p1_guard_flash: float = 0.0
var _p2_guard_flash: float = 0.0
var _super_dim_timer: float = 0.0

var _last_move_name: String = "—"
var _last_startup: int = 0
var _last_active: int = 0
var _last_recovery: int = 0
var _last_advantage: int = 0
var _last_scaling_pct: int = 100
var _prev_p1_input_mask: int = 0


func _ready() -> void:
	_ensure_scene_nodes()
	_setup_stage()
	_setup_debug_boxes_renderer()
	_setup_demo_banner()
	_connect_ui_signals()

	sim = _CombatSimulation60Hz.new()
	if _visual_director != null:
		_visual_director.ensure_rtx2060_compliance()

	# Attract Mode : lance automatiquement le mode Demonstration (IA vs IA) au demarrage
	start_demo_mode()


func _exit_tree() -> void:
	if _audio_manager != null and is_instance_valid(_audio_manager):
		for child in _audio_manager.get_children():
			if child is AudioStreamPlayer:
				var p := child as AudioStreamPlayer
				p.stop()
				p.stream = null


func _unhandled_input(event: InputEvent) -> void:
	if not _match_active:
		return

	# En mode Demo (Attract Mode), Start / A (Xbox) ou Entree / Echap (Clavier) ouvrent le menu principal
	if _demo_mode:
		if event is InputEventJoypadButton and event.pressed:
			var jb_demo := event as InputEventJoypadButton
			if jb_demo.button_index == JOY_BUTTON_START or jb_demo.button_index == JOY_BUTTON_A:
				_return_to_title_menu()
				get_viewport().set_input_as_handled()
				return
		if event is InputEventKey and event.pressed and not event.echo:
			var kev_demo := event as InputEventKey
			if kev_demo.keycode == KEY_ENTER or kev_demo.keycode == KEY_KP_ENTER or kev_demo.keycode == KEY_ESCAPE:
				_return_to_title_menu()
				get_viewport().set_input_as_handled()
				return

	# Toggle FrameDataOverlay avec bouton Xbox View (Back) si l'overlay n'est pas deja actif
	if event is InputEventJoypadButton and event.pressed:
		var jb := event as InputEventJoypadButton
		if jb.button_index == JOY_BUTTON_BACK and _frame_data_overlay != null and not _frame_data_overlay.is_overlay_visible():
			_frame_data_overlay.set_overlay_visible(true)
			get_viewport().set_input_as_handled()
			return
		if jb.button_index == JOY_BUTTON_START:
			_return_to_title_menu()
			get_viewport().set_input_as_handled()
			return

	if event is InputEventKey and event.pressed and not event.echo:
		var kev := event as InputEventKey
		if kev.keycode == KEY_ESCAPE:
			_return_to_title_menu()
			get_viewport().set_input_as_handled()


func _physics_process(_delta: float) -> void:
	if not _match_active or sim == null:
		return
	if _step_mode_paused:
		return
	if _waiting_next_round or _match_over:
		return

	var p1_in: int = -1 if int(sim.ai_levels[0]) > 0 else _read_player_input_mask(0)
	var p2_in: int = -1 if int(sim.ai_levels[1]) > 0 else _read_player_input_mask(1)
	step_simulation_frame(p1_in, p2_in)


func _process(delta: float) -> void:
	_update_shader_feedback(delta)

	if _demo_mode and _demo_banner_layer != null:
		var title_hidden: bool = (_title_overlay == null or not _title_overlay.visible)
		_demo_banner_layer.visible = _match_active and title_hidden
		if _demo_banner_layer.visible and _demo_banner_label != null:
			_demo_pulse_clock += delta
			_demo_banner_label.modulate.a = 0.80 + 0.20 * sin(_demo_pulse_clock * 4.0)

	if _super_dim_timer > 0.0:
		_super_dim_timer -= delta
		if _super_dim_timer <= 0.0 and _visual_director != null:
			_visual_director.set_super_dim(false)

	if _waiting_next_round and not _match_over:
		_round_transition_timer -= delta
		if _round_transition_timer <= 0.0:
			_start_next_round()

	if _demo_mode and _match_over:
		_demo_rematch_timer -= delta
		if _demo_rematch_timer <= 0.0:
			var next_cfg := _current_config.duplicate(true)
			next_cfg["rng_seed"] = int(next_cfg.get("rng_seed", 0x5EED1001)) + 1
			start_match(next_cfg)


# ==============================================================================
# API PUBLIQUE D'INTEGRATION & TESTS HEADLESS / CAPTURE
# ==============================================================================

func start_demo_mode(ai_difficulty: int = 6) -> void:
	start_match({
		"mode": "DEMO_AI",
		"p1_fighter": "swordsman_weldyn",
		"p2_fighter": "grunt_northerner",
		"ai_difficulty": ai_difficulty,
		"training_hud": false,
		"rounds_to_win": 2,
	})


func is_demo_mode() -> bool:
	return _demo_mode


func is_demo_banner_visible() -> bool:
	return _demo_banner_layer != null and _demo_banner_layer.visible


func start_match(config: Dictionary) -> void:
	_current_config = config.duplicate(true)
	var mode: String = str(config.get("mode", "VS_AI"))
	var p1_id: String = str(config.get("p1_fighter", "swordsman_weldyn"))
	var p2_id: String = str(config.get("p2_fighter", "grunt_northerner"))
	var ai_diff: int = int(config.get("ai_difficulty", 5))
	var show_training_hud: bool = bool(config.get("training_hud", mode == "TRAINING"))
	var seed_val: int = int(config.get("rng_seed", 0x5EED1001))

	_demo_mode = (mode == "DEMO_AI")
	_training_mode = (mode == "TRAINING")
	_rounds_to_win = maxi(1, int(config.get("rounds_to_win", 2)))
	_p1_rounds_won = 0
	_p2_rounds_won = 0
	_round_number = 1
	_match_over = false
	_waiting_next_round = false
	_demo_rematch_timer = 0.0
	_step_mode_paused = false
	_training_regen_idle_frames = 0
	_prev_p1_input_mask = 0
	_last_move_name = "—"
	_last_startup = 0
	_last_active = 0
	_last_recovery = 0
	_last_advantage = 0
	_last_scaling_pct = 100

	_spawn_fighters(p1_id, p2_id)

	var p1_json: String = str(FIGHTER_JSON_PATHS.get(p1_id, FIGHTER_JSON_PATHS["swordsman_weldyn"]))
	var p2_json: String = str(FIGHTER_JSON_PATHS.get(p2_id, FIGHTER_JSON_PATHS["grunt_northerner"]))
	sim.setup_match(p1_json, p2_json, seed_val)

	if mode == "DEMO_AI":
		var demo_diff: int = int(config.get("ai_difficulty", 6))
		sim.set_ai_level(0, demo_diff)
		sim.set_ai_level(1, demo_diff)
	elif mode == "VS_AI":
		sim.set_ai_level(0, 0)
		sim.set_ai_level(1, ai_diff)
	else:
		sim.set_ai_level(0, 0)
		sim.set_ai_level(1, 0)

	if _training_mode:
		sim.get_fighter(0).meter = sim.get_fighter(0).max_meter
		sim.get_fighter(1).meter = sim.get_fighter(1).max_meter

	var f1: _FighterState = sim.get_fighter(0)
	var f2: _FighterState = sim.get_fighter(1)

	var p1_hud_data: Dictionary = (config.get("p1_data", {}) as Dictionary).duplicate()
	p1_hud_data["id"] = p1_id
	p1_hud_data["display_name"] = f1.data.get("display_name", p1_hud_data.get("display_name", "SIR KONRADIN"))
	p1_hud_data["max_hp"] = f1.max_hp

	var p2_hud_data: Dictionary = (config.get("p2_data", {}) as Dictionary).duplicate()
	p2_hud_data["id"] = p2_id
	p2_hud_data["display_name"] = f2.data.get("display_name", p2_hud_data.get("display_name", "GRASHNAK"))
	p2_hud_data["max_hp"] = f2.max_hp

	if _hud != null:
		_hud.visible = true
		_hud.configure_match(p1_hud_data, p2_hud_data, "TRAINING" if _training_mode else "VERSUS", _rounds_to_win)
		_hud.set_rounds_won(0, 0, _rounds_to_win)
		if not _training_mode and not _demo_mode:
			_hud.announce_round_start(_round_number, false)

	if _frame_data_overlay != null:
		_frame_data_overlay.clear_history()
		_frame_data_overlay.set_hitboxes_enabled(show_training_hud)
		_hitboxes_visible = show_training_hud
		_frame_data_overlay.set_overlay_visible(show_training_hud)

	if _title_overlay != null:
		_title_overlay.hide_overlay()

	_set_demo_banner_visible(_demo_mode)

	_match_active = true
	_sync_visuals_from_sim()
	if _camera != null:
		_camera.snap_to_targets()
	_redraw_debug_boxes()


func step_simulation_frame(p1_input: int, p2_input: int) -> void:
	if sim == null:
		return

	var prev_f1_state: int = sim.get_fighter(0).state
	var prev_f2_state: int = sim.get_fighter(1).state

	sim.step_frame(p1_input, p2_input)

	var f1: _FighterState = sim.get_fighter(0)
	var f2: _FighterState = sim.get_fighter(1)

	# En mode Entrainement, le timer reste infini et la vie se regenere des que le combo est termine
	if _training_mode:
		sim.round_timer_frames = _CombatSimulation60Hz.ROUND_TIME_FRAMES
		if f1.state == _FighterState.State.IDLE and f2.state == _FighterState.State.IDLE:
			_training_regen_idle_frames += 1
			if _training_regen_idle_frames >= 75:
				f1.hp = f1.max_hp
				f2.hp = f2.max_hp
				f1.meter = f1.max_meter
				f2.meter = f2.max_meter
		else:
			_training_regen_idle_frames = 0

	# Les animateurs sont synchronises AVANT l'echantillonnage des trainees : la pointe de l'arme
	# est ainsi lue sur la pose de la frame courante (et non celle de la frame precedente).
	_sync_visuals_from_sim()
	_handle_attack_whoosh_and_trails(0, f1, prev_f1_state)
	_handle_attack_whoosh_and_trails(1, f2, prev_f2_state)
	_process_sim_events()

	_sync_hud_from_sim()
	_sync_frame_data_from_sim(p1_input)
	_redraw_debug_boxes()

	_p1_prev_state = f1.state
	_p2_prev_state = f2.state


func set_hitboxes_visible(enabled: bool) -> void:
	_hitboxes_visible = enabled
	if _frame_data_overlay != null:
		_frame_data_overlay.set_hitboxes_enabled(enabled)
	_redraw_debug_boxes()


func get_node_audit() -> Dictionary:
	return {
		"stage_loaded": _stage_root != null and _stage_root.get_child_count() > 0,
		"visual_director_ready": _visual_director != null and _visual_director.ensure_rtx2060_compliance().get("compliant", false),
		"camera_ready": _camera != null and is_equal_approx(_camera.fov, 24.0),
		"p1_rig_ready": _p1_animator != null and _p1_animator.is_rig_ready(),
		"p2_rig_ready": _p2_animator != null and _p2_animator.is_rig_ready(),
		"vfx_ready": _vfx_manager != null,
		"audio_ready": _audio_manager != null,
		"hud_ready": _hud != null,
		"frame_data_ready": _frame_data_overlay != null,
		"title_overlay_ready": _title_overlay != null,
		"p1_shader_count": _p1_shader_mats.size(),
		"p2_shader_count": _p2_shader_mats.size(),
	}


# ==============================================================================
# ASSEMBLAGE DES SYSTEMES & SHADERS PBR
# ==============================================================================

func _ensure_scene_nodes() -> void:
	_stage_root = _get_or_create_node("StageRoot", Node3D) as Node3D
	_visual_director = _get_or_create_node("ArenaVisualDirector", _ArenaVisualDirector) as _ArenaVisualDirector
	_camera = _get_or_create_node("FightingCamera25D", _FightingCamera25D) as _FightingCamera25D
	_fighters_root = _get_or_create_node("FightersRoot", Node3D) as Node3D
	_vfx_manager = _get_or_create_node("CombatVFXManager", _CombatVFXManager) as _CombatVFXManager
	_audio_manager = _get_or_create_node("CombatAudioManager", _CombatAudioManager) as _CombatAudioManager
	_hud = _get_or_create_node("CombatHUD", _CombatHUD) as _CombatHUD
	_frame_data_overlay = _get_or_create_node("FrameDataOverlay", _FrameDataOverlay) as _FrameDataOverlay
	_title_overlay = _get_or_create_node("TitleAndSelectOverlay", _TitleAndSelectOverlay) as _TitleAndSelectOverlay

	if _camera != null:
		_camera.current = true


func _get_or_create_node(node_name: String, script_or_type: Variant) -> Node:
	var existing: Node = get_node_or_null(node_name)
	if existing != null:
		return existing
	var created: Node = script_or_type.new()
	created.name = node_name
	add_child(created)
	return created


func _setup_stage() -> void:
	if _stage_root == null:
		return
	if _stage_root.get_child_count() == 0:
		var packed: PackedScene = ResourceLoader.load(STAGE_GLB_PATH) as PackedScene
		if packed != null:
			var stage_inst := packed.instantiate() as Node3D
			stage_inst.name = "WeldynCourtyard"
			_stage_root.add_child(stage_inst)
		else:
			push_error("MainArenaController: impossible de charger " + STAGE_GLB_PATH)
			return

	_apply_stage_shader(_stage_root)


func _apply_stage_shader(root_node: Node) -> void:
	if root_node is MeshInstance3D:
		var mi := root_node as MeshInstance3D
		if mi.mesh != null:
			for s in range(mi.mesh.get_surface_count()):
				var src_mat := mi.get_active_material(s)
				if src_mat is BaseMaterial3D:
					var bm := src_mat as BaseMaterial3D
					# Preserve les flammes emissives des braseros sans ecrasement par le stage shader
					if bm.emission_enabled:
						continue
					var smat := ShaderMaterial.new()
					smat.shader = SHADER_STAGE
					if bm.albedo_texture != null:
						smat.set_shader_parameter("albedo_texture", bm.albedo_texture)
					if bm.normal_texture != null:
						smat.set_shader_parameter("normal_texture", bm.normal_texture)
					var orm_tex: Texture2D = bm.roughness_texture if bm.roughness_texture != null else bm.ao_texture
					if orm_tex != null:
						smat.set_shader_parameter("orm_texture", orm_tex)
					smat.set_shader_parameter("albedo_tint", bm.albedo_color)
					smat.set_shader_parameter("roughness_scale", bm.roughness)
					smat.set_shader_parameter("metallic_scale", bm.metallic)
					if bm.cull_mode == BaseMaterial3D.CULL_DISABLED or "Banner" in mi.name:
						smat.set_shader_parameter("bg_desaturation", 0.25)
						smat.set_shader_parameter("atmospheric_blend", 0.16)
					mi.set_surface_override_material(s, smat)

	for child in root_node.get_children():
		_apply_stage_shader(child)


func _spawn_fighters(p1_id: String, p2_id: String) -> void:
	var need_p1: bool = (_p1_animator == null or not is_instance_valid(_p1_animator) or _p1_animator.fighter_id != p1_id)
	var need_p2: bool = (_p2_animator == null or not is_instance_valid(_p2_animator) or _p2_animator.fighter_id != p2_id)

	if need_p1:
		_p1_shader_mats.clear()
		if _p1_animator != null and is_instance_valid(_p1_animator):
			_clear_shader_overrides_recursive(_p1_animator)
			_fighters_root.remove_child(_p1_animator)
			_p1_animator.queue_free()
			_p1_animator = null
		var p1_res := _create_fighter_animator("P1_Fighter", p1_id)
		_p1_animator = p1_res["animator"] as _FighterAnimator3D
		_p1_shader_mats = p1_res["materials"]

	if need_p2:
		_p2_shader_mats.clear()
		if _p2_animator != null and is_instance_valid(_p2_animator):
			_clear_shader_overrides_recursive(_p2_animator)
			_fighters_root.remove_child(_p2_animator)
			_p2_animator.queue_free()
			_p2_animator = null
		var p2_res := _create_fighter_animator("P2_Fighter", p2_id)
		_p2_animator = p2_res["animator"] as _FighterAnimator3D
		_p2_shader_mats = p2_res["materials"]

	_p1_hit_flash = 0.0
	_p2_hit_flash = 0.0
	_p1_guard_flash = 0.0
	_p2_guard_flash = 0.0
	_p1_trail_active = false
	_p2_trail_active = false
	_trail_pre_samples = [[], []]
	if _vfx_manager != null:
		_vfx_manager.reset_trails()

	if _camera != null:
		_camera.set_fighters(_p1_animator, _p2_animator)
	if _visual_director != null:
		_visual_director.set_fighters(_p1_animator, _p2_animator)


func _clear_shader_overrides_recursive(node: Node) -> void:
	if node is MeshInstance3D:
		var mi := node as MeshInstance3D
		if mi.mesh != null:
			for s in range(mi.mesh.get_surface_count()):
				mi.set_surface_override_material(s, null)
	for child in node.get_children():
		_clear_shader_overrides_recursive(child)


func _create_fighter_animator(node_name: String, fighter_id: String) -> Dictionary:
	var anim_root := _FighterAnimator3D.new()
	anim_root.name = node_name
	anim_root.fighter_id = fighter_id
	_fighters_root.add_child(anim_root)

	var glb_path: String = str(FIGHTER_GLB_PATHS.get(fighter_id, FIGHTER_GLB_PATHS["swordsman_weldyn"]))
	var packed: PackedScene = ResourceLoader.load(glb_path) as PackedScene
	var mats: Array[ShaderMaterial] = []
	if packed != null:
		var model_inst := packed.instantiate() as Node3D
		model_inst.name = "Model"
		anim_root.add_child(model_inst)
		anim_root.bind_rig_from_children(model_inst)
		var rim_col: Color = FIGHTER_RIM_COLORS.get(fighter_id, Color(0.863, 0.933, 1.0, 1.0))
		_apply_fighter_shader_recursive(model_inst, rim_col, mats)
	else:
		push_error("MainArenaController: modele introuvable " + glb_path)

	return {"animator": anim_root, "materials": mats}


func _apply_fighter_shader_recursive(node: Node, rim_color: Color, out_mats: Array[ShaderMaterial]) -> void:
	if node is MeshInstance3D:
		var mi := node as MeshInstance3D
		if mi.mesh != null:
			for s in range(mi.mesh.get_surface_count()):
				var src_mat := mi.get_active_material(s)
				if src_mat is BaseMaterial3D:
					var bm := src_mat as BaseMaterial3D
					var smat := ShaderMaterial.new()
					smat.shader = SHADER_FIGHTER
					if bm.albedo_texture != null:
						smat.set_shader_parameter("albedo_texture", bm.albedo_texture)
					if bm.normal_texture != null:
						smat.set_shader_parameter("normal_texture", bm.normal_texture)
					var orm_tex: Texture2D = bm.roughness_texture if bm.roughness_texture != null else bm.ao_texture
					if orm_tex != null:
						smat.set_shader_parameter("orm_texture", orm_tex)
					smat.set_shader_parameter("albedo_tint", bm.albedo_color)
					smat.set_shader_parameter("roughness_scale", 1.0)
					smat.set_shader_parameter("metallic_scale", 1.0)
					smat.set_shader_parameter("rim_color", rim_color)
					smat.set_shader_parameter("rim_intensity", 0.28)
					smat.set_shader_parameter("rim_power", 3.8)
					mi.set_surface_override_material(s, smat)
					out_mats.append(smat)

	for child in node.get_children():
		_apply_fighter_shader_recursive(child, rim_color, out_mats)


func _connect_ui_signals() -> void:
	if _title_overlay != null:
		_title_overlay.match_start_requested.connect(_on_match_start_requested)
		_title_overlay.quit_requested.connect(_on_quit_requested)

	if _hud != null:
		_hud.rematch_requested.connect(_on_rematch_requested)
		_hud.character_select_requested.connect(_on_character_select_requested)
		_hud.return_to_menu_requested.connect(_return_to_title_menu)

	if _frame_data_overlay != null:
		_frame_data_overlay.hitbox_display_toggled.connect(set_hitboxes_visible)
		_frame_data_overlay.frame_step_requested.connect(_on_frame_step_requested)
		_frame_data_overlay.reset_positions_requested.connect(_on_reset_positions_requested)


# ==============================================================================
# LECTURE INPUTS MANETTE XBOX FIRST & CLAVIER
# ==============================================================================

func _read_player_input_mask(slot: int) -> int:
	var pfx := "p1_" if slot == 0 else "p2_"
	var mask: int = 0
	if InputMap.has_action(pfx + "up") and Input.is_action_pressed(pfx + "up"):
		mask |= _InputRingBuffer.BTN_UP
	if InputMap.has_action(pfx + "down") and Input.is_action_pressed(pfx + "down"):
		mask |= _InputRingBuffer.BTN_DOWN
	if InputMap.has_action(pfx + "left") and Input.is_action_pressed(pfx + "left"):
		mask |= _InputRingBuffer.BTN_LEFT
	if InputMap.has_action(pfx + "right") and Input.is_action_pressed(pfx + "right"):
		mask |= _InputRingBuffer.BTN_RIGHT
	if InputMap.has_action(pfx + "light") and Input.is_action_pressed(pfx + "light"):
		mask |= _InputRingBuffer.BTN_X
	if InputMap.has_action(pfx + "medium") and Input.is_action_pressed(pfx + "medium"):
		mask |= _InputRingBuffer.BTN_Y
	if InputMap.has_action(pfx + "heavy") and Input.is_action_pressed(pfx + "heavy"):
		mask |= _InputRingBuffer.BTN_B
	if InputMap.has_action(pfx + "special") and Input.is_action_pressed(pfx + "special"):
		mask |= _InputRingBuffer.BTN_A
	if InputMap.has_action(pfx + "throw") and Input.is_action_pressed(pfx + "throw"):
		mask |= _InputRingBuffer.BTN_LB
	if InputMap.has_action(pfx + "dash") and Input.is_action_pressed(pfx + "dash"):
		mask |= _InputRingBuffer.BTN_RB
	if InputMap.has_action(pfx + "taunt") and Input.is_action_pressed(pfx + "taunt"):
		mask |= _InputRingBuffer.BTN_LT
	if InputMap.has_action(pfx + "super") and Input.is_action_pressed(pfx + "super"):
		mask |= _InputRingBuffer.BTN_RT
	return mask


# ==============================================================================
# BOUCLE EVENEMENTS COMBAT -> VFX / AUDIO / CAMERA / HUD / SHADERS
# ==============================================================================

func _handle_attack_whoosh_and_trails(slot: int, f: _FighterState, prev_state: int) -> void:
	var anim: _FighterAnimator3D = _p1_animator if slot == 0 else _p2_animator
	var trail_key: String = "p%d_%s" % [slot + 1, f.fighter_id]

	if f.state == _FighterState.State.ATTACK_STARTUP and prev_state != _FighterState.State.ATTACK_STARTUP:
		if _audio_manager != null and f.current_move_id != "5L" and f.current_move_id != "2L":
			_audio_manager.play_swing()

	var is_active: bool = (f.state == _FighterState.State.ATTACK_ACTIVE)
	var was_active: bool = (_p1_trail_active if slot == 0 else _p2_trail_active)

	# Memorise les dernieres poses d'arme de STARTUP : amorce le ruban pour qu'il soit lisible des la 1re
	# frame ACTIVE (frame d'impact incluse). Sans cela le ruban n'a qu'un echantillon a cet instant.
	if f.state == _FighterState.State.ATTACK_STARTUP and anim != null:
		var pre_list: Array = _trail_pre_samples[slot]
		pre_list.append(anim.get_weapon_grip_and_tip_world())
		if pre_list.size() > TRAIL_PRESEED_SAMPLES:
			pre_list.remove_at(0)

	if is_active and not was_active:
		if _vfx_manager != null:
			var tcol: Color = FIGHTER_TRAIL_COLORS.get(f.fighter_id, _CombatVFXManager.DEFAULT_KONRADIN_TRAIL)
			_vfx_manager.begin_weapon_trail(trail_key, tcol)
			for pre_v in (_trail_pre_samples[slot] as Array):
				var pre: Dictionary = pre_v as Dictionary
				_vfx_manager.update_weapon_trail(trail_key, pre["base"], pre["tip"])
			_trail_pre_samples[slot] = []
			if anim != null:
				var first_sample: Dictionary = anim.get_weapon_grip_and_tip_world()
				_vfx_manager.update_weapon_trail(trail_key, first_sample["base"], first_sample["tip"])
		if slot == 0:
			_p1_trail_active = true
		else:
			_p2_trail_active = true
	elif is_active and was_active:
		if _vfx_manager != null and anim != null:
			var grip_tip: Dictionary = anim.get_weapon_grip_and_tip_world()
			_vfx_manager.update_weapon_trail(trail_key, grip_tip["base"], grip_tip["tip"])
	elif not is_active and was_active:
		if _vfx_manager != null:
			_vfx_manager.end_weapon_trail(trail_key)
		if slot == 0:
			_p1_trail_active = false
		else:
			_p2_trail_active = false


func _process_sim_events() -> void:
	for ev_v in sim.last_frame_events:
		var ev: Dictionary = ev_v as Dictionary
		var ev_type: String = str(ev.get("type", ""))
		match ev_type:
			"HIT", "COUNTER_HIT":
				var is_counter: bool = (ev_type == "COUNTER_HIT")
				var atk_slot: int = int(ev.get("attacker", 0))
				var def_slot: int = int(ev.get("defender", 1))
				var atk: _FighterState = sim.get_fighter(atk_slot)
				var def: _FighterState = sim.get_fighter(def_slot)
				var move_id: String = str(ev.get("move_id", ""))
				var move_dict: Dictionary = atk.get_move(move_id)
				var weight := _classify_hit_weight(move_id, move_dict)
				var impact_pos := Vector3(
					(float(atk.pos_x) * 0.25 + float(def.pos_x) * 0.75) * FIXED_TO_METERS,
					float(def.pos_y) * FIXED_TO_METERS + 1.15,
					0.0
				)
				var dir_2d := Vector2(float(atk.facing), 0.18)

				if _vfx_manager != null:
					if is_counter:
						_vfx_manager.spawn_counter_spark(impact_pos, dir_2d)
					else:
						_vfx_manager.spawn_hit_spark(impact_pos, dir_2d, weight >= _FightingCamera25D.HitImpactWeight.HEAVY)

				if _audio_manager != null:
					if is_counter:
						_audio_manager.play_counter_parry()
					else:
						_audio_manager.play_hit(_weight_to_str(weight))

				if _camera != null:
					_camera.trigger_hit_shake(weight, dir_2d, atk.hitstop_frames)

				if def_slot == 0:
					_p1_hit_flash = 1.0
				else:
					_p2_hit_flash = 1.0

				if _hud != null:
					if is_counter:
						_hud.trigger_callout(atk_slot, "COUNTER HIT!")
					var combo_cnt: int = int(ev.get("combo_count", 1))
					if combo_cnt >= 2:
						_hud.update_combo(atk_slot, combo_cnt, def.combo_damage_accum)
					else:
						_hud.clear_combo(atk_slot)

				_record_frame_data_snapshot(atk, move_id, move_dict, true, is_counter, int(ev.get("scale_pct", 100)))

			"BLOCK":
				var atk_slot: int = int(ev.get("attacker", 0))
				var def_slot: int = int(ev.get("defender", 1))
				var atk: _FighterState = sim.get_fighter(atk_slot)
				var def: _FighterState = sim.get_fighter(def_slot)
				var move_id: String = str(ev.get("move_id", ""))
				var move_dict: Dictionary = atk.get_move(move_id)
				var weight := _classify_hit_weight(move_id, move_dict)
				var block_pos := Vector3(
					(float(atk.pos_x) * 0.30 + float(def.pos_x) * 0.70) * FIXED_TO_METERS,
					float(def.pos_y) * FIXED_TO_METERS + (0.75 if def.is_crouching() else 1.15),
					0.0
				)
				if _vfx_manager != null:
					_vfx_manager.spawn_block_spark(block_pos, float(def.facing), weight >= _FightingCamera25D.HitImpactWeight.HEAVY)
				if _audio_manager != null:
					_audio_manager.play_block()
				if _camera != null:
					_camera.trigger_hit_shake(_FightingCamera25D.HitImpactWeight.LIGHT, Vector2(float(atk.facing), 0.0), 6)
				if def_slot == 0:
					_p1_guard_flash = 1.0
				else:
					_p2_guard_flash = 1.0
				if _hud != null:
					_hud.trigger_callout(def_slot, "GUARD")
				_record_frame_data_snapshot(atk, move_id, move_dict, false, false, 100)

			"ARMOR_ABSORB":
				var def_slot: int = int(ev.get("defender", 1))
				var def: _FighterState = sim.get_fighter(def_slot)
				var pos := Vector3(float(def.pos_x) * FIXED_TO_METERS, 1.18, 0.0)
				if _vfx_manager != null:
					_vfx_manager.spawn_block_spark(pos, float(def.facing), true)
				if _audio_manager != null:
					_audio_manager.play_block()
				if _hud != null:
					_hud.trigger_callout(def_slot, "GUARD")

			"SUPER_FREEZE":
				var slot: int = int(ev.get("fighter", 0))
				var f: _FighterState = sim.get_fighter(slot)
				var focus := Vector3(float(f.pos_x) * FIXED_TO_METERS, float(f.pos_y) * FIXED_TO_METERS + 1.25, 0.0)
				if _vfx_manager != null:
					_vfx_manager.spawn_super_flash(focus)
				if _audio_manager != null:
					_audio_manager.play_super_flash()
				if _camera != null:
					_camera.trigger_super_zoom(focus, 0.48, 6.4)
				if _visual_director != null:
					_visual_director.set_super_dim(true, 0.35)
					_super_dim_timer = 0.52
				if _hud != null:
					_hud.trigger_callout(slot, "REVERSAL!")

			"THROW_TECH":
				var f1: _FighterState = sim.get_fighter(0)
				var f2: _FighterState = sim.get_fighter(1)
				var mid := Vector3(float(f1.pos_x + f2.pos_x) * 0.5 * FIXED_TO_METERS, 1.15, 0.0)
				if _vfx_manager != null:
					_vfx_manager.spawn_block_spark(mid, 1.0, true)
				if _audio_manager != null:
					_audio_manager.play_throw_tech()
				if _hud != null:
					_hud.trigger_callout(0, "THROW TECH!")
					_hud.trigger_callout(1, "THROW TECH!")

			"THROW_SLAM":
				var atk_slot: int = int(ev.get("attacker", 0))
				var def_slot: int = int(ev.get("defender", 1))
				var atk: _FighterState = sim.get_fighter(atk_slot)
				var def: _FighterState = sim.get_fighter(def_slot)
				var slam_pos := Vector3(float(def.pos_x) * FIXED_TO_METERS, 0.35, 0.0)
				if _vfx_manager != null:
					_vfx_manager.spawn_hit_spark(slam_pos, Vector2(float(atk.facing), -0.4), true)
				if _audio_manager != null:
					_audio_manager.play_hit("heavy")
				if _camera != null:
					_camera.trigger_hit_shake(_FightingCamera25D.HitImpactWeight.HEAVY, Vector2(0.0, -1.0), 14)

			"TAUNT":
				if _audio_manager != null:
					_audio_manager.play_ui_confirm()

			"KO", "TIME_OVER":
				if not _training_mode:
					_handle_round_ended(ev_type, int(ev.get("winner", -1)))


func _record_frame_data_snapshot(atk: _FighterState, move_id: String, move_dict: Dictionary, is_hit: bool, is_counter: bool, scale_pct: int) -> void:
	var startup: int = int(move_dict.get("startup", 0))
	var active: int = int(move_dict.get("active", 0))
	var recovery: int = int(move_dict.get("recovery", 0))
	var stun: int = int(move_dict.get("hitstun", 14)) + (3 if is_counter else 0) if is_hit else int(move_dict.get("blockstun", 12))
	var active_rem: int = maxi(0, active - atk.state_frame)
	_last_advantage = stun - (active_rem + recovery)
	_last_move_name = "%s (%s)" % [str(move_dict.get("name", move_id)), sim.get_move_xbox_notation(atk.slot_index, move_id)]
	_last_startup = startup
	_last_active = active
	_last_recovery = recovery
	_last_scaling_pct = scale_pct


func _handle_round_ended(ev_type: String, winner: int) -> void:
	if _audio_manager != null:
		_audio_manager.play_ko()

	if winner == 0:
		_p1_rounds_won += 1
	elif winner == 1:
		_p2_rounds_won += 1

	var f1: _FighterState = sim.get_fighter(0)
	var f2: _FighterState = sim.get_fighter(1)
	var winner_name: String = "ÉGALITÉ"
	var is_perfect: bool = false
	if winner == 0:
		winner_name = str(f1.data.get("display_name", "SIR KONRADIN"))
		is_perfect = (f1.hp >= f1.max_hp)
	elif winner == 1:
		winner_name = str(f2.data.get("display_name", "GRASHNAK"))
		is_perfect = (f2.hp >= f2.max_hp)

	if _hud != null:
		_hud.set_rounds_won(_p1_rounds_won, _p2_rounds_won, _rounds_to_win)
		_hud.announce_ko(winner, winner_name, winner < 0, ev_type == "TIME_OVER", is_perfect)

	if _p1_rounds_won >= _rounds_to_win or _p2_rounds_won >= _rounds_to_win:
		_match_over = true
		if _demo_mode:
			_demo_rematch_timer = 3.0
		elif _hud != null:
			_hud.set_post_match_menu_visible(true)
	else:
		_waiting_next_round = true
		_round_transition_timer = 2.2


func _start_next_round() -> void:
	_waiting_next_round = false
	_round_number += 1
	sim.reset_round()
	_sync_visuals_from_sim()
	_sync_hud_from_sim()
	if _hud != null:
		var is_final: bool = (_p1_rounds_won == _rounds_to_win - 1 and _p2_rounds_won == _rounds_to_win - 1)
		_hud.announce_round_start(_round_number, is_final)


# ==============================================================================
# SYNCHRONISATION VISUELLE, SHADER FLASHES, HUD & HITBOXES 3D
# ==============================================================================

func _sync_visuals_from_sim() -> void:
	if sim == null:
		return
	var f1: _FighterState = sim.get_fighter(0)
	var f2: _FighterState = sim.get_fighter(1)
	if _p1_animator != null:
		_p1_animator.apply_fighter_state(f1, _match_over and sim.winner_slot == 0)
	if _p2_animator != null:
		_p2_animator.apply_fighter_state(f2, _match_over and sim.winner_slot == 1)


func _sync_hud_from_sim() -> void:
	if _hud == null or sim == null:
		return
	var f1: _FighterState = sim.get_fighter(0)
	var f2: _FighterState = sim.get_fighter(1)
	var sec_left: int = int(ceil(float(sim.round_timer_frames) / 60.0))
	_hud.sync_from_combat_state({
		"timer": sec_left,
		"timer_infinite": _training_mode,
		"p1": {
			"hp": f1.hp,
			"max_hp": f1.max_hp,
			"super_meter": f1.meter,
			"max_super": f1.max_meter,
			"in_hitstun": f1.is_stunned(),
		},
		"p2": {
			"hp": f2.hp,
			"max_hp": f2.max_hp,
			"super_meter": f2.meter,
			"max_super": f2.max_meter,
			"in_hitstun": f2.is_stunned(),
		},
		"p1_rounds": _p1_rounds_won,
		"p2_rounds": _p2_rounds_won,
	})


func _sync_frame_data_from_sim(p1_input: int) -> void:
	if _frame_data_overlay == null or sim == null:
		return
	var f1: _FighterState = sim.get_fighter(0)
	var f2: _FighterState = sim.get_fighter(1)

	_frame_data_overlay.push_telemetry({
		"frame": sim.frame_count,
		"hitstop": maxi(f1.hitstop_frames, f2.hitstop_frames),
		"p1_state": _FighterState.state_name(f1.state),
		"p2_state": _FighterState.state_name(f2.state),
		"move_name": _last_move_name,
		"startup": _last_startup,
		"active": _last_active,
		"recovery": _last_recovery,
		"advantage": _last_advantage,
		"scaling_pct": _last_scaling_pct,
	})

	if _frame_data_overlay.is_overlay_visible():
		var dir_num: int = _InputRingBuffer.mask_to_numpad(p1_input, f1.facing)
		var btns: Array[String] = _mask_to_xbox_button_list(p1_input)
		var just_attacked := (p1_input & (_InputRingBuffer.MASK_ATTACK | _InputRingBuffer.BTN_A | _InputRingBuffer.BTN_LB | _InputRingBuffer.BTN_RB | _InputRingBuffer.BTN_LT | _InputRingBuffer.BTN_RT)) != 0
		if p1_input != _prev_p1_input_mask or not btns.is_empty():
			var motion_str: String = f1.current_move_id if (f1.state == _FighterState.State.ATTACK_STARTUP and f1.state_frame == 1 and just_attacked) else ""
			_frame_data_overlay.push_input_entry(0, dir_num, btns, motion_str, 1)
		_prev_p1_input_mask = p1_input


func _update_shader_feedback(delta: float) -> void:
	_p1_hit_flash = clampf(_p1_hit_flash - delta * 10.0, 0.0, 1.0)
	_p2_hit_flash = clampf(_p2_hit_flash - delta * 10.0, 0.0, 1.0)
	_p1_guard_flash = maxf(0.0, _p1_guard_flash - delta * 6.0)
	_p2_guard_flash = maxf(0.0, _p2_guard_flash - delta * 6.0)

	if sim == null:
		return
	var f1: _FighterState = sim.get_fighter(0)
	var f2: _FighterState = sim.get_fighter(1)

	_apply_fighter_mat_feedback(_p1_shader_mats, f1, _p1_hit_flash, _p1_guard_flash)
	_apply_fighter_mat_feedback(_p2_shader_mats, f2, _p2_hit_flash, _p2_guard_flash)


func _apply_fighter_mat_feedback(mats: Array[ShaderMaterial], f: _FighterState, hit_flash: float, guard_flash: float) -> void:
	var is_guarding: bool = (f.state == _FighterState.State.BLOCKSTUN_STAND or f.state == _FighterState.State.BLOCKSTUN_CROUCH)
	var guard_alpha: float = 0.16 if is_guarding else 0.0
	var armor_pulse: float = 1.0 if (f.has_active_armor() or (f.is_attacking() and f.current_move_id == "236236H")) else 0.0

	for smat in mats:
		smat.set_shader_parameter("hit_flash_intensity", hit_flash)
		smat.set_shader_parameter("guard_flash_intensity", guard_flash)
		smat.set_shader_parameter("guard_tint", Color(0.357, 0.643, 1.0, guard_alpha))
		smat.set_shader_parameter("armor_gold_pulse", armor_pulse)


func _setup_debug_boxes_renderer() -> void:
	_debug_boxes_fill_mesh = ImmediateMesh.new()
	_debug_boxes_fill_inst = MeshInstance3D.new()
	_debug_boxes_fill_inst.name = "DebugBoxesFill"
	_debug_boxes_fill_inst.mesh = _debug_boxes_fill_mesh
	var fill_mat := StandardMaterial3D.new()
	fill_mat.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	fill_mat.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
	fill_mat.cull_mode = BaseMaterial3D.CULL_DISABLED
	fill_mat.vertex_color_use_as_albedo = true
	fill_mat.no_depth_test = true
	_debug_boxes_fill_inst.material_override = fill_mat
	add_child(_debug_boxes_fill_inst)

	_debug_boxes_wire_mesh = ImmediateMesh.new()
	_debug_boxes_wire_inst = MeshInstance3D.new()
	_debug_boxes_wire_inst.name = "DebugBoxesWire"
	_debug_boxes_wire_inst.mesh = _debug_boxes_wire_mesh
	var wire_mat := StandardMaterial3D.new()
	wire_mat.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	wire_mat.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
	wire_mat.vertex_color_use_as_albedo = true
	wire_mat.no_depth_test = true
	_debug_boxes_wire_inst.material_override = wire_mat
	add_child(_debug_boxes_wire_inst)


func _redraw_debug_boxes() -> void:
	if _debug_boxes_fill_mesh == null or _debug_boxes_wire_mesh == null:
		return
	_debug_boxes_fill_mesh.clear_surfaces()
	_debug_boxes_wire_mesh.clear_surfaces()

	var show: bool = _hitboxes_visible and (_frame_data_overlay == null or _frame_data_overlay.is_overlay_visible())
	_debug_boxes_fill_inst.visible = show
	_debug_boxes_wire_inst.visible = show
	if not show or sim == null:
		return

	var fill_rects: Array[Dictionary] = []
	var wire_rects: Array[Dictionary] = []

	for slot in [0, 1]:
		var f: _FighterState = sim.get_fighter(slot)
		var pb: _FixedAABB2D = f.get_pushbox()
		fill_rects.append({"box": pb, "color": Color(1.0, 0.85, 0.10, 0.16), "z": 0.03})
		wire_rects.append({"box": pb, "color": Color(1.0, 0.90, 0.20, 0.95), "z": 0.04})

		for hb in f.get_hurtboxes():
			var hbox := hb as _FixedAABB2D
			fill_rects.append({"box": hbox, "color": Color(0.15, 0.92, 0.38, 0.22), "z": 0.05})
			wire_rects.append({"box": hbox, "color": Color(0.22, 1.0, 0.45, 0.98), "z": 0.06})

		for ab in f.get_active_hitboxes():
			var abox := ab as _FixedAABB2D
			fill_rects.append({"box": abox, "color": Color(1.0, 0.15, 0.15, 0.36), "z": 0.07})
			wire_rects.append({"box": abox, "color": Color(1.0, 0.25, 0.25, 1.0), "z": 0.08})

	if not fill_rects.is_empty():
		_debug_boxes_fill_mesh.surface_begin(Mesh.PRIMITIVE_TRIANGLES)
		for item in fill_rects:
			var b: _FixedAABB2D = item["box"]
			var col: Color = item["color"]
			var z: float = float(item["z"])
			var x0 := float(b.min_x) * FIXED_TO_METERS
			var x1 := float(b.max_x) * FIXED_TO_METERS
			var y0 := float(b.min_y) * FIXED_TO_METERS
			var y1 := float(b.max_y) * FIXED_TO_METERS
			_debug_boxes_fill_mesh.surface_set_color(col)
			_debug_boxes_fill_mesh.surface_add_vertex(Vector3(x0, y0, z))
			_debug_boxes_fill_mesh.surface_add_vertex(Vector3(x1, y0, z))
			_debug_boxes_fill_mesh.surface_add_vertex(Vector3(x1, y1, z))
			_debug_boxes_fill_mesh.surface_add_vertex(Vector3(x0, y0, z))
			_debug_boxes_fill_mesh.surface_add_vertex(Vector3(x1, y1, z))
			_debug_boxes_fill_mesh.surface_add_vertex(Vector3(x0, y1, z))
		_debug_boxes_fill_mesh.surface_end()

	if not wire_rects.is_empty():
		_debug_boxes_wire_mesh.surface_begin(Mesh.PRIMITIVE_LINES)
		for item in wire_rects:
			var b: _FixedAABB2D = item["box"]
			var col: Color = item["color"]
			var z: float = float(item["z"])
			var x0 := float(b.min_x) * FIXED_TO_METERS
			var x1 := float(b.max_x) * FIXED_TO_METERS
			var y0 := float(b.min_y) * FIXED_TO_METERS
			var y1 := float(b.max_y) * FIXED_TO_METERS
			_debug_boxes_wire_mesh.surface_set_color(col)
			_debug_boxes_wire_mesh.surface_add_vertex(Vector3(x0, y0, z))
			_debug_boxes_wire_mesh.surface_add_vertex(Vector3(x1, y0, z))
			_debug_boxes_wire_mesh.surface_add_vertex(Vector3(x1, y0, z))
			_debug_boxes_wire_mesh.surface_add_vertex(Vector3(x1, y1, z))
			_debug_boxes_wire_mesh.surface_add_vertex(Vector3(x1, y1, z))
			_debug_boxes_wire_mesh.surface_add_vertex(Vector3(x0, y1, z))
			_debug_boxes_wire_mesh.surface_add_vertex(Vector3(x0, y1, z))
			_debug_boxes_wire_mesh.surface_add_vertex(Vector3(x0, y0, z))
		_debug_boxes_wire_mesh.surface_end()


# ==============================================================================
# CALLBACKS UI & HELPERS
# ==============================================================================

func _on_match_start_requested(config: Dictionary) -> void:
	if _audio_manager != null:
		_audio_manager.play_ui_confirm()
	start_match(config)


func _on_rematch_requested() -> void:
	if _audio_manager != null:
		_audio_manager.play_ui_confirm()
	if not _current_config.is_empty():
		start_match(_current_config)


func _on_character_select_requested() -> void:
	_match_active = false
	_demo_mode = false
	_set_demo_banner_visible(false)
	if _hud != null:
		_hud.visible = false
	if _frame_data_overlay != null:
		_frame_data_overlay.set_overlay_visible(false)
	if _title_overlay != null:
		_title_overlay.show_character_select()


func _return_to_title_menu() -> void:
	_match_active = false
	_demo_mode = false
	_set_demo_banner_visible(false)
	if _hud != null:
		_hud.visible = false
	if _frame_data_overlay != null:
		_frame_data_overlay.set_overlay_visible(false)
	if _title_overlay != null:
		_title_overlay.show_title()


func _on_quit_requested() -> void:
	get_tree().quit()


func _on_frame_step_requested() -> void:
	if not _match_active or sim == null:
		return
	_step_mode_paused = true
	var p1_in: int = -1 if int(sim.ai_levels[0]) > 0 else _read_player_input_mask(0)
	var p2_in: int = -1 if int(sim.ai_levels[1]) > 0 else _read_player_input_mask(1)
	step_simulation_frame(p1_in, p2_in)


func _setup_demo_banner() -> void:
	_demo_banner_layer = CanvasLayer.new()
	_demo_banner_layer.name = "DemoAttractLayer"
	_demo_banner_layer.layer = 15
	_demo_banner_layer.visible = false
	add_child(_demo_banner_layer)

	var root_ctrl := Control.new()
	root_ctrl.set_anchors_preset(Control.PRESET_FULL_RECT)
	root_ctrl.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_demo_banner_layer.add_child(root_ctrl)

	_demo_banner_panel = PanelContainer.new()
	_demo_banner_panel.anchor_left = 0.16
	_demo_banner_panel.anchor_right = 0.84
	_demo_banner_panel.anchor_top = 0.830
	_demo_banner_panel.anchor_bottom = 0.895
	_demo_banner_panel.mouse_filter = Control.MOUSE_FILTER_IGNORE

	var style := StyleBoxFlat.new()
	style.bg_color = Color(0.05, 0.07, 0.12, 0.88)
	style.border_color = Color("#D4AF37")
	style.set_border_width_all(2)
	style.set_corner_radius_all(6)
	style.content_margin_left = 18
	style.content_margin_right = 18
	style.content_margin_top = 6
	style.content_margin_bottom = 6
	_demo_banner_panel.add_theme_stylebox_override("panel", style)
	root_ctrl.add_child(_demo_banner_panel)

	_demo_banner_label = Label.new()
	_demo_banner_label.text = "MODE DÉMO (IA vs IA)  •  APPUYEZ SUR [START] (MANETTE XBOX) OU [ENTRÉE] POUR OUVRIR LE MENU"
	_demo_banner_label.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	_demo_banner_label.vertical_alignment = VERTICAL_ALIGNMENT_CENTER
	_demo_banner_label.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_demo_banner_label.add_theme_font_size_override("font_size", 18)
	_demo_banner_label.add_theme_color_override("font_color", Color("#FFE082"))
	_demo_banner_label.add_theme_color_override("font_shadow_color", Color(0.0, 0.0, 0.0, 0.95))
	_demo_banner_label.add_theme_constant_override("shadow_offset_x", 2)
	_demo_banner_label.add_theme_constant_override("shadow_offset_y", 2)
	_demo_banner_panel.add_child(_demo_banner_label)


func _set_demo_banner_visible(should_show: bool) -> void:
	if _demo_banner_layer != null:
		_demo_banner_layer.visible = should_show


func _on_reset_positions_requested() -> void:
	if not _match_active or sim == null:
		return
	_step_mode_paused = false
	sim.reset_round()
	if _training_mode:
		sim.get_fighter(0).meter = sim.get_fighter(0).max_meter
		sim.get_fighter(1).meter = sim.get_fighter(1).max_meter
	_sync_visuals_from_sim()
	_sync_hud_from_sim()
	_redraw_debug_boxes()


func _classify_hit_weight(move_id: String, move_dict: Dictionary) -> int:
	if move_id == "236236H" or str(move_dict.get("move_type", "")) == "super":
		return _FightingCamera25D.HitImpactWeight.SUPER
	var hs: int = int(move_dict.get("hitstop", 8))
	if hs >= 13 or move_id.ends_with("H"):
		return _FightingCamera25D.HitImpactWeight.HEAVY
	if hs >= 9 or move_id.ends_with("M"):
		return _FightingCamera25D.HitImpactWeight.MEDIUM
	return _FightingCamera25D.HitImpactWeight.LIGHT


func _weight_to_str(weight: int) -> String:
	match weight:
		_FightingCamera25D.HitImpactWeight.LIGHT:
			return "light"
		_FightingCamera25D.HitImpactWeight.MEDIUM:
			return "medium"
		_:
			return "heavy"


func _mask_to_xbox_button_list(mask: int) -> Array[String]:
	var out: Array[String] = []
	if (mask & _InputRingBuffer.BTN_X) != 0:
		out.append("X")
	if (mask & _InputRingBuffer.BTN_Y) != 0:
		out.append("Y")
	if (mask & _InputRingBuffer.BTN_B) != 0:
		out.append("B")
	if (mask & _InputRingBuffer.BTN_A) != 0:
		out.append("A")
	if (mask & _InputRingBuffer.BTN_LB) != 0:
		out.append("LB")
	if (mask & _InputRingBuffer.BTN_RB) != 0:
		out.append("RB")
	if (mask & _InputRingBuffer.BTN_LT) != 0:
		out.append("LT")
	if (mask & _InputRingBuffer.BTN_RT) != 0:
		out.append("RT")
	return out
