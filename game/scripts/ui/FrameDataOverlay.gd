class_name FrameDataOverlay
extends CanvasLayer
## Overlay Frame-Data & Historique d'Inputs Numpad 60 Hz (Mode Entrainement / Debug).
## Activable par la touche F3 (et option Hitboxes via F4).

signal overlay_toggled(is_visible: bool)
signal hitbox_display_toggled(enabled: bool)
signal frame_step_requested
signal reset_positions_requested

const MAX_HISTORY_ENTRIES := 14
const COLOR_BG := Color(0.05, 0.07, 0.11, 0.84)
const COLOR_GOLD := Color("#D4AF37")
const COLOR_TEXT := Color("#F4EBD0")
const COLOR_PLUS := Color("#4ADE80")
const COLOR_MINUS := Color("#F87171")
const COLOR_NEUTRAL := Color("#E2E8F0")

var _overlay_active: bool = false
var _hitboxes_enabled: bool = true

var _frame_num: int = 0
var _hitstop_frames: int = 0
var _p1_state: String = "IDLE"
var _p2_state: String = "IDLE"
var _move_name: String = "-"
var _startup: int = 0
var _active: int = 0
var _recovery: int = 0
var _advantage: int = 0
var _scaling_pct: int = 100

var _input_history: Array[Dictionary] = []

var _root: Control
var _telemetry_panel: PanelContainer
var _history_panel: PanelContainer
var _history_draw: InputHistoryControl

var _lbl_frame: Label
var _lbl_hitstop: Label
var _lbl_states: Label
var _lbl_move: Label
var _lbl_sar: Label
var _lbl_adv: Label
var _lbl_scaling: Label
var _lbl_hints: Label


func _ready() -> void:
	layer = 15
	_build_ui()
	set_overlay_visible(_overlay_active)


func _unhandled_input(event: InputEvent) -> void:
	if event is InputEventKey and event.pressed and not event.echo:
		var key_ev := event as InputEventKey
		if key_ev.keycode == KEY_F3:
			toggle_overlay()
			get_viewport().set_input_as_handled()
		elif _overlay_active and key_ev.keycode == KEY_F4:
			_hitboxes_enabled = not _hitboxes_enabled
			_update_hints()
			hitbox_display_toggled.emit(_hitboxes_enabled)
			get_viewport().set_input_as_handled()
		elif _overlay_active and key_ev.keycode == KEY_F5:
			frame_step_requested.emit()
			get_viewport().set_input_as_handled()
		elif _overlay_active and key_ev.keycode == KEY_BACKSPACE:
			reset_positions_requested.emit()
			get_viewport().set_input_as_handled()
	elif _overlay_active and event is InputEventJoypadButton and event.pressed:
		var jb := event as InputEventJoypadButton
		if jb.button_index == JOY_BUTTON_BACK:
			reset_positions_requested.emit()
			get_viewport().set_input_as_handled()


# ==============================================================================
# API PUBLIQUE
# ==============================================================================

func set_overlay_visible(should_show: bool) -> void:
	_overlay_active = should_show
	visible = should_show
	if _root:
		_root.visible = should_show
	overlay_toggled.emit(should_show)


func toggle_overlay() -> void:
	set_overlay_visible(not _overlay_active)


func is_overlay_visible() -> bool:
	return _overlay_active


func set_hitboxes_enabled(enabled: bool) -> void:
	_hitboxes_enabled = enabled
	_update_hints()


func push_telemetry(data: Dictionary) -> void:
	_frame_num = int(data.get("frame", _frame_num))
	_hitstop_frames = int(data.get("hitstop", _hitstop_frames))
	_p1_state = str(data.get("p1_state", _p1_state))
	_p2_state = str(data.get("p2_state", _p2_state))
	_move_name = str(data.get("move_name", _move_name))
	_startup = int(data.get("startup", _startup))
	_active = int(data.get("active", _active))
	_recovery = int(data.get("recovery", _recovery))
	_advantage = int(data.get("advantage", _advantage))
	_scaling_pct = int(data.get("scaling_pct", _scaling_pct))
	_refresh_telemetry_labels()


func push_input_entry(player_idx: int, dir_numpad: int, buttons: Array, motion_label: String = "", hold_frames: int = 1) -> void:
	if player_idx != 0:
		return # Historique principal centre sur J1 pour la lisibilite
	var clean_buttons: Array[String] = []
	for b in buttons:
		clean_buttons.append(str(b).to_upper())

	# Regroupe les frames maintenues identiques si aucun nouveau mouvement/bouton
	if not _input_history.is_empty() and motion_label.is_empty():
		var top: Dictionary = _input_history[0]
		if int(top.get("dir", 5)) == dir_numpad and top.get("buttons", []) == clean_buttons and str(top.get("motion", "")).is_empty():
			top["frames"] = mini(999, int(top.get("frames", 1)) + maxi(1, hold_frames))
			if _history_draw:
				_history_draw.entries = _input_history
				_history_draw.queue_redraw()
			return

	_input_history.push_front({
		"dir": clampi(dir_numpad, 1, 9),
		"buttons": clean_buttons,
		"motion": motion_label,
		"frames": maxi(1, hold_frames),
	})
	if _input_history.size() > MAX_HISTORY_ENTRIES:
		_input_history.resize(MAX_HISTORY_ENTRIES)

	if _history_draw:
		_history_draw.entries = _input_history
		_history_draw.queue_redraw()


func clear_history() -> void:
	_input_history.clear()
	if _history_draw:
		_history_draw.entries = _input_history
		_history_draw.queue_redraw()


# ==============================================================================
# CONSTRUCTION UI COMPACTE (SANS OBSTRUCTION DU PLAN DE COMBAT)
# ==============================================================================

func _build_ui() -> void:
	_root = Control.new()
	_root.name = "FrameDataRoot"
	_root.set_anchors_preset(Control.PRESET_FULL_RECT)
	_root.mouse_filter = Control.MOUSE_FILTER_IGNORE
	add_child(_root)

	# --- Bandeau Telemetrie compact sous le HUD superieur (Y = 12.8% .. 21.5%) ---
	_telemetry_panel = PanelContainer.new()
	_telemetry_panel.anchor_left = 0.240
	_telemetry_panel.anchor_top = 0.128
	_telemetry_panel.anchor_right = 0.760
	_telemetry_panel.anchor_bottom = 0.215
	_telemetry_panel.mouse_filter = Control.MOUSE_FILTER_IGNORE

	var panel_style := StyleBoxFlat.new()
	panel_style.bg_color = COLOR_BG
	panel_style.border_color = COLOR_GOLD
	panel_style.set_border_width_all(1)
	panel_style.set_corner_radius_all(4)
	panel_style.content_margin_left = 12
	panel_style.content_margin_right = 12
	panel_style.content_margin_top = 6
	panel_style.content_margin_bottom = 6
	_telemetry_panel.add_theme_stylebox_override("panel", panel_style)
	_root.add_child(_telemetry_panel)

	var vbox := VBoxContainer.new()
	vbox.add_theme_constant_override("separation", 3)
	vbox.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_telemetry_panel.add_child(vbox)

	var row1 := HBoxContainer.new()
	row1.alignment = BoxContainer.ALIGNMENT_CENTER
	row1.add_theme_constant_override("separation", 20)
	row1.mouse_filter = Control.MOUSE_FILTER_IGNORE
	vbox.add_child(row1)

	_lbl_frame = _make_mono_label(14, COLOR_GOLD)
	_lbl_hitstop = _make_mono_label(14, COLOR_TEXT)
	_lbl_states = _make_mono_label(14, COLOR_TEXT)
	row1.add_child(_lbl_frame)
	row1.add_child(_lbl_hitstop)
	row1.add_child(_lbl_states)

	var row2 := HBoxContainer.new()
	row2.alignment = BoxContainer.ALIGNMENT_CENTER
	row2.add_theme_constant_override("separation", 18)
	row2.mouse_filter = Control.MOUSE_FILTER_IGNORE
	vbox.add_child(row2)

	_lbl_move = _make_mono_label(14, Color("#93C5FD"))
	_lbl_sar = _make_mono_label(14, COLOR_TEXT)
	_lbl_adv = _make_mono_label(15, COLOR_PLUS)
	_lbl_scaling = _make_mono_label(14, Color("#FDE68A"))
	row2.add_child(_lbl_move)
	row2.add_child(_lbl_sar)
	row2.add_child(_lbl_adv)
	row2.add_child(_lbl_scaling)

	_lbl_hints = _make_mono_label(11, Color("#94A3B8"))
	_lbl_hints.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	vbox.add_child(_lbl_hints)

	# --- Historique Inputs Numpad (colonne gauche, 0.015 .. 0.160 X) ---
	_history_panel = PanelContainer.new()
	_history_panel.anchor_left = 0.014
	_history_panel.anchor_top = 0.285
	_history_panel.anchor_right = 0.165
	_history_panel.anchor_bottom = 0.875
	_history_panel.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_history_panel.add_theme_stylebox_override("panel", panel_style.duplicate())
	_root.add_child(_history_panel)

	var hist_vbox := VBoxContainer.new()
	hist_vbox.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_history_panel.add_child(hist_vbox)

	var hist_header := _make_mono_label(12, COLOR_GOLD)
	hist_header.text = "INPUTS J1 — XBOX"
	hist_header.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	hist_vbox.add_child(hist_header)

	var hist_legend := _make_mono_label(10, Color("#94A3B8"))
	hist_legend.text = "X:Rap  Y:Med  B:Lrd  A:Spé"
	hist_legend.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	hist_vbox.add_child(hist_legend)

	_history_draw = InputHistoryControl.new()
	_history_draw.size_flags_vertical = Control.SIZE_EXPAND_FILL
	_history_draw.mouse_filter = Control.MOUSE_FILTER_IGNORE
	hist_vbox.add_child(_history_draw)

	_refresh_telemetry_labels()
	_update_hints()


func _make_mono_label(font_size: int, color: Color) -> Label:
	var lbl := Label.new()
	lbl.mouse_filter = Control.MOUSE_FILTER_IGNORE
	lbl.add_theme_font_size_override("font_size", font_size)
	lbl.add_theme_color_override("font_color", color)
	lbl.add_theme_color_override("font_shadow_color", Color(0, 0, 0, 0.9))
	lbl.add_theme_constant_override("shadow_offset_x", 1)
	lbl.add_theme_constant_override("shadow_offset_y", 1)
	return lbl


func _refresh_telemetry_labels() -> void:
	if not _lbl_frame:
		return
	_lbl_frame.text = "FRAME #%05d" % _frame_num
	_lbl_hitstop.text = "HITSTOP: %df" % _hitstop_frames
	_lbl_hitstop.add_theme_color_override("font_color", Color("#FBBF24") if _hitstop_frames > 0 else COLOR_TEXT)
	_lbl_states.text = "P1:[%s]  P2:[%s]" % [_p1_state, _p2_state]

	_lbl_move.text = "COUP: %s" % _move_name
	var total := _startup + _active + _recovery
	_lbl_sar.text = "S/A/R: %d / %d / %d (%df)" % [_startup, _active, _recovery, total]

	var adv_prefix := "+" if _advantage > 0 else ""
	_lbl_adv.text = "ADV: %s%df" % [adv_prefix, _advantage]
	var adv_col := COLOR_PLUS if _advantage > 0 else (COLOR_MINUS if _advantage < 0 else COLOR_NEUTRAL)
	_lbl_adv.add_theme_color_override("font_color", adv_col)

	_lbl_scaling.text = "SCALING: %d%%" % _scaling_pct


func _update_hints() -> void:
	if _lbl_hints:
		var hb_txt := "ON" if _hitboxes_enabled else "OFF"
		_lbl_hints.text = "[F3] Masquer  •  [F4] Hitboxes: %s  •  [F5] Pas-à-Pas  •  [View / Retour] Reset" % hb_txt


# ==============================================================================
# RENDU VECTORIEL DE L'HISTORIQUE NUMPAD (FLECHES + BADGES L/M/H/SP/TH/SU)
# ==============================================================================

class InputHistoryControl extends Control:
	var entries: Array[Dictionary] = []

	func _draw() -> void:
		if entries.is_empty():
			var font := ThemeDB.fallback_font
			draw_string(font, Vector2(8, 24), "En attente d'inputs...", HORIZONTAL_ALIGNMENT_LEFT, -1, 12, Color("#64748B"))
			return

		var font := ThemeDB.fallback_font
		var row_h := minf(32.0, maxf(22.0, (size.y - 6.0) / float(MAX_HISTORY_ENTRIES)))
		for i in range(entries.size()):
			var entry: Dictionary = entries[i]
			var y := 6.0 + float(i) * row_h
			if y + row_h > size.y:
				break

			var alpha := 1.0 if i == 0 else clampf(1.0 - float(i) * 0.045, 0.40, 0.95)
			if i % 2 == 0:
				draw_rect(Rect2(2.0, y, size.x - 4.0, row_h - 2.0), Color(1, 1, 1, 0.04 * alpha), true)

			# Direction numpad (1..9)
			var dir_val := int(entry.get("dir", 5))
			var dir_center := Vector2(16.0, y + row_h * 0.48)
			_draw_numpad_glyph(dir_center, dir_val, alpha)

			# Boutons Xbox (X, Y, B, A, LB, RB, LT, RT)
			var bx := 32.0
			var btns: Array = entry.get("buttons", [])
			for b in btns:
				var raw_code := str(b).to_upper()
				var xbox_code := _to_xbox_glyph(raw_code)
				var bcol := _button_color(xbox_code)
				bcol.a = alpha
				var pill_w := maxf(19.0, float(xbox_code.length()) * 8.5 + 8.0)
				var rect := Rect2(bx, y + 3.0, pill_w, row_h - 8.0)
				draw_rect(rect, bcol, true)
				var txt_col := Color(1.0, 1.0, 1.0, alpha) if xbox_code in ["X", "B"] else Color(0.05, 0.06, 0.08, alpha)
				draw_string(font, Vector2(bx + 4.5, y + row_h * 0.64), xbox_code, HORIZONTAL_ALIGNMENT_LEFT, -1, 11, txt_col)
				bx += pill_w + 3.0

			# Notation motion (ex: 236H, 623M)
			var motion := str(entry.get("motion", ""))
			if not motion.is_empty():
				draw_string(font, Vector2(bx + 3.0, y + row_h * 0.64), motion, HORIZONTAL_ALIGNMENT_LEFT, -1, 12, Color(0.98, 0.80, 0.25, alpha))

			# Duree en frames a droite
			var frames := int(entry.get("frames", 1))
			var ftxt := "%df" % frames
			draw_string(font, Vector2(size.x - 30.0, y + row_h * 0.64), ftxt, HORIZONTAL_ALIGNMENT_LEFT, -1, 11, Color(0.70, 0.78, 0.88, alpha))

	func _draw_numpad_glyph(center: Vector2, numpad_dir: int, alpha: float) -> void:
		var col := Color(0.95, 0.92, 0.82, alpha)
		if numpad_dir == 5:
			draw_circle(center, 3.0, Color(0.45, 0.52, 0.62, alpha))
			return
		var vec := Vector2.ZERO
		match numpad_dir:
			1: vec = Vector2(-1, 1).normalized()
			2: vec = Vector2(0, 1)
			3: vec = Vector2(1, 1).normalized()
			4: vec = Vector2(-1, 0)
			6: vec = Vector2(1, 0)
			7: vec = Vector2(-1, -1).normalized()
			8: vec = Vector2(0, -1)
			9: vec = Vector2(1, -1).normalized()

		var tail := center - vec * 6.0
		var tip := center + vec * 7.0
		draw_line(tail, tip, col, 2.2, true)
		var perp := Vector2(-vec.y, vec.x)
		var head := PackedVector2Array([
			tip,
			tip - vec * 4.5 + perp * 3.5,
			tip - vec * 4.5 - perp * 3.5
		])
		draw_colored_polygon(head, col)

	func _to_xbox_glyph(code: String) -> String:
		match code:
			"L", "LP", "LIGHT", "X": return "X"
			"M", "MP", "MEDIUM", "Y": return "Y"
			"H", "HP", "HEAVY", "B": return "B"
			"SP", "SPECIAL", "S", "A": return "A"
			"TH", "THROW", "T", "LB": return "LB"
			"DASH", "GUARD", "RB": return "RB"
			"TAUNT", "LT": return "LT"
			"SU", "SUPER", "RT": return "RT"
			_: return code

	func _button_color(code: String) -> Color:
		match code:
			"X": return Color("#0078D4") # Bleu Xbox (Light)
			"Y": return Color("#F59E0B") # Jaune/Ambre Xbox (Medium)
			"B": return Color("#E11D48") # Rouge Xbox (Heavy)
			"A": return Color("#22C55E") # Vert Xbox (Special)
			"LB": return Color("#38BDF8") # Choppe / Dechoppe
			"RB": return Color("#94A3B8") # Macro Dash / Garde
			"LT": return Color("#C084FC") # Provocation
			"RT": return Color("#FDE047") # Super Art
			_: return Color("#CBD5E1")
