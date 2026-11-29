class_name TitleAndSelectOverlay
extends CanvasLayer
## Menu Principal, Selection Rapide Combattants/Arene et Configuration Manette Xbox First + Clavier.
## - Standardisation 100 % Manette Xbox : X (Bleu/Rapide), Y (Jaune/Median), B (Rouge/Lourd), A (Vert/Special),
##   LB (Choppe), RB (Dash/Garde), LT (Provocation), RT (Super Art), D-Pad/Stick Gauche, Menu/View.
## - Navigation 100 % Manette Xbox & Clavier avec focus visuel net.
## - Persistance P1 & P2 dans user://user_controls.json + InputMap Godot (deadzone 0.25).

signal match_start_requested(config: Dictionary)
signal controls_updated(bindings: Dictionary)
signal quit_requested

enum ScreenState { TITLE, SELECT, CONTROLS, HIDDEN }

const CONTROLS_SAVE_PATH := "user://user_controls.json"
const CONTROLS_SCHEMA_VERSION := 2
const JOY_DEADZONE := 0.25

const COLOR_BG := Color("#0B0F17")
const COLOR_PANEL := Color(0.08, 0.10, 0.16, 0.94)
const COLOR_GOLD := Color("#D4AF37")
const COLOR_GOLD_BRIGHT := Color("#FFE082")
const COLOR_P1_BLUE := Color("#1E3F7A")
const COLOR_P2_RED := Color("#8C2318")
const COLOR_TEXT := Color("#F4EBD0")
const COLOR_MUTED := Color("#94A3B8")

# Couleurs officielles des boutons Manette Xbox
const XBOX_COLOR_X := Color("#0078D4") # Bleu Xbox — Rapide (Light)
const XBOX_COLOR_Y := Color("#F59E0B") # Jaune/Ambre — Median (Medium)
const XBOX_COLOR_B := Color("#E11D48") # Rouge — Lourd (Heavy)
const XBOX_COLOR_A := Color("#22C55E") # Vert Xbox — Special
const XBOX_COLOR_BUMPER := Color("#334155")
const XBOX_COLOR_TRIGGER := Color("#475569")

const ACTION_DEFS: Array[Dictionary] = [
	{"key": "up", "label": "Haut / Saut (↑)", "xbox_badge": "D-Pad ↑ / Stick", "xbox_col": Color("#475569")},
	{"key": "down", "label": "Bas / Garde Basse (↓)", "xbox_badge": "D-Pad ↓ / Stick", "xbox_col": Color("#475569")},
	{"key": "left", "label": "Gauche (←)", "xbox_badge": "D-Pad ← / Stick", "xbox_col": Color("#475569")},
	{"key": "right", "label": "Droite (→)", "xbox_badge": "D-Pad → / Stick", "xbox_col": Color("#475569")},
	{"key": "light", "label": "Coup Rapide (Light)", "xbox_badge": "X", "xbox_col": XBOX_COLOR_X},
	{"key": "medium", "label": "Coup Médian (Medium)", "xbox_badge": "Y", "xbox_col": XBOX_COLOR_Y},
	{"key": "heavy", "label": "Coup Lourd (Heavy)", "xbox_badge": "B", "xbox_col": XBOX_COLOR_B},
	{"key": "special", "label": "Coup Spécial (Special)", "xbox_badge": "A", "xbox_col": XBOX_COLOR_A},
	{"key": "throw", "label": "Choppe / Déchoppe (Throw)", "xbox_badge": "LB", "xbox_col": Color("#0EA5E9")},
	{"key": "dash", "label": "Macro Dash / Garde", "xbox_badge": "RB", "xbox_col": Color("#64748B")},
	{"key": "taunt", "label": "Provocation (Taunt)", "xbox_badge": "LT", "xbox_col": Color("#9333EA")},
	{"key": "super", "label": "Super Art (Jauge Max)", "xbox_badge": "RT", "xbox_col": Color("#CA8A04")},
	{"key": "pause", "label": "Pause", "xbox_badge": "Menu (Start)", "xbox_col": Color("#334155")},
	{"key": "reset", "label": "Reset Training", "xbox_badge": "View (Select)", "xbox_col": Color("#334155")}
]

var _state: ScreenState = ScreenState.TITLE
var _selected_mode: String = "VS_AI"
var _p1_fighter_idx: int = 0
var _p2_fighter_idx: int = 1
var _stage_idx: int = 0
var _ai_difficulty: int = 5
var _training_hud_enabled: bool = false

var _fighters: Array[Dictionary] = []
var _stages: Array[Dictionary] = []

var _bindings: Dictionary = {}
var _remap_player_tab: int = 0
var _listening_action: String = ""
var _listening_target: String = "" # "xbox" ou "keyboard"

# --- Nœuds UI ---
var _root: Control
var _title_view: Control
var _select_view: Control
var _controls_view: Control

var _title_first_btn: Button
var _select_launch_btn: Button
var _controls_back_btn: Button

var _lbl_mode_badge: Label
var _lbl_p1_card: RichTextLabel
var _lbl_p2_card: RichTextLabel
var _lbl_stage_info: Label
var _lbl_diff_val: Label
var _btn_training_toggle: Button

var _remap_list_vbox: VBoxContainer
var _lbl_remap_status: Label
var _btn_tab_p1: Button
var _btn_tab_p2: Button
var _btn_pad_device: Button
var _xbox_remap_buttons: Dictionary = {}
var _kb_remap_buttons: Dictionary = {}


func _ready() -> void:
	layer = 30
	_load_lore_catalogs()
	_init_default_bindings()
	_load_saved_controls()
	_apply_bindings_to_input_map()
	_ensure_ui_navigation_bindings()
	_build_ui()
	set_screen(ScreenState.TITLE)


func _input(event: InputEvent) -> void:
	if _state == ScreenState.HIDDEN:
		return

	# Capture interactive d'une touche clavier ou d'un bouton/axe Manette Xbox
	if _state == ScreenState.CONTROLS and not _listening_action.is_empty():
		if event is InputEventKey and event.pressed and not event.echo:
			var kev := event as InputEventKey
			if kev.keycode == KEY_ESCAPE:
				_cancel_listening("Capture annulée.")
			elif _listening_target == "keyboard":
				_assign_key_binding(_listening_action, kev.keycode)
			else:
				_cancel_listening("Cette colonne attend un bouton ou une gâchette Manette Xbox.")
			get_viewport().set_input_as_handled()
			return
		elif event is InputEventJoypadButton and event.pressed:
			var jbev := event as InputEventJoypadButton
			if _listening_target == "xbox":
				_assign_joy_button_binding(_listening_action, jbev.button_index, jbev.device)
			else:
				_cancel_listening("Cette colonne attend une touche Clavier (Échap pour annuler).")
			get_viewport().set_input_as_handled()
			return
		elif event is InputEventJoypadMotion:
			var jmev := event as InputEventJoypadMotion
			if absf(jmev.axis_value) >= 0.65:
				if _listening_target == "xbox":
					_assign_joy_axis_binding(_listening_action, jmev.axis, 1 if jmev.axis_value > 0.0 else -1, jmev.device)
				get_viewport().set_input_as_handled()
				return

	# Raccourcis Manette Xbox dans les menus
	if event is InputEventJoypadButton and event.pressed:
		var jb := event as InputEventJoypadButton
		if jb.button_index == JOY_BUTTON_START and _state == ScreenState.TITLE:
			show_controls_menu()
			get_viewport().set_input_as_handled()
			return
		if jb.button_index == JOY_BUTTON_B and (_state == ScreenState.SELECT or _state == ScreenState.CONTROLS):
			set_screen(ScreenState.TITLE)
			get_viewport().set_input_as_handled()
			return

	# Retour arriere universel (Echap / Manette B via ui_cancel)
	if event.is_action_pressed("ui_cancel"):
		if _state == ScreenState.SELECT or _state == ScreenState.CONTROLS:
			set_screen(ScreenState.TITLE)
			get_viewport().set_input_as_handled()


# ==============================================================================
# API PUBLIQUE
# ==============================================================================

func show_title() -> void:
	set_screen(ScreenState.TITLE)


func show_character_select(mode: String = "") -> void:
	if not mode.is_empty():
		_selected_mode = mode
		_training_hud_enabled = (mode == "TRAINING")
	set_screen(ScreenState.SELECT)


func show_controls_menu() -> void:
	set_screen(ScreenState.CONTROLS)


func hide_overlay() -> void:
	set_screen(ScreenState.HIDDEN)


func set_screen(next_state: ScreenState) -> void:
	_state = next_state
	_listening_action = ""
	_listening_target = ""
	visible = (_state != ScreenState.HIDDEN)
	if not _root:
		return
	_root.visible = visible
	_title_view.visible = (_state == ScreenState.TITLE)
	_select_view.visible = (_state == ScreenState.SELECT)
	_controls_view.visible = (_state == ScreenState.CONTROLS)

	match _state:
		ScreenState.TITLE:
			if _title_first_btn:
				_title_first_btn.grab_focus()
		ScreenState.SELECT:
			_refresh_select_view()
			if _select_launch_btn:
				_select_launch_btn.grab_focus()
		ScreenState.CONTROLS:
			_refresh_remap_rows()
			if _controls_back_btn:
				_controls_back_btn.grab_focus()


func get_current_match_config() -> Dictionary:
	var p1 := _fighters[_p1_fighter_idx]
	var p2 := _fighters[_p2_fighter_idx]
	var stg := _stages[_stage_idx]
	return {
		"mode": _selected_mode,
		"p1_fighter": p1["id"],
		"p2_fighter": p2["id"],
		"p1_data": p1,
		"p2_data": p2,
		"stage": stg["id"],
		"stage_data": stg,
		"ai_difficulty": _ai_difficulty,
		"training_hud": _training_hud_enabled or (_selected_mode == "TRAINING"),
		"rounds_to_win": 2,
		"xbox_controller_first": true
	}


func get_bindings() -> Dictionary:
	return _bindings.duplicate(true)


# ==============================================================================
# CHARGEMENT LORE & PERSISTANCE MANETTE XBOX + CLAVIER
# ==============================================================================

func _load_lore_catalogs() -> void:
	var fallback_p1 := {
		"id": "swordsman_weldyn",
		"display_name": "Sir Konradin d'Elensefar",
		"title": "Épéiste Loyaliste de Weldyn",
		"faction": "Royaume de Wesnoth (Loyalistes)",
		"fgc_archetype": "All-Rounder / Shoto",
		"color": COLOR_P1_BLUE,
		"summary": "Épée longue & discipline royale. ↓↘→ + X/Y/B Fente Solaire, →↓↘ Garde Montante, RT Jugement de la Couronne."
	}
	var fallback_p2 := {
		"id": "grunt_northerner",
		"display_name": "Grashnak Brise-Crâne",
		"title": "Guerrier Orque des Tribus du Nord",
		"faction": "Tribus Orques du Nord",
		"fgc_archetype": "Heavy Brawler / Power",
		"color": COLOR_P2_RED,
		"summary": "Hache-couperet brutale & armure sur B. ↓↘→ Fendoir de Tirigaz, ↓↙← Charge de Loup Noir, RT Fureur de la Horde."
	}

	_fighters = [
		_try_merge_lore_json("res://data/lore/swordsman_weldyn.json", fallback_p1),
		_try_merge_lore_json("res://data/lore/grunt_northerner.json", fallback_p2)
	]

	var fallback_stage := {
		"id": "stage_weldyn_courtyard",
		"display_name": "Cour d'Honneur de Weldyn",
		"subtitle": "Citadelle Royale — Crépuscule sur les Remparts"
	}
	_stages = [
		_try_merge_lore_json("res://data/lore/stage_weldyn_courtyard.json", fallback_stage)
	]


func _try_merge_lore_json(path: String, fallback: Dictionary) -> Dictionary:
	var merged := fallback.duplicate(true)
	if not FileAccess.file_exists(path):
		return merged
	var raw := FileAccess.get_file_as_string(path)
	var parsed: Variant = JSON.parse_string(raw)
	if parsed is Dictionary:
		for k in ["id", "display_name", "title", "faction", "fgc_archetype"]:
			if parsed.has(k):
				merged[k] = parsed[k]
	return merged


func _init_default_bindings() -> void:
	_bindings = {
		# --- JOUEUR 1 : Manette Xbox Pad #0 (Recommande) + Clavier WASD/UIOJKL ---
		"p1_up":      {"key": KEY_W, "joy_btn": JOY_BUTTON_DPAD_UP, "joy_axis": JOY_AXIS_LEFT_Y, "joy_axis_dir": -1, "device": 0},
		"p1_down":    {"key": KEY_S, "joy_btn": JOY_BUTTON_DPAD_DOWN, "joy_axis": JOY_AXIS_LEFT_Y, "joy_axis_dir": 1, "device": 0},
		"p1_left":    {"key": KEY_A, "joy_btn": JOY_BUTTON_DPAD_LEFT, "joy_axis": JOY_AXIS_LEFT_X, "joy_axis_dir": -1, "device": 0},
		"p1_right":   {"key": KEY_D, "joy_btn": JOY_BUTTON_DPAD_RIGHT, "joy_axis": JOY_AXIS_LEFT_X, "joy_axis_dir": 1, "device": 0},
		"p1_light":   {"key": KEY_U, "joy_btn": JOY_BUTTON_X, "joy_axis": -1, "joy_axis_dir": 0, "device": 0},
		"p1_medium":  {"key": KEY_I, "joy_btn": JOY_BUTTON_Y, "joy_axis": -1, "joy_axis_dir": 0, "device": 0},
		"p1_heavy":   {"key": KEY_O, "joy_btn": JOY_BUTTON_B, "joy_axis": -1, "joy_axis_dir": 0, "device": 0},
		"p1_special": {"key": KEY_J, "joy_btn": JOY_BUTTON_A, "joy_axis": -1, "joy_axis_dir": 0, "device": 0},
		"p1_throw":   {"key": KEY_K, "joy_btn": JOY_BUTTON_LEFT_SHOULDER, "joy_axis": -1, "joy_axis_dir": 0, "device": 0},
		"p1_dash":    {"key": KEY_H, "joy_btn": JOY_BUTTON_RIGHT_SHOULDER, "joy_axis": -1, "joy_axis_dir": 0, "device": 0},
		"p1_taunt":   {"key": KEY_T, "joy_btn": -1, "joy_axis": JOY_AXIS_TRIGGER_LEFT, "joy_axis_dir": 1, "device": 0},
		"p1_super":   {"key": KEY_L, "joy_btn": -1, "joy_axis": JOY_AXIS_TRIGGER_RIGHT, "joy_axis_dir": 1, "device": 0},
		"p1_pause":   {"key": KEY_P, "joy_btn": JOY_BUTTON_START, "joy_axis": -1, "joy_axis_dir": 0, "device": 0},
		"p1_reset":   {"key": KEY_BACKSPACE, "joy_btn": JOY_BUTTON_BACK, "joy_axis": -1, "joy_axis_dir": 0, "device": 0},

		# --- JOUEUR 2 : Manette Xbox Pad #1 (Recommande) + Clavier Fleches/Pave Num ---
		"p2_up":      {"key": KEY_UP, "joy_btn": JOY_BUTTON_DPAD_UP, "joy_axis": JOY_AXIS_LEFT_Y, "joy_axis_dir": -1, "device": 1},
		"p2_down":    {"key": KEY_DOWN, "joy_btn": JOY_BUTTON_DPAD_DOWN, "joy_axis": JOY_AXIS_LEFT_Y, "joy_axis_dir": 1, "device": 1},
		"p2_left":    {"key": KEY_LEFT, "joy_btn": JOY_BUTTON_DPAD_LEFT, "joy_axis": JOY_AXIS_LEFT_X, "joy_axis_dir": -1, "device": 1},
		"p2_right":   {"key": KEY_RIGHT, "joy_btn": JOY_BUTTON_DPAD_RIGHT, "joy_axis": JOY_AXIS_LEFT_X, "joy_axis_dir": 1, "device": 1},
		"p2_light":   {"key": KEY_KP_1, "joy_btn": JOY_BUTTON_X, "joy_axis": -1, "joy_axis_dir": 0, "device": 1},
		"p2_medium":  {"key": KEY_KP_2, "joy_btn": JOY_BUTTON_Y, "joy_axis": -1, "joy_axis_dir": 0, "device": 1},
		"p2_heavy":   {"key": KEY_KP_3, "joy_btn": JOY_BUTTON_B, "joy_axis": -1, "joy_axis_dir": 0, "device": 1},
		"p2_special": {"key": KEY_KP_4, "joy_btn": JOY_BUTTON_A, "joy_axis": -1, "joy_axis_dir": 0, "device": 1},
		"p2_throw":   {"key": KEY_KP_5, "joy_btn": JOY_BUTTON_LEFT_SHOULDER, "joy_axis": -1, "joy_axis_dir": 0, "device": 1},
		"p2_dash":    {"key": KEY_KP_0, "joy_btn": JOY_BUTTON_RIGHT_SHOULDER, "joy_axis": -1, "joy_axis_dir": 0, "device": 1},
		"p2_taunt":   {"key": KEY_KP_7, "joy_btn": -1, "joy_axis": JOY_AXIS_TRIGGER_LEFT, "joy_axis_dir": 1, "device": 1},
		"p2_super":   {"key": KEY_KP_6, "joy_btn": -1, "joy_axis": JOY_AXIS_TRIGGER_RIGHT, "joy_axis_dir": 1, "device": 1},
		"p2_pause":   {"key": KEY_F10, "joy_btn": JOY_BUTTON_START, "joy_axis": -1, "joy_axis_dir": 0, "device": 1},
		"p2_reset":   {"key": KEY_F9, "joy_btn": JOY_BUTTON_BACK, "joy_axis": -1, "joy_axis_dir": 0, "device": 1}
	}


func _load_saved_controls() -> void:
	if not FileAccess.file_exists(CONTROLS_SAVE_PATH):
		return
	var raw := FileAccess.get_file_as_string(CONTROLS_SAVE_PATH)
	var parsed: Variant = JSON.parse_string(raw)
	if parsed is Dictionary:
		# Migre automatiquement les anciens profils v1 vers le standard Manette Xbox v2
		if int(parsed.get("_schema_version", 1)) < CONTROLS_SCHEMA_VERSION:
			_save_controls()
			return
		var saved_bindings: Dictionary = parsed.get("bindings", parsed)
		for action_name in saved_bindings.keys():
			if _bindings.has(action_name) and saved_bindings[action_name] is Dictionary:
				var entry: Dictionary = saved_bindings[action_name]
				for field in ["key", "joy_btn", "joy_axis", "joy_axis_dir", "device"]:
					if entry.has(field):
						_bindings[action_name][field] = int(entry[field])


func _save_controls() -> void:
	var payload := {
		"_schema_version": CONTROLS_SCHEMA_VERSION,
		"standard": "xbox_controller_first",
		"bindings": _bindings
	}
	var f := FileAccess.open(CONTROLS_SAVE_PATH, FileAccess.WRITE)
	if f:
		f.store_string(JSON.stringify(payload, "\t"))
		f.close()


func _apply_bindings_to_input_map() -> void:
	for action_name in _bindings.keys():
		if not InputMap.has_action(action_name):
			InputMap.add_action(action_name, JOY_DEADZONE)
		else:
			InputMap.action_set_deadzone(action_name, JOY_DEADZONE)
		InputMap.action_erase_events(action_name)
		var b: Dictionary = _bindings[action_name]
		var dev := int(b.get("device", 0))

		# 1. Manette Xbox — Bouton (D-Pad, X, Y, B, A, LB, RB, Menu, View)
		var joy_btn := int(b.get("joy_btn", -1))
		if joy_btn >= 0:
			var jbev := InputEventJoypadButton.new()
			jbev.button_index = joy_btn as JoyButton
			jbev.device = dev
			InputMap.action_add_event(action_name, jbev)

		# 2. Manette Xbox — Axe analogique (Stick Gauche + Gachettes LT/RT)
		var joy_axis := int(b.get("joy_axis", -1))
		var axis_dir := int(b.get("joy_axis_dir", 0))
		if joy_axis >= 0 and axis_dir != 0:
			var jmev := InputEventJoypadMotion.new()
			jmev.axis = joy_axis as JoyAxis
			jmev.axis_value = float(axis_dir)
			jmev.device = dev
			InputMap.action_add_event(action_name, jmev)

		# 3. Clavier (configurable J1 / J2)
		var key_code := int(b.get("key", KEY_NONE))
		if key_code != KEY_NONE:
			var kev := InputEventKey.new()
			kev.keycode = key_code as Key
			InputMap.action_add_event(action_name, kev)

	controls_updated.emit(get_bindings())


func _ensure_ui_navigation_bindings() -> void:
	# Garantit que D-Pad + Stick Gauche + A/B pilotent nativement les menus Godot
	var nav_map := {
		"ui_up": [{"btn": JOY_BUTTON_DPAD_UP}, {"axis": JOY_AXIS_LEFT_Y, "dir": -1.0}],
		"ui_down": [{"btn": JOY_BUTTON_DPAD_DOWN}, {"axis": JOY_AXIS_LEFT_Y, "dir": 1.0}],
		"ui_left": [{"btn": JOY_BUTTON_DPAD_LEFT}, {"axis": JOY_AXIS_LEFT_X, "dir": -1.0}],
		"ui_right": [{"btn": JOY_BUTTON_DPAD_RIGHT}, {"axis": JOY_AXIS_LEFT_X, "dir": 1.0}],
		"ui_accept": [{"btn": JOY_BUTTON_A}],
		"ui_cancel": [{"btn": JOY_BUTTON_B}]
	}
	for ui_act in nav_map.keys():
		if not InputMap.has_action(ui_act):
			InputMap.add_action(ui_act, JOY_DEADZONE)
		else:
			InputMap.action_set_deadzone(ui_act, JOY_DEADZONE)
		for spec in nav_map[ui_act]:
			if spec.has("btn"):
				var ev := InputEventJoypadButton.new()
				ev.button_index = int(spec["btn"]) as JoyButton
				ev.device = -1 # Tous les pads actifs dans les menus
				if not InputMap.action_has_event(ui_act, ev):
					InputMap.action_add_event(ui_act, ev)
			elif spec.has("axis"):
				var mev := InputEventJoypadMotion.new()
				mev.axis = int(spec["axis"]) as JoyAxis
				mev.axis_value = float(spec["dir"])
				mev.device = -1
				if not InputMap.action_has_event(ui_act, mev):
					InputMap.action_add_event(ui_act, mev)


func _assign_key_binding(action_name: String, key_code: Key) -> void:
	_bindings[action_name]["key"] = int(key_code)
	_listening_action = ""
	_listening_target = ""
	_apply_bindings_to_input_map()
	_save_controls()
	_refresh_remap_rows()
	_lbl_remap_status.text = "Clavier : touche '%s' enregistrée et sauvegardée." % OS.get_keycode_string(key_code)


func _assign_joy_button_binding(action_name: String, btn_idx: JoyButton, device_id: int) -> void:
	_bindings[action_name]["joy_btn"] = int(btn_idx)
	if not action_name.ends_with("_up") and not action_name.ends_with("_down") and not action_name.ends_with("_left") and not action_name.ends_with("_right"):
		_bindings[action_name]["joy_axis"] = -1
		_bindings[action_name]["joy_axis_dir"] = 0
	_bindings[action_name]["device"] = device_id
	_listening_action = ""
	_listening_target = ""
	_apply_bindings_to_input_map()
	_save_controls()
	_refresh_remap_rows()
	_lbl_remap_status.text = "Manette Xbox (Pad #%d) : %s enregistré." % [device_id + 1, _xbox_button_name(int(btn_idx))]


func _assign_joy_axis_binding(action_name: String, axis_idx: JoyAxis, dir_sign: int, device_id: int) -> void:
	if not action_name.ends_with("_up") and not action_name.ends_with("_down") and not action_name.ends_with("_left") and not action_name.ends_with("_right"):
		_bindings[action_name]["joy_btn"] = -1
	_bindings[action_name]["joy_axis"] = int(axis_idx)
	_bindings[action_name]["joy_axis_dir"] = dir_sign
	_bindings[action_name]["device"] = device_id
	_listening_action = ""
	_listening_target = ""
	_apply_bindings_to_input_map()
	_save_controls()
	_refresh_remap_rows()
	_lbl_remap_status.text = "Manette Xbox (Pad #%d) : %s enregistré." % [device_id + 1, _xbox_axis_name(int(axis_idx), dir_sign)]


func _cancel_listening(msg: String) -> void:
	_listening_action = ""
	_listening_target = ""
	_refresh_remap_rows()
	if _lbl_remap_status:
		_lbl_remap_status.text = msg


# ==============================================================================
# CONSTRUCTION DES ECRANS UI (XBOX CONTROLLER FIRST)
# ==============================================================================

func _build_ui() -> void:
	_root = Control.new()
	_root.name = "MenuOverlayRoot"
	_root.set_anchors_preset(Control.PRESET_FULL_RECT)
	add_child(_root)

	var backdrop := ColorRect.new()
	backdrop.set_anchors_preset(Control.PRESET_FULL_RECT)
	backdrop.color = Color(0.04, 0.06, 0.10, 0.90)
	_root.add_child(backdrop)

	_build_title_view()
	_build_select_view()
	_build_controls_view()


func _build_title_view() -> void:
	_title_view = Control.new()
	_title_view.set_anchors_preset(Control.PRESET_FULL_RECT)
	_root.add_child(_title_view)

	var center_panel := _make_framed_panel()
	center_panel.anchor_left = 0.22
	center_panel.anchor_top = 0.08
	center_panel.anchor_right = 0.78
	center_panel.anchor_bottom = 0.92
	_title_view.add_child(center_panel)

	var vbox := VBoxContainer.new()
	vbox.alignment = BoxContainer.ALIGNMENT_CENTER
	vbox.add_theme_constant_override("separation", 12)
	center_panel.add_child(vbox)

	var crest := TitleCrestBanner.new()
	crest.custom_minimum_size = Vector2(0, 68)
	vbox.add_child(crest)

	var lbl_title := _make_label("WESNOTH FIGHTERS", 44, COLOR_GOLD, HORIZONTAL_ALIGNMENT_CENTER)
	var lbl_sub := _make_label("v1.1  •  DUEL D'ACIER EN LA COUR DE WELDYN", 16, COLOR_TEXT, HORIZONTAL_ALIGNMENT_CENTER)
	vbox.add_child(lbl_title)
	vbox.add_child(lbl_sub)

	var xbox_strip := _make_xbox_legend_bar()
	vbox.add_child(xbox_strip)

	var btn_quick := _make_menu_button("[A] DUEL IMMÉDIAT (KONRADIN vs GRASHNAK IA)")
	btn_quick.pressed.connect(func() -> void:
		_selected_mode = "VS_AI"
		_p1_fighter_idx = 0
		_p2_fighter_idx = 1
		_training_hud_enabled = false
		_launch_match()
	)
	_title_first_btn = btn_quick

	var btn_arcade := _make_menu_button("ARCADE / VERSUS IA (CHOIX & DIFFICULTÉ)")
	btn_arcade.pressed.connect(func() -> void: show_character_select("VS_AI"))

	var btn_vs := _make_menu_button("VERSUS LOCAL (2 MANETTES XBOX / CLAVIER)")
	btn_vs.pressed.connect(func() -> void: show_character_select("VS_LOCAL"))

	var btn_train := _make_menu_button("ENTRAÎNEMENT (FRAME-DATA 60 Hz & HITBOXES)")
	btn_train.pressed.connect(func() -> void: show_character_select("TRAINING"))

	var btn_demo := _make_menu_button("DÉMONSTRATION (IA vs IA)")
	btn_demo.pressed.connect(func() -> void:
		_selected_mode = "DEMO_AI"
		_training_hud_enabled = false
		_launch_match()
	)

	var btn_ctrl := _make_menu_button("[Menu] COMMANDES MANETTE XBOX & CLAVIER")
	btn_ctrl.pressed.connect(func() -> void: show_controls_menu())

	var btn_quit := _make_menu_button("QUITTER")
	btn_quit.pressed.connect(func() -> void: quit_requested.emit())

	for b in [btn_quick, btn_arcade, btn_vs, btn_train, btn_demo, btn_ctrl, btn_quit]:
		vbox.add_child(b)

	var hint := _make_label("Manette Xbox : D-Pad / Stick Gauche = Naviguer  •  [A] Valider  •  [B] Retour  •  [Menu] Commandes", 13, COLOR_MUTED, HORIZONTAL_ALIGNMENT_CENTER)
	vbox.add_child(hint)


func _build_select_view() -> void:
	_select_view = Control.new()
	_select_view.set_anchors_preset(Control.PRESET_FULL_RECT)
	_root.add_child(_select_view)

	var outer := _make_framed_panel()
	outer.anchor_left = 0.08
	outer.anchor_top = 0.06
	outer.anchor_right = 0.92
	outer.anchor_bottom = 0.94
	_select_view.add_child(outer)

	var main_vbox := VBoxContainer.new()
	main_vbox.add_theme_constant_override("separation", 12)
	outer.add_child(main_vbox)

	var header := _make_label("SÉLECTION DES COMBATTANTS & ARÈNE", 28, COLOR_GOLD, HORIZONTAL_ALIGNMENT_CENTER)
	_lbl_mode_badge = _make_label("MODE : VERSUS IA", 15, COLOR_GOLD_BRIGHT, HORIZONTAL_ALIGNMENT_CENTER)
	main_vbox.add_child(header)
	main_vbox.add_child(_lbl_mode_badge)

	var cards_hbox := HBoxContainer.new()
	cards_hbox.size_flags_vertical = Control.SIZE_EXPAND_FILL
	cards_hbox.add_theme_constant_override("separation", 24)
	main_vbox.add_child(cards_hbox)

	var p1_box := _make_fighter_column(0)
	_lbl_p1_card = p1_box["desc"]
	cards_hbox.add_child(p1_box["panel"])

	var mid_vbox := VBoxContainer.new()
	mid_vbox.custom_minimum_size = Vector2(260, 0)
	mid_vbox.alignment = BoxContainer.ALIGNMENT_CENTER
	mid_vbox.add_theme_constant_override("separation", 12)
	cards_hbox.add_child(mid_vbox)

	var vs_lbl := _make_label("VS", 42, COLOR_GOLD, HORIZONTAL_ALIGNMENT_CENTER)
	_lbl_stage_info = _make_label("Arène : Cour d'Honneur de Weldyn", 14, COLOR_TEXT, HORIZONTAL_ALIGNMENT_CENTER)
	_lbl_stage_info.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART

	var diff_hbox := HBoxContainer.new()
	diff_hbox.alignment = BoxContainer.ALIGNMENT_CENTER
	var btn_diff_minus := _make_small_btn(" - ")
	btn_diff_minus.pressed.connect(func() -> void:
		_ai_difficulty = maxi(1, _ai_difficulty - 1)
		_refresh_select_view()
	)
	_lbl_diff_val = _make_label("IA Niv. 5", 15, COLOR_GOLD_BRIGHT, HORIZONTAL_ALIGNMENT_CENTER)
	_lbl_diff_val.custom_minimum_size = Vector2(110, 0)
	var btn_diff_plus := _make_small_btn(" + ")
	btn_diff_plus.pressed.connect(func() -> void:
		_ai_difficulty = mini(10, _ai_difficulty + 1)
		_refresh_select_view()
	)
	diff_hbox.add_child(btn_diff_minus)
	diff_hbox.add_child(_lbl_diff_val)
	diff_hbox.add_child(btn_diff_plus)

	_btn_training_toggle = _make_small_btn("Overlay Frame-Data [F3] : OFF")
	_btn_training_toggle.pressed.connect(func() -> void:
		_training_hud_enabled = not _training_hud_enabled
		_refresh_select_view()
	)

	mid_vbox.add_child(vs_lbl)
	mid_vbox.add_child(_lbl_stage_info)
	mid_vbox.add_child(diff_hbox)
	mid_vbox.add_child(_btn_training_toggle)

	var p2_box := _make_fighter_column(1)
	_lbl_p2_card = p2_box["desc"]
	cards_hbox.add_child(p2_box["panel"])

	main_vbox.add_child(_make_xbox_legend_bar())

	var footer := HBoxContainer.new()
	footer.alignment = BoxContainer.ALIGNMENT_CENTER
	footer.add_theme_constant_override("separation", 20)
	main_vbox.add_child(footer)

	var btn_back := _make_menu_button("[B] RETOUR MENU")
	btn_back.custom_minimum_size = Vector2(220, 48)
	btn_back.pressed.connect(func() -> void: set_screen(ScreenState.TITLE))

	_select_launch_btn = _make_menu_button("[A] LANCER LE DUEL !")
	_select_launch_btn.custom_minimum_size = Vector2(320, 48)
	_select_launch_btn.pressed.connect(func() -> void: _launch_match())

	footer.add_child(btn_back)
	footer.add_child(_select_launch_btn)


func _make_fighter_column(player_idx: int) -> Dictionary:
	var panel := _make_framed_panel(COLOR_P1_BLUE if player_idx == 0 else COLOR_P2_RED)
	panel.size_flags_horizontal = Control.SIZE_EXPAND_FILL

	var vbox := VBoxContainer.new()
	vbox.add_theme_constant_override("separation", 10)
	panel.add_child(vbox)

	var tag := "JOUEUR 1 — PAD XBOX #1" if player_idx == 0 else "JOUEUR 2 / IA — PAD XBOX #2"
	var tag_lbl := _make_label(tag, 15, COLOR_GOLD_BRIGHT, HORIZONTAL_ALIGNMENT_CENTER)
	vbox.add_child(tag_lbl)

	var desc := RichTextLabel.new()
	desc.bbcode_enabled = true
	desc.fit_content = false
	desc.size_flags_vertical = Control.SIZE_EXPAND_FILL
	desc.add_theme_color_override("default_color", COLOR_TEXT)
	vbox.add_child(desc)

	var switch_btn := _make_small_btn("CHANGER DE COMBATTANT")
	switch_btn.pressed.connect(func() -> void:
		if player_idx == 0:
			_p1_fighter_idx = (_p1_fighter_idx + 1) % _fighters.size()
		else:
			_p2_fighter_idx = (_p2_fighter_idx + 1) % _fighters.size()
		_refresh_select_view()
	)
	vbox.add_child(switch_btn)

	return {"panel": panel, "desc": desc}


func _build_controls_view() -> void:
	_controls_view = Control.new()
	_controls_view.set_anchors_preset(Control.PRESET_FULL_RECT)
	_root.add_child(_controls_view)

	var outer := _make_framed_panel()
	outer.anchor_left = 0.09
	outer.anchor_top = 0.05
	outer.anchor_right = 0.91
	outer.anchor_bottom = 0.95
	_controls_view.add_child(outer)

	var vbox := VBoxContainer.new()
	vbox.add_theme_constant_override("separation", 8)
	outer.add_child(vbox)

	vbox.add_child(_make_label("COMMANDES — MANETTE XBOX (RECOMMANDÉ) & CLAVIER", 24, COLOR_GOLD, HORIZONTAL_ALIGNMENT_CENTER))

	var tabs := HBoxContainer.new()
	tabs.alignment = BoxContainer.ALIGNMENT_CENTER
	tabs.add_theme_constant_override("separation", 14)
	vbox.add_child(tabs)

	_btn_tab_p1 = _make_small_btn("JOUEUR 1 (PAD #1)")
	_btn_tab_p1.pressed.connect(func() -> void:
		_remap_player_tab = 0
		_listening_action = ""
		_listening_target = ""
		_refresh_remap_rows()
	)
	_btn_tab_p2 = _make_small_btn("JOUEUR 2 (PAD #2)")
	_btn_tab_p2.pressed.connect(func() -> void:
		_remap_player_tab = 1
		_listening_action = ""
		_listening_target = ""
		_refresh_remap_rows()
	)
	_btn_pad_device = _make_small_btn("Manette assignée : Pad #1")
	_btn_pad_device.pressed.connect(func() -> void:
		_toggle_player_pad_device()
	)
	tabs.add_child(_btn_tab_p1)
	tabs.add_child(_btn_tab_p2)
	tabs.add_child(_btn_pad_device)

	_lbl_remap_status = _make_label("Standard Xbox natif actif : X (Rapide) • Y (Médian) • B (Lourd) • A (Spécial) • LB (Choppe) • RB (Dash) • LT (Taunt) • RT (Super).", 13, COLOR_GOLD_BRIGHT, HORIZONTAL_ALIGNMENT_CENTER)
	vbox.add_child(_lbl_remap_status)

	# En-tete 3 colonnes : Action | Manette Xbox (Recommande) | Clavier (Configurable J1 / J2)
	var col_hdr := HBoxContainer.new()
	col_hdr.add_theme_constant_override("separation", 10)
	var h_act := _make_label("ACTION DE COMBAT", 13, COLOR_GOLD, HORIZONTAL_ALIGNMENT_LEFT)
	h_act.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	var h_xbox := _make_label("MANETTE XBOX (RECOMMANDÉ)", 13, Color("#4ADE80"), HORIZONTAL_ALIGNMENT_CENTER)
	h_xbox.custom_minimum_size = Vector2(280, 22)
	var h_kb := _make_label("CLAVIER (CONFIGURABLE J1 / J2)", 13, Color("#93C5FD"), HORIZONTAL_ALIGNMENT_CENTER)
	h_kb.custom_minimum_size = Vector2(250, 22)
	col_hdr.add_child(h_act)
	col_hdr.add_child(h_xbox)
	col_hdr.add_child(h_kb)
	vbox.add_child(col_hdr)

	var scroll := ScrollContainer.new()
	scroll.size_flags_vertical = Control.SIZE_EXPAND_FILL
	vbox.add_child(scroll)

	_remap_list_vbox = VBoxContainer.new()
	_remap_list_vbox.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	_remap_list_vbox.add_theme_constant_override("separation", 5)
	scroll.add_child(_remap_list_vbox)

	for def in ACTION_DEFS:
		var row := HBoxContainer.new()
		row.add_theme_constant_override("separation", 10)
		_remap_list_vbox.add_child(row)

		var lbl := _make_label(def["label"], 14, COLOR_TEXT, HORIZONTAL_ALIGNMENT_LEFT)
		lbl.size_flags_horizontal = Control.SIZE_EXPAND_FILL
		row.add_child(lbl)

		var action_key: String = def["key"]

		# Colonne 1 : Manette Xbox (Recommande)
		var xbox_btn := _make_xbox_badge_btn(def["xbox_badge"], def["xbox_col"])
		xbox_btn.custom_minimum_size = Vector2(280, 34)
		xbox_btn.pressed.connect(func() -> void:
			var prefix := "p1_" if _remap_player_tab == 0 else "p2_"
			_listening_action = prefix + action_key
			_listening_target = "xbox"
			_refresh_remap_rows()
			_lbl_remap_status.text = "Appuyez sur un bouton ou gâchette de la Manette Xbox pour [%s]..." % def["label"]
		)
		row.add_child(xbox_btn)
		_xbox_remap_buttons[action_key] = xbox_btn

		# Colonne 2 : Clavier (Configurable J1 / J2)
		var kb_btn := _make_small_btn("-")
		kb_btn.custom_minimum_size = Vector2(250, 34)
		kb_btn.pressed.connect(func() -> void:
			var prefix := "p1_" if _remap_player_tab == 0 else "p2_"
			_listening_action = prefix + action_key
			_listening_target = "keyboard"
			_refresh_remap_rows()
			_lbl_remap_status.text = "Appuyez sur une touche Clavier pour [%s] (Échap pour annuler)..." % def["label"]
		)
		row.add_child(kb_btn)
		_kb_remap_buttons[action_key] = kb_btn

	var footer := HBoxContainer.new()
	footer.alignment = BoxContainer.ALIGNMENT_CENTER
	footer.add_theme_constant_override("separation", 18)
	vbox.add_child(footer)

	var btn_reset := _make_small_btn("RÉINITIALISER XBOX + CLAVIER")
	btn_reset.pressed.connect(func() -> void:
		_init_default_bindings()
		_apply_bindings_to_input_map()
		_save_controls()
		_refresh_remap_rows()
		_lbl_remap_status.text = "Profil Manette Xbox & Clavier P1/P2 réinitialisés par défaut."
	)

	_controls_back_btn = _make_menu_button("[A / B] VALIDER & RETOUR")
	_controls_back_btn.custom_minimum_size = Vector2(260, 44)
	_controls_back_btn.pressed.connect(func() -> void: set_screen(ScreenState.TITLE))

	footer.add_child(btn_reset)
	footer.add_child(_controls_back_btn)


func _make_xbox_legend_bar() -> HBoxContainer:
	var hbox := HBoxContainer.new()
	hbox.alignment = BoxContainer.ALIGNMENT_CENTER
	hbox.add_theme_constant_override("separation", 10)
	var pills := [
		{"t": "X  Rapide", "c": XBOX_COLOR_X, "tc": Color.WHITE},
		{"t": "Y  Médian", "c": XBOX_COLOR_Y, "tc": Color("#0B0F17")},
		{"t": "B  Lourd", "c": XBOX_COLOR_B, "tc": Color.WHITE},
		{"t": "A  Spécial", "c": XBOX_COLOR_A, "tc": Color("#0B0F17")},
		{"t": "LB  Choppe", "c": Color("#0EA5E9"), "tc": Color("#0B0F17")},
		{"t": "RB  Dash/Garde", "c": Color("#64748B"), "tc": Color.WHITE},
		{"t": "LT  Taunt", "c": Color("#9333EA"), "tc": Color.WHITE},
		{"t": "RT  Super Art", "c": Color("#CA8A04"), "tc": Color.WHITE}
	]
	for p in pills:
		var pc := PanelContainer.new()
		var st := StyleBoxFlat.new()
		st.bg_color = p["c"]
		st.set_corner_radius_all(4)
		st.content_margin_left = 8
		st.content_margin_right = 8
		st.content_margin_top = 3
		st.content_margin_bottom = 3
		pc.add_theme_stylebox_override("panel", st)
		var lbl := Label.new()
		lbl.text = p["t"]
		lbl.add_theme_font_size_override("font_size", 12)
		lbl.add_theme_color_override("font_color", p["tc"])
		pc.add_child(lbl)
		hbox.add_child(pc)
	return hbox


func _toggle_player_pad_device() -> void:
	var prefix := "p1_" if _remap_player_tab == 0 else "p2_"
	var cur_dev := int(_bindings.get(prefix + "light", {}).get("device", _remap_player_tab))
	var next_dev := (cur_dev + 1) % 2
	for def in ACTION_DEFS:
		var act := prefix + str(def["key"])
		if _bindings.has(act):
			_bindings[act]["device"] = next_dev
	_apply_bindings_to_input_map()
	_save_controls()
	_refresh_remap_rows()
	_lbl_remap_status.text = "%s assigné au Pad Xbox #%d." % [("Joueur 1" if _remap_player_tab == 0 else "Joueur 2"), next_dev + 1]


func _refresh_select_view() -> void:
	if not _lbl_p1_card:
		return
	var mode_names := {
		"VS_AI": "ARCADE / VERSUS IA",
		"VS_LOCAL": "VERSUS LOCAL (2 MANETTES XBOX / CLAVIER)",
		"TRAINING": "ENTRAÎNEMENT (FRAME DATA 60 Hz)",
		"DEMO_AI": "DÉMONSTRATION (IA vs IA)"
	}
	_lbl_mode_badge.text = "MODE : %s" % mode_names.get(_selected_mode, _selected_mode)

	var p1 := _fighters[_p1_fighter_idx]
	var p2 := _fighters[_p2_fighter_idx]
	_lbl_p1_card.text = _format_fighter_bbcode(p1)
	_lbl_p2_card.text = _format_fighter_bbcode(p2)

	var stg := _stages[_stage_idx]
	_lbl_stage_info.text = "Arène : %s\n%s" % [stg.get("display_name", "Weldyn"), stg.get("subtitle", "")]
	_lbl_diff_val.text = "IA Niv. %d" % _ai_difficulty
	var show_frame := _training_hud_enabled or (_selected_mode == "TRAINING")
	_btn_training_toggle.text = "Overlay Frame-Data [F3] : %s" % ("ON" if show_frame else "OFF")


func _format_fighter_bbcode(f: Dictionary) -> String:
	return "[b][color=#FFE082]%s[/color][/b]\n[i]%s[/i]\n\n• Faction : %s\n• Archétype : [color=#93C5FD]%s[/color]\n\n%s" % [
		str(f.get("display_name", "")).to_upper(),
		str(f.get("title", "")),
		str(f.get("faction", "")),
		str(f.get("fgc_archetype", "")),
		str(f.get("summary", ""))
	]


func _refresh_remap_rows() -> void:
	var prefix := "p1_" if _remap_player_tab == 0 else "p2_"
	_btn_tab_p1.modulate = Color("#FFE082") if _remap_player_tab == 0 else Color("#94A3B8")
	_btn_tab_p2.modulate = Color("#FFE082") if _remap_player_tab == 1 else Color("#94A3B8")
	var pad_dev := int(_bindings.get(prefix + "light", {}).get("device", _remap_player_tab))
	_btn_pad_device.text = "Manette assignée : Pad #%d" % (pad_dev + 1)

	for def in ACTION_DEFS:
		var k: String = def["key"]
		var action_name := prefix + k
		var b: Dictionary = _bindings.get(action_name, {})

		var x_btn: Button = _xbox_remap_buttons[k]
		if _listening_action == action_name and _listening_target == "xbox":
			x_btn.text = ">>> BOUTON / GÂCHETTE XBOX <<<"
		else:
			x_btn.text = _format_xbox_binding_label(b, def["xbox_badge"])

		var kb_btn: Button = _kb_remap_buttons[k]
		if _listening_action == action_name and _listening_target == "keyboard":
			kb_btn.text = ">>> TOUCHE CLAVIER <<<"
		else:
			var key_code := int(b.get("key", KEY_NONE))
			kb_btn.text = OS.get_keycode_string(key_code as Key) if key_code != KEY_NONE else "Non assigné"


func _format_xbox_binding_label(b: Dictionary, default_badge: String) -> String:
	var joy_btn := int(b.get("joy_btn", -1))
	var joy_axis := int(b.get("joy_axis", -1))
	var axis_dir := int(b.get("joy_axis_dir", 0))
	if joy_btn >= 0 and joy_axis >= 0:
		return "%s  (Pad #%d)" % [default_badge, int(b.get("device", 0)) + 1]
	if joy_btn >= 0:
		return "%s  (Pad #%d)" % [_xbox_button_name(joy_btn), int(b.get("device", 0)) + 1]
	if joy_axis >= 0:
		return "%s  (Pad #%d)" % [_xbox_axis_name(joy_axis, axis_dir), int(b.get("device", 0)) + 1]
	return "Non assigné"


func _xbox_button_name(btn_idx: int) -> String:
	match btn_idx:
		JOY_BUTTON_A: return "Bouton A (Vert)"
		JOY_BUTTON_B: return "Bouton B (Rouge)"
		JOY_BUTTON_X: return "Bouton X (Bleu)"
		JOY_BUTTON_Y: return "Bouton Y (Jaune)"
		JOY_BUTTON_LEFT_SHOULDER: return "Gâchette LB"
		JOY_BUTTON_RIGHT_SHOULDER: return "Gâchette RB"
		JOY_BUTTON_START: return "Menu (Start)"
		JOY_BUTTON_BACK: return "View (Select)"
		JOY_BUTTON_DPAD_UP: return "D-Pad ↑"
		JOY_BUTTON_DPAD_DOWN: return "D-Pad ↓"
		JOY_BUTTON_DPAD_LEFT: return "D-Pad ←"
		JOY_BUTTON_DPAD_RIGHT: return "D-Pad →"
		_: return "Bouton Xbox #%d" % btn_idx


func _xbox_axis_name(axis_idx: int, dir_sign: int) -> String:
	match axis_idx:
		JOY_AXIS_TRIGGER_LEFT: return "Gâchette LT"
		JOY_AXIS_TRIGGER_RIGHT: return "Gâchette RT"
		JOY_AXIS_LEFT_X: return "Stick Gauche →" if dir_sign > 0 else "Stick Gauche ←"
		JOY_AXIS_LEFT_Y: return "Stick Gauche ↓" if dir_sign > 0 else "Stick Gauche ↑"
		_: return "Axe #%d (%+d)" % [axis_idx, dir_sign]


func _launch_match() -> void:
	var cfg := get_current_match_config()
	hide_overlay()
	match_start_requested.emit(cfg)


# ==============================================================================
# HELPERS DE STYLE WESNOTH & XBOX BADGES
# ==============================================================================

func _make_framed_panel(border_tint: Color = COLOR_GOLD) -> PanelContainer:
	var p := PanelContainer.new()
	var s := StyleBoxFlat.new()
	s.bg_color = COLOR_PANEL
	s.border_color = border_tint
	s.set_border_width_all(2)
	s.set_corner_radius_all(6)
	s.content_margin_left = 20
	s.content_margin_right = 20
	s.content_margin_top = 16
	s.content_margin_bottom = 16
	p.add_theme_stylebox_override("panel", s)
	return p


func _make_label(txt: String, size_px: int, col: Color, align: HorizontalAlignment) -> Label:
	var lbl := Label.new()
	lbl.text = txt
	lbl.horizontal_alignment = align
	lbl.vertical_alignment = VERTICAL_ALIGNMENT_CENTER
	lbl.add_theme_font_size_override("font_size", size_px)
	lbl.add_theme_color_override("font_color", col)
	lbl.add_theme_color_override("font_shadow_color", Color(0, 0, 0, 0.85))
	lbl.add_theme_constant_override("shadow_offset_x", 1)
	lbl.add_theme_constant_override("shadow_offset_y", 1)
	return lbl


func _make_menu_button(caption: String) -> Button:
	var btn := Button.new()
	btn.text = caption
	btn.custom_minimum_size = Vector2(0, 42)
	btn.add_theme_font_size_override("font_size", 15)
	btn.add_theme_color_override("font_color", COLOR_TEXT)
	btn.add_theme_color_override("font_focus_color", Color.WHITE)
	btn.add_theme_color_override("font_hover_color", Color.WHITE)

	var normal := StyleBoxFlat.new()
	normal.bg_color = Color(0.10, 0.14, 0.22, 0.94)
	normal.border_color = COLOR_GOLD
	normal.set_border_width_all(2)
	normal.set_corner_radius_all(4)
	btn.add_theme_stylebox_override("normal", normal)

	var focus := normal.duplicate()
	focus.bg_color = COLOR_P1_BLUE
	focus.border_color = COLOR_GOLD_BRIGHT
	focus.set_border_width_all(3)
	btn.add_theme_stylebox_override("focus", focus)
	btn.add_theme_stylebox_override("hover", focus)
	return btn


func _make_small_btn(caption: String) -> Button:
	var btn := _make_menu_button(caption)
	btn.custom_minimum_size = Vector2(46, 34)
	btn.add_theme_font_size_override("font_size", 13)
	return btn


func _make_xbox_badge_btn(caption: String, accent_col: Color) -> Button:
	var btn := Button.new()
	btn.text = caption
	btn.add_theme_font_size_override("font_size", 13)
	btn.add_theme_color_override("font_color", Color.WHITE)
	btn.add_theme_color_override("font_focus_color", Color.WHITE)

	var normal := StyleBoxFlat.new()
	normal.bg_color = accent_col.darkened(0.35)
	normal.border_color = accent_col.lightened(0.20)
	normal.set_border_width_all(2)
	normal.set_corner_radius_all(5)
	btn.add_theme_stylebox_override("normal", normal)

	var focus := normal.duplicate()
	focus.bg_color = accent_col
	focus.border_color = COLOR_GOLD_BRIGHT
	focus.set_border_width_all(3)
	btn.add_theme_stylebox_override("focus", focus)
	btn.add_theme_stylebox_override("hover", focus)
	return btn


class TitleCrestBanner extends Control:
	func _draw() -> void:
		var c := size * 0.5
		var r := minf(size.x, size.y) * 0.42
		if r <= 4.0:
			return
		draw_line(c + Vector2(-r * 1.4, r * 0.7), c + Vector2(r * 1.4, -r * 0.7), Color("#A8B2BD"), 4.0, true)
		draw_line(c + Vector2(-r * 1.4, -r * 0.7), c + Vector2(r * 1.4, r * 0.7), Color("#A8B2BD"), 4.0, true)
		var shield := PackedVector2Array([
			c + Vector2(-r * 0.65, -r * 0.8),
			c + Vector2(r * 0.65, -r * 0.8),
			c + Vector2(r * 0.65, r * 0.1),
			c + Vector2(0, r * 0.9),
			c + Vector2(-r * 0.65, r * 0.1)
		])
		draw_colored_polygon(shield, Color("#1E3F7A"))
		for i in range(shield.size()):
			draw_line(shield[i], shield[(i + 1) % shield.size()], Color("#D4AF37"), 3.0, true)
		draw_circle(c + Vector2(0, -r * 0.1), r * 0.22, Color("#D4AF37"))
