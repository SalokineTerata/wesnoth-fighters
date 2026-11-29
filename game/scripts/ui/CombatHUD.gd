class_name CombatHUD
extends CanvasLayer
## HUD eSport FGC 60 Hz conforme a ADR-004 (GBVSR / SF6 / SC6) et Bible DA v1.1.
## - Drain convergent (Inward Drain) vers le timer central pour lecture < 0.2 s
## - Trainee de degats retardes (Red Chunk) avec maintien en combo/hitstun
## - Timer central 99s (alerte < 10s) + pastilles BO3
## - Jauges Super 0..1000 en 4 paliers de 25 % en bas sans obstruer les pieds
## - Bannieres dynamiques FGC, compteur de combo et annonceur central

signal rematch_requested
signal character_select_requested
signal return_to_menu_requested

const COLOR_P1_PRIMARY := Color("#1E3F7A")
const COLOR_P1_LIGHT := Color("#3B75D8")
const COLOR_P1_GOLD := Color("#D4AF37")
const COLOR_P2_PRIMARY := Color("#8C2318")
const COLOR_P2_LIGHT := Color("#C84B31")
const COLOR_P2_IRON := Color("#A8B2BD")
const COLOR_BG_SLATE := Color("#0D1118")
const COLOR_PARCHMENT_TEXT := Color("#F4EBD0")
const COLOR_RED_CHUNK_P1 := Color("#FF3B30")
const COLOR_RED_CHUNK_P2 := Color("#FFB703")
const COLOR_FLASH_WHITE := Color("#FFF5CC")

const TRAIL_HOLD_DURATION := 0.55
const TRAIL_DECAY_RATE := 0.72 # ratio de vie max / seconde

# --- Etat logique affiche ---
var _p1_name: String = "SIR KONRADIN"
var _p1_title: String = "Épéiste de Weldyn"
var _p2_name: String = "GRASHNAK"
var _p2_title: String = "Guerrier Orque du Nord"

var _p1_hp_max: int = 1000
var _p1_hp_cur: int = 1000
var _p1_trail_ratio: float = 1.0
var _p1_trail_hold: float = 0.0
var _p1_in_combo: bool = false
var _p1_hit_flash: float = 0.0

var _p2_hp_max: int = 1000
var _p2_hp_cur: int = 1000
var _p2_trail_ratio: float = 1.0
var _p2_trail_hold: float = 0.0
var _p2_in_combo: bool = false
var _p2_hit_flash: float = 0.0

var _p1_super: int = 0
var _p2_super: int = 0
var _super_max: int = 1000

var _timer_seconds: int = 99
var _timer_infinite: bool = false
var _timer_pulse: float = 0.0

var _rounds_to_win: int = 2
var _p1_rounds_won: int = 0
var _p2_rounds_won: int = 0

var _callout_timers: Array[float] = [0.0, 0.0]
var _combo_fade_timers: Array[float] = [0.0, 0.0]
var _announcement_timer: float = 0.0
var _pulse_clock: float = 0.0

# --- Nœuds UI construits en code ---
var _root: Control
var _p1_portrait: FactionCrestControl
var _p2_portrait: FactionCrestControl
var _p1_bar: InwardHealthBar
var _p2_bar: InwardHealthBar
var _p1_name_label: Label
var _p2_name_label: Label
var _p1_rounds_bar: RoundPipsControl
var _p2_rounds_bar: RoundPipsControl
var _timer_medallion: TimerMedallionControl

var _p1_super_bar: SuperMeterControl
var _p2_super_bar: SuperMeterControl

var _p1_callout_label: Label
var _p2_callout_label: Label
var _p1_combo_panel: PanelContainer
var _p1_combo_hits_label: Label
var _p1_combo_dmg_label: Label
var _p2_combo_panel: PanelContainer
var _p2_combo_hits_label: Label
var _p2_combo_dmg_label: Label

var _announcement_panel: PanelContainer
var _announcement_title: Label
var _announcement_sub: Label

var _post_match_bar: HBoxContainer


func _ready() -> void:
	layer = 10
	_build_ui()
	_refresh_all()


func _unhandled_input(event: InputEvent) -> void:
	if _post_match_bar and _post_match_bar.visible and event is InputEventJoypadButton and event.pressed:
		var jb := event as InputEventJoypadButton
		match jb.button_index:
			JOY_BUTTON_A:
				rematch_requested.emit()
				get_viewport().set_input_as_handled()
			JOY_BUTTON_X:
				character_select_requested.emit()
				get_viewport().set_input_as_handled()
			JOY_BUTTON_B:
				return_to_menu_requested.emit()
				get_viewport().set_input_as_handled()


func _process(delta: float) -> void:
	_pulse_clock += delta
	_update_trail(0, delta)
	_update_trail(1, delta)
	_update_timers_and_fx(delta)


# ==============================================================================
# API PUBLIQUE (Integration Moteur Combat 60 Hz)
# ==============================================================================

func configure_match(p1_data: Dictionary, p2_data: Dictionary, mode: String = "VERSUS", rounds_to_win: int = 2) -> void:
	_p1_name = str(p1_data.get("display_name", "SIR KONRADIN")).to_upper()
	_p1_title = str(p1_data.get("title", "Épéiste de Weldyn"))
	_p2_name = str(p2_data.get("display_name", "GRASHNAK")).to_upper()
	_p2_title = str(p2_data.get("title", "Guerrier Orque du Nord"))
	_p1_hp_max = maxi(1, int(p1_data.get("max_hp", 1000)))
	_p2_hp_max = maxi(1, int(p2_data.get("max_hp", 1000)))
	_p1_hp_cur = _p1_hp_max
	_p2_hp_cur = _p2_hp_max
	_p1_trail_ratio = 1.0
	_p2_trail_ratio = 1.0
	_p1_super = 0
	_p2_super = 0
	_rounds_to_win = maxi(1, rounds_to_win)
	_p1_rounds_won = 0
	_p2_rounds_won = 0
	_timer_infinite = (mode == "TRAINING")
	_timer_seconds = 99

	if _p1_portrait:
		_p1_portrait.faction_id = str(p1_data.get("id", "swordsman_weldyn"))
		_p1_portrait.portrait_texture = p1_data.get("portrait", null)
		_p1_portrait.queue_redraw()
	if _p2_portrait:
		_p2_portrait.faction_id = str(p2_data.get("id", "grunt_northerner"))
		_p2_portrait.portrait_texture = p2_data.get("portrait", null)
		_p2_portrait.queue_redraw()

	set_post_match_menu_visible(false)
	clear_combo(0)
	clear_combo(1)
	_refresh_all()


func set_health(player_idx: int, current_hp: int, max_hp: int = -1, in_combo: bool = false) -> void:
	if player_idx == 0:
		if max_hp > 0:
			_p1_hp_max = max_hp
		var prev_ratio := _get_hp_ratio(0)
		_p1_hp_cur = clampi(current_hp, 0, _p1_hp_max)
		_p1_in_combo = in_combo
		var new_ratio := _get_hp_ratio(0)
		if new_ratio < prev_ratio:
			_p1_trail_hold = TRAIL_HOLD_DURATION
			_p1_hit_flash = 1.0
		elif new_ratio > _p1_trail_ratio:
			_p1_trail_ratio = new_ratio
		_p1_bar.set_values(new_ratio, _p1_trail_ratio, _p1_hit_flash)
	else:
		if max_hp > 0:
			_p2_hp_max = max_hp
		var prev_ratio := _get_hp_ratio(1)
		_p2_hp_cur = clampi(current_hp, 0, _p2_hp_max)
		_p2_in_combo = in_combo
		var new_ratio := _get_hp_ratio(1)
		if new_ratio < prev_ratio:
			_p2_trail_hold = TRAIL_HOLD_DURATION
			_p2_hit_flash = 1.0
		elif new_ratio > _p2_trail_ratio:
			_p2_trail_ratio = new_ratio
		_p2_bar.set_values(new_ratio, _p2_trail_ratio, _p2_hit_flash)


func set_combo_active(player_idx: int, active: bool) -> void:
	if player_idx == 0:
		_p1_in_combo = active
	else:
		_p2_in_combo = active


func set_super_meter(player_idx: int, meter_value: int, max_meter: int = 1000) -> void:
	_super_max = maxi(100, max_meter)
	if player_idx == 0:
		_p1_super = clampi(meter_value, 0, _super_max)
		_p1_super_bar.set_meter(_p1_super, _super_max)
	else:
		_p2_super = clampi(meter_value, 0, _super_max)
		_p2_super_bar.set_meter(_p2_super, _super_max)


func set_timer(seconds: int, infinite: bool = false) -> void:
	_timer_infinite = infinite
	var clamped := clampi(seconds, 0, 99)
	if clamped != _timer_seconds and not infinite and clamped <= 10:
		_timer_pulse = 1.0
	_timer_seconds = clamped
	if _timer_medallion:
		_timer_medallion.seconds = _timer_seconds
		_timer_medallion.infinite = _timer_infinite
		_timer_medallion.queue_redraw()


func set_rounds_won(p1_wins: int, p2_wins: int, rounds_to_win: int = 2) -> void:
	_rounds_to_win = maxi(1, rounds_to_win)
	_p1_rounds_won = clampi(p1_wins, 0, _rounds_to_win)
	_p2_rounds_won = clampi(p2_wins, 0, _rounds_to_win)
	if _p1_rounds_bar:
		_p1_rounds_bar.set_rounds(_p1_rounds_won, _rounds_to_win)
	if _p2_rounds_bar:
		_p2_rounds_bar.set_rounds(_p2_rounds_won, _rounds_to_win)


func trigger_callout(player_idx: int, callout_type: String) -> void:
	var label := _p1_callout_label if player_idx == 0 else _p2_callout_label
	if not label:
		return
	var text := callout_type.to_upper()
	var color := Color("#FFD166")
	match text:
		"COUNTER", "COUNTER HIT", "COUNTER HIT!", "COUNTER!":
			text = "COUNTER HIT!"
			color = Color("#FFB703")
		"PUNISH", "PUNISH!":
			text = "PUNISH!"
			color = Color("#FF4D4D")
		"GUARD", "BLOCK":
			text = "GUARD"
			color = Color("#5BA4FF")
		"GUARD CRUSH", "GUARD CRUSH!":
			text = "GUARD CRUSH!"
			color = Color("#FF6B6B")
		"THROW TECH", "THROW TECH!", "TECH BREAK", "TECH BREAK!":
			text = "THROW TECH!"
			color = Color("#4DD0E1")
		"REVERSAL", "REVERSAL!":
			text = "REVERSAL!"
			color = Color("#D4AF37")
		"FIRST ATTACK", "FIRST ATTACK!":
			text = "FIRST ATTACK!"
			color = Color("#FFE082")

	label.text = text
	label.add_theme_color_override("font_color", color)
	label.visible = true
	label.modulate.a = 1.0
	_callout_timers[clampi(player_idx, 0, 1)] = 1.15


func update_combo(attacker_idx: int, hit_count: int, total_damage: int) -> void:
	if hit_count < 2:
		return
	var panel := _p1_combo_panel if attacker_idx == 0 else _p2_combo_panel
	var hits_lbl := _p1_combo_hits_label if attacker_idx == 0 else _p2_combo_hits_label
	var dmg_lbl := _p1_combo_dmg_label if attacker_idx == 0 else _p2_combo_dmg_label
	if not panel:
		return
	hits_lbl.text = "%d HITS COMBO" % hit_count
	dmg_lbl.text = "%d DÉGÂTS" % total_damage
	panel.visible = true
	panel.modulate.a = 1.0
	_combo_fade_timers[clampi(attacker_idx, 0, 1)] = 1.45


func clear_combo(attacker_idx: int) -> void:
	var idx := clampi(attacker_idx, 0, 1)
	_combo_fade_timers[idx] = 0.0
	var panel := _p1_combo_panel if idx == 0 else _p2_combo_panel
	if panel:
		panel.visible = false


func show_announcement(title: String, subtitle: String = "", duration: float = 1.6, accent_color: Color = Color("#D4AF37")) -> void:
	if not _announcement_panel:
		return
	_announcement_title.text = title.to_upper()
	_announcement_title.add_theme_color_override("font_color", accent_color)
	_announcement_sub.text = subtitle
	_announcement_sub.visible = not subtitle.is_empty()
	_announcement_panel.visible = true
	_announcement_panel.modulate.a = 1.0
	_announcement_timer = duration


func announce_round_start(round_number: int, is_final_round: bool = false) -> void:
	var label := "DERNIER DUEL !" if is_final_round else ("DUEL %d" % round_number)
	show_announcement(label, "EN GARDE — ENGAGEZ !", 1.5, COLOR_P1_GOLD)


func announce_ko(winner_idx: int, winner_name: String, is_double_ko: bool = false, is_time_over: bool = false, is_perfect: bool = false) -> void:
	if is_double_ko:
		show_announcement("DOUBLE K.O. !", "ÉGALITÉ — AUCUN POINT ATTRIBUÉ", 2.1, Color("#FF6B6B"))
		return
	var title := "TEMPS ÉCOULÉ !" if is_time_over else ("PARFAIT — K.O. !" if is_perfect else "K.O. !")
	var color := COLOR_P1_GOLD if winner_idx == 0 else COLOR_P2_LIGHT
	show_announcement(title, "VICTOIRE : %s" % winner_name.to_upper(), 2.4, color)


func set_post_match_menu_visible(should_show: bool) -> void:
	if not _post_match_bar:
		return
	_post_match_bar.visible = should_show
	if should_show and _post_match_bar.get_child_count() > 0:
		var first_btn := _post_match_bar.get_child(0) as Button
		if first_btn:
			first_btn.grab_focus()


func sync_from_combat_state(state: Dictionary) -> void:
	if state.has("timer"):
		set_timer(int(state.get("timer", 99)), bool(state.get("timer_infinite", false)))
	if state.has("p1"):
		var p1: Dictionary = state["p1"]
		set_health(0, int(p1.get("hp", _p1_hp_cur)), int(p1.get("max_hp", _p1_hp_max)), bool(p1.get("in_hitstun", false)))
		set_super_meter(0, int(p1.get("super_meter", _p1_super)), int(p1.get("max_super", 1000)))
	if state.has("p2"):
		var p2: Dictionary = state["p2"]
		set_health(1, int(p2.get("hp", _p2_hp_cur)), int(p2.get("max_hp", _p2_hp_max)), bool(p2.get("in_hitstun", false)))
		set_super_meter(1, int(p2.get("super_meter", _p2_super)), int(p2.get("max_super", 1000)))
	if state.has("p1_rounds") or state.has("p2_rounds"):
		set_rounds_won(int(state.get("p1_rounds", _p1_rounds_won)), int(state.get("p2_rounds", _p2_rounds_won)), _rounds_to_win)


# ==============================================================================
# MISE A JOUR INTERNE
# ==============================================================================

func _get_hp_ratio(player_idx: int) -> float:
	if player_idx == 0:
		return clampf(float(_p1_hp_cur) / float(maxi(1, _p1_hp_max)), 0.0, 1.0)
	return clampf(float(_p2_hp_cur) / float(maxi(1, _p2_hp_max)), 0.0, 1.0)


func _update_trail(player_idx: int, delta: float) -> void:
	var target := _get_hp_ratio(player_idx)
	if player_idx == 0:
		_p1_hit_flash = maxf(0.0, _p1_hit_flash - delta * 4.5)
		if _p1_trail_ratio > target:
			if _p1_in_combo:
				_p1_trail_hold = maxf(_p1_trail_hold, 0.25)
			elif _p1_trail_hold > 0.0:
				_p1_trail_hold -= delta
			else:
				_p1_trail_ratio = maxf(target, _p1_trail_ratio - TRAIL_DECAY_RATE * delta)
		else:
			_p1_trail_ratio = target
		if _p1_bar:
			_p1_bar.danger_pulse = (0.5 + 0.5 * sin(_pulse_clock * 9.0)) if target <= 0.25 and target > 0.0 else 0.0
			_p1_bar.set_values(target, _p1_trail_ratio, _p1_hit_flash)
	else:
		_p2_hit_flash = maxf(0.0, _p2_hit_flash - delta * 4.5)
		if _p2_trail_ratio > target:
			if _p2_in_combo:
				_p2_trail_hold = maxf(_p2_trail_hold, 0.25)
			elif _p2_trail_hold > 0.0:
				_p2_trail_hold -= delta
			else:
				_p2_trail_ratio = maxf(target, _p2_trail_ratio - TRAIL_DECAY_RATE * delta)
		else:
			_p2_trail_ratio = target
		if _p2_bar:
			_p2_bar.danger_pulse = (0.5 + 0.5 * sin(_pulse_clock * 9.0)) if target <= 0.25 and target > 0.0 else 0.0
			_p2_bar.set_values(target, _p2_trail_ratio, _p2_hit_flash)


func _update_timers_and_fx(delta: float) -> void:
	if _timer_pulse > 0.0:
		_timer_pulse = maxf(0.0, _timer_pulse - delta * 3.0)
	if _timer_medallion:
		_timer_medallion.pulse_strength = _timer_pulse
		_timer_medallion.alert_phase = 0.5 + 0.5 * sin(_pulse_clock * 8.0) if (not _timer_infinite and _timer_seconds <= 10) else 0.0
		_timer_medallion.queue_redraw()

	for i in range(2):
		if _callout_timers[i] > 0.0:
			_callout_timers[i] -= delta
			var lbl := _p1_callout_label if i == 0 else _p2_callout_label
			if _callout_timers[i] <= 0.0:
				lbl.visible = false
			elif _callout_timers[i] < 0.25:
				lbl.modulate.a = _callout_timers[i] / 0.25

		if _combo_fade_timers[i] > 0.0:
			_combo_fade_timers[i] -= delta
			var panel := _p1_combo_panel if i == 0 else _p2_combo_panel
			if _combo_fade_timers[i] <= 0.0:
				panel.visible = false
			elif _combo_fade_timers[i] < 0.3:
				panel.modulate.a = _combo_fade_timers[i] / 0.3

	if _announcement_timer > 0.0:
		_announcement_timer -= delta
		if _announcement_timer <= 0.0:
			_announcement_panel.visible = false
		elif _announcement_timer < 0.25:
			_announcement_panel.modulate.a = _announcement_timer / 0.25


func _refresh_all() -> void:
	if not _root:
		return
	_p1_name_label.text = "%s  •  %s" % [_p1_name, _p1_title]
	_p2_name_label.text = "%s  •  %s" % [_p2_title, _p2_name]
	_p1_bar.set_values(_get_hp_ratio(0), _p1_trail_ratio, _p1_hit_flash)
	_p2_bar.set_values(_get_hp_ratio(1), _p2_trail_ratio, _p2_hit_flash)
	_p1_super_bar.set_meter(_p1_super, _super_max)
	_p2_super_bar.set_meter(_p2_super, _super_max)
	_p1_rounds_bar.set_rounds(_p1_rounds_won, _rounds_to_win)
	_p2_rounds_bar.set_rounds(_p2_rounds_won, _rounds_to_win)
	_timer_medallion.seconds = _timer_seconds
	_timer_medallion.infinite = _timer_infinite
	_timer_medallion.queue_redraw()


# ==============================================================================
# CONSTRUCTION ARBORESCENCE UI RESPONSIVE (1080p / 1440p / 4K)
# ==============================================================================

func _build_ui() -> void:
	_root = Control.new()
	_root.name = "CombatHUDRoot"
	_root.set_anchors_preset(Control.PRESET_FULL_RECT)
	_root.mouse_filter = Control.MOUSE_FILTER_IGNORE
	add_child(_root)

	# --- Portraits de faction (haut gauche / haut droite) ---
	_p1_portrait = FactionCrestControl.new()
	_p1_portrait.faction_id = "swordsman_weldyn"
	_p1_portrait.accent_color = COLOR_P1_GOLD
	_p1_portrait.bg_color = COLOR_P1_PRIMARY
	_p1_portrait.anchor_left = 0.022
	_p1_portrait.anchor_top = 0.018
	_p1_portrait.anchor_right = 0.076
	_p1_portrait.anchor_bottom = 0.114
	_p1_portrait.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_root.add_child(_p1_portrait)

	_p2_portrait = FactionCrestControl.new()
	_p2_portrait.faction_id = "grunt_northerner"
	_p2_portrait.accent_color = COLOR_P2_LIGHT
	_p2_portrait.bg_color = COLOR_P2_PRIMARY
	_p2_portrait.anchor_left = 0.924
	_p2_portrait.anchor_top = 0.018
	_p2_portrait.anchor_right = 0.978
	_p2_portrait.anchor_bottom = 0.114
	_p2_portrait.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_root.add_child(_p2_portrait)

	# --- Barres de vie a drain convergent (Inward Drain) ---
	_p1_bar = InwardHealthBar.new()
	_p1_bar.is_left_side = true
	_p1_bar.fill_color_outer = COLOR_P1_PRIMARY
	_p1_bar.fill_color_inner = COLOR_P1_LIGHT
	_p1_bar.frame_color = COLOR_P1_GOLD
	_p1_bar.trail_color = COLOR_RED_CHUNK_P1
	_p1_bar.anchor_left = 0.084
	_p1_bar.anchor_top = 0.032
	_p1_bar.anchor_right = 0.456
	_p1_bar.anchor_bottom = 0.074
	_p1_bar.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_root.add_child(_p1_bar)

	_p2_bar = InwardHealthBar.new()
	_p2_bar.is_left_side = false
	_p2_bar.fill_color_outer = COLOR_P2_PRIMARY
	_p2_bar.fill_color_inner = COLOR_P2_LIGHT
	_p2_bar.frame_color = COLOR_P2_IRON
	_p2_bar.trail_color = COLOR_RED_CHUNK_P2
	_p2_bar.anchor_left = 0.544
	_p2_bar.anchor_top = 0.032
	_p2_bar.anchor_right = 0.916
	_p2_bar.anchor_bottom = 0.074
	_p2_bar.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_root.add_child(_p2_bar)

	# --- Noms & Titres Wesnoth ---
	_p1_name_label = _make_hud_label(16, COLOR_PARCHMENT_TEXT, HORIZONTAL_ALIGNMENT_LEFT)
	_p1_name_label.anchor_left = 0.086
	_p1_name_label.anchor_top = 0.078
	_p1_name_label.anchor_right = 0.360
	_p1_name_label.anchor_bottom = 0.112
	_root.add_child(_p1_name_label)

	_p2_name_label = _make_hud_label(16, COLOR_PARCHMENT_TEXT, HORIZONTAL_ALIGNMENT_RIGHT)
	_p2_name_label.anchor_left = 0.640
	_p2_name_label.anchor_top = 0.078
	_p2_name_label.anchor_right = 0.914
	_p2_name_label.anchor_bottom = 0.112
	_root.add_child(_p2_name_label)

	# --- Pastilles de Rounds BO3 (pres du centre) ---
	_p1_rounds_bar = RoundPipsControl.new()
	_p1_rounds_bar.align_right = true
	_p1_rounds_bar.active_color = COLOR_P1_GOLD
	_p1_rounds_bar.anchor_left = 0.365
	_p1_rounds_bar.anchor_top = 0.078
	_p1_rounds_bar.anchor_right = 0.456
	_p1_rounds_bar.anchor_bottom = 0.112
	_p1_rounds_bar.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_root.add_child(_p1_rounds_bar)

	_p2_rounds_bar = RoundPipsControl.new()
	_p2_rounds_bar.align_right = false
	_p2_rounds_bar.active_color = COLOR_P2_LIGHT
	_p2_rounds_bar.anchor_left = 0.544
	_p2_rounds_bar.anchor_top = 0.078
	_p2_rounds_bar.anchor_right = 0.635
	_p2_rounds_bar.anchor_bottom = 0.112
	_p2_rounds_bar.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_root.add_child(_p2_rounds_bar)

	# --- Medaillon Timer Central ---
	_timer_medallion = TimerMedallionControl.new()
	_timer_medallion.anchor_left = 0.460
	_timer_medallion.anchor_top = 0.016
	_timer_medallion.anchor_right = 0.540
	_timer_medallion.anchor_bottom = 0.124
	_timer_medallion.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_root.add_child(_timer_medallion)

	# --- Jauges Super en bas (<= 10 % hauteur, laissant pieds & lows 100 % degages) ---
	_p1_super_bar = SuperMeterControl.new()
	_p1_super_bar.is_left_side = true
	_p1_super_bar.fill_color = Color("#2C6AE6")
	_p1_super_bar.ready_color = COLOR_P1_GOLD
	_p1_super_bar.border_color = COLOR_P1_GOLD
	_p1_super_bar.anchor_left = 0.032
	_p1_super_bar.anchor_top = 0.916
	_p1_super_bar.anchor_right = 0.315
	_p1_super_bar.anchor_bottom = 0.966
	_p1_super_bar.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_root.add_child(_p1_super_bar)

	_p2_super_bar = SuperMeterControl.new()
	_p2_super_bar.is_left_side = false
	_p2_super_bar.fill_color = COLOR_P2_LIGHT
	_p2_super_bar.ready_color = Color("#FFB703")
	_p2_super_bar.border_color = COLOR_P2_IRON
	_p2_super_bar.anchor_left = 0.685
	_p2_super_bar.anchor_top = 0.916
	_p2_super_bar.anchor_right = 0.968
	_p2_super_bar.anchor_bottom = 0.966
	_p2_super_bar.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_root.add_child(_p2_super_bar)

	# --- Notifications laterales FGC & Compteurs de Combo ---
	_p1_callout_label = _make_hud_label(24, Color("#FFB703"), HORIZONTAL_ALIGNMENT_LEFT)
	_p1_callout_label.anchor_left = 0.032
	_p1_callout_label.anchor_top = 0.138
	_p1_callout_label.anchor_right = 0.280
	_p1_callout_label.anchor_bottom = 0.185
	_p1_callout_label.visible = false
	_root.add_child(_p1_callout_label)

	_p2_callout_label = _make_hud_label(24, Color("#FFB703"), HORIZONTAL_ALIGNMENT_RIGHT)
	_p2_callout_label.anchor_left = 0.720
	_p2_callout_label.anchor_top = 0.138
	_p2_callout_label.anchor_right = 0.968
	_p2_callout_label.anchor_bottom = 0.185
	_p2_callout_label.visible = false
	_root.add_child(_p2_callout_label)

	var p1_combo := _make_combo_panel(true)
	_p1_combo_panel = p1_combo["panel"]
	_p1_combo_hits_label = p1_combo["hits"]
	_p1_combo_dmg_label = p1_combo["dmg"]
	_p1_combo_panel.anchor_left = 0.032
	_p1_combo_panel.anchor_top = 0.192
	_p1_combo_panel.anchor_right = 0.220
	_p1_combo_panel.anchor_bottom = 0.275
	_root.add_child(_p1_combo_panel)

	var p2_combo := _make_combo_panel(false)
	_p2_combo_panel = p2_combo["panel"]
	_p2_combo_hits_label = p2_combo["hits"]
	_p2_combo_dmg_label = p2_combo["dmg"]
	_p2_combo_panel.anchor_left = 0.780
	_p2_combo_panel.anchor_top = 0.192
	_p2_combo_panel.anchor_right = 0.968
	_p2_combo_panel.anchor_bottom = 0.275
	_root.add_child(_p2_combo_panel)

	# --- Bandeau central dramatique (DUEL / K.O. / VICTOIRE) ---
	_announcement_panel = PanelContainer.new()
	_announcement_panel.anchor_left = 0.200
	_announcement_panel.anchor_top = 0.370
	_announcement_panel.anchor_right = 0.800
	_announcement_panel.anchor_bottom = 0.560
	_announcement_panel.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_announcement_panel.visible = false
	var ann_style := StyleBoxFlat.new()
	ann_style.bg_color = Color(0.05, 0.07, 0.11, 0.88)
	ann_style.border_color = COLOR_P1_GOLD
	ann_style.border_width_top = 3
	ann_style.border_width_bottom = 3
	ann_style.border_width_left = 2
	ann_style.border_width_right = 2
	ann_style.corner_radius_top_left = 6
	ann_style.corner_radius_top_right = 6
	ann_style.corner_radius_bottom_left = 6
	ann_style.corner_radius_bottom_right = 6
	_announcement_panel.add_theme_stylebox_override("panel", ann_style)

	var ann_vbox := VBoxContainer.new()
	ann_vbox.alignment = BoxContainer.ALIGNMENT_CENTER
	ann_vbox.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_announcement_panel.add_child(ann_vbox)

	_announcement_title = _make_hud_label(46, COLOR_P1_GOLD, HORIZONTAL_ALIGNMENT_CENTER)
	_announcement_sub = _make_hud_label(22, COLOR_PARCHMENT_TEXT, HORIZONTAL_ALIGNMENT_CENTER)
	ann_vbox.add_child(_announcement_title)
	ann_vbox.add_child(_announcement_sub)
	_root.add_child(_announcement_panel)

	# --- Barre post-match instantanee (Rematch / Select / Menu) ---
	_post_match_bar = HBoxContainer.new()
	_post_match_bar.alignment = BoxContainer.ALIGNMENT_CENTER
	_post_match_bar.anchor_left = 0.250
	_post_match_bar.anchor_top = 0.620
	_post_match_bar.anchor_right = 0.750
	_post_match_bar.anchor_bottom = 0.700
	_post_match_bar.add_theme_constant_override("separation", 18)
	_post_match_bar.visible = false
	_root.add_child(_post_match_bar)

	var btn_rematch := _make_action_button("[A] REVANCHE INSTANTANÉE")
	btn_rematch.pressed.connect(func() -> void: rematch_requested.emit())
	var btn_select := _make_action_button("[X] CHANGER DE COMBATTANT")
	btn_select.pressed.connect(func() -> void: character_select_requested.emit())
	var btn_menu := _make_action_button("[B] MENU PRINCIPAL")
	btn_menu.pressed.connect(func() -> void: return_to_menu_requested.emit())

	_post_match_bar.add_child(btn_rematch)
	_post_match_bar.add_child(btn_select)
	_post_match_bar.add_child(btn_menu)


func _make_hud_label(font_size: int, color: Color, align: HorizontalAlignment) -> Label:
	var lbl := Label.new()
	lbl.horizontal_alignment = align
	lbl.vertical_alignment = VERTICAL_ALIGNMENT_CENTER
	lbl.mouse_filter = Control.MOUSE_FILTER_IGNORE
	lbl.add_theme_font_size_override("font_size", font_size)
	lbl.add_theme_color_override("font_color", color)
	lbl.add_theme_color_override("font_shadow_color", Color(0.0, 0.0, 0.0, 0.9))
	lbl.add_theme_constant_override("shadow_offset_x", 2)
	lbl.add_theme_constant_override("shadow_offset_y", 2)
	lbl.add_theme_constant_override("outline_size", 2)
	lbl.add_theme_color_override("font_outline_color", Color(0.04, 0.05, 0.08, 0.95))
	return lbl


func _make_combo_panel(is_left: bool) -> Dictionary:
	var panel := PanelContainer.new()
	panel.visible = false
	panel.mouse_filter = Control.MOUSE_FILTER_IGNORE
	var style := StyleBoxFlat.new()
	style.bg_color = Color(0.05, 0.07, 0.12, 0.78)
	style.border_color = COLOR_P1_GOLD if is_left else COLOR_P2_LIGHT
	style.border_width_left = 4 if is_left else 1
	style.border_width_right = 1 if is_left else 4
	style.border_width_top = 1
	style.border_width_bottom = 1
	style.content_margin_left = 12
	style.content_margin_right = 12
	style.content_margin_top = 6
	style.content_margin_bottom = 6
	panel.add_theme_stylebox_override("panel", style)

	var vbox := VBoxContainer.new()
	vbox.mouse_filter = Control.MOUSE_FILTER_IGNORE
	panel.add_child(vbox)

	var align := HORIZONTAL_ALIGNMENT_LEFT if is_left else HORIZONTAL_ALIGNMENT_RIGHT
	var hits := _make_hud_label(26, Color("#FFD166"), align)
	var dmg := _make_hud_label(15, COLOR_PARCHMENT_TEXT, align)
	vbox.add_child(hits)
	vbox.add_child(dmg)
	return {"panel": panel, "hits": hits, "dmg": dmg}


func _make_action_button(caption: String) -> Button:
	var btn := Button.new()
	btn.text = caption
	btn.custom_minimum_size = Vector2(210, 48)
	btn.add_theme_font_size_override("font_size", 16)
	btn.add_theme_color_override("font_color", COLOR_PARCHMENT_TEXT)
	btn.add_theme_color_override("font_focus_color", Color("#FFF8DC"))

	var normal := StyleBoxFlat.new()
	normal.bg_color = Color(0.08, 0.11, 0.18, 0.92)
	normal.border_color = COLOR_P1_GOLD
	normal.set_border_width_all(2)
	normal.set_corner_radius_all(4)
	btn.add_theme_stylebox_override("normal", normal)

	var focus := normal.duplicate()
	focus.bg_color = Color(0.15, 0.24, 0.42, 0.96)
	focus.border_color = Color("#FFE082")
	focus.set_border_width_all(3)
	btn.add_theme_stylebox_override("focus", focus)
	btn.add_theme_stylebox_override("hover", focus)
	return btn


# ==============================================================================
# SOUS-CONTROLES DESSINES EN VECTORIEL (ZERO DEPENDANCE PNG EXTERNE)
# ==============================================================================

class InwardHealthBar extends Control:
	var is_left_side: bool = true
	var fill_color_outer: Color = Color("#1E3F7A")
	var fill_color_inner: Color = Color("#3B75D8")
	var frame_color: Color = Color("#D4AF37")
	var trail_color: Color = Color("#FF3B30")
	var hp_ratio: float = 1.0
	var trail_ratio: float = 1.0
	var hit_flash: float = 0.0
	var danger_pulse: float = 0.0

	func set_values(hp: float, trail: float, flash: float) -> void:
		var clamped_hp := clampf(hp, 0.0, 1.0)
		var clamped_trail := clampf(trail, clamped_hp, 1.0)
		if not is_equal_approx(hp_ratio, clamped_hp) or not is_equal_approx(trail_ratio, clamped_trail) or not is_equal_approx(hit_flash, flash) or danger_pulse > 0.0:
			hp_ratio = clamped_hp
			trail_ratio = clamped_trail
			hit_flash = flash
			queue_redraw()

	func _draw() -> void:
		var w := size.x
		var h := size.y
		if w <= 2.0 or h <= 2.0:
			return

		var pad := 3.0
		var inner_w := w - pad * 2.0
		var inner_h := h - pad * 2.0

		# Fond sombre semi-opaque pour contraste maximal
		draw_rect(Rect2(Vector2.ZERO, size), Color(0.05, 0.06, 0.09, 0.90), true)

		# Drain convergent (Inward Drain) :
		# - P1 (gauche) : ancre a droite (cote timer), se vide de gauche -> droite
		# - P2 (droite) : ancre a gauche (cote timer), se vide de droite -> gauche
		if trail_ratio > hp_ratio:
			var trail_w := inner_w * trail_ratio
			var trail_x := (pad + inner_w - trail_w) if is_left_side else pad
			var flash_col := trail_color.lerp(Color("#FFF5CC"), hit_flash * 0.65)
			draw_rect(Rect2(trail_x, pad, trail_w, inner_h), flash_col, true)

		if hp_ratio > 0.0:
			var hp_w := inner_w * hp_ratio
			var hp_x := (pad + inner_w - hp_w) if is_left_side else pad
			var base_col := fill_color_inner.lerp(Color("#FF5252"), danger_pulse * 0.45)
			draw_rect(Rect2(hp_x, pad, hp_w, inner_h), base_col, true)
			# Bande inferieure ombree pour relief metallique
			draw_rect(Rect2(hp_x, pad + inner_h * 0.55, hp_w, inner_h * 0.45), fill_color_outer.darkened(0.20), true)
			# Reflet superieur net
			draw_rect(Rect2(hp_x, pad, hp_w, maxf(2.0, inner_h * 0.14)), Color(1.0, 1.0, 1.0, 0.28), true)

		# Graduations subtiles 25 % / 50 % / 75 %
		for q: float in [0.25, 0.50, 0.75]:
			var qx: float = pad + inner_w * q
			draw_line(Vector2(qx, pad), Vector2(qx, pad + inner_h * 0.35), Color(0.0, 0.0, 0.0, 0.45), 1.5)

		# Bordure heradique
		draw_rect(Rect2(Vector2.ZERO, size), frame_color, false, 2.5)
		# Renfort bord interne pres du timer
		var inner_edge_x := w - 2.0 if is_left_side else 2.0
		draw_line(Vector2(inner_edge_x, 0.0), Vector2(inner_edge_x, h), Color("#FFF3B0"), 3.0)


class TimerMedallionControl extends Control:
	var seconds: int = 99
	var infinite: bool = false
	var pulse_strength: float = 0.0
	var alert_phase: float = 0.0

	func _draw() -> void:
		var c := size * 0.5
		var r := minf(size.x, size.y) * 0.46
		if r <= 4.0:
			return

		var bg := Color(0.06, 0.08, 0.13, 0.94).lerp(Color("#4A1210"), alert_phase * 0.55)
		var rim := Color("#D4AF37").lerp(Color("#FF4D4D"), alert_phase * 0.7)

		# Octogone blason de Weldyn
		var pts := PackedVector2Array()
		for i in range(8):
			var ang := deg_to_rad(22.5 + float(i) * 45.0)
			pts.append(c + Vector2(cos(ang), sin(ang)) * r)
		draw_colored_polygon(pts, bg)
		for i in range(8):
			draw_line(pts[i], pts[(i + 1) % 8], rim, 3.0, true)

		var font := ThemeDB.fallback_font
		var txt := "∞" if infinite else ("%02d" % seconds)
		var font_size := int(clampf(r * 0.92 * (1.0 + pulse_strength * 0.12), 20.0, 56.0))
		var txt_col := Color("#FFE082") if infinite or seconds > 10 else Color("#FF5E57").lerp(Color.WHITE, alert_phase * 0.4)
		var text_size := font.get_string_size(txt, HORIZONTAL_ALIGNMENT_CENTER, -1, font_size)
		var baseline := Vector2(c.x - text_size.x * 0.5, c.y + text_size.y * 0.30)
		draw_string(font, baseline + Vector2(2, 2), txt, HORIZONTAL_ALIGNMENT_LEFT, -1, font_size, Color(0, 0, 0, 0.85))
		draw_string(font, baseline, txt, HORIZONTAL_ALIGNMENT_LEFT, -1, font_size, txt_col)


class RoundPipsControl extends Control:
	var align_right: bool = true
	var active_color: Color = Color("#D4AF37")
	var won: int = 0
	var total: int = 2

	func set_rounds(w: int, t: int) -> void:
		won = w
		total = maxi(1, t)
		queue_redraw()

	func _draw() -> void:
		var r := clampf(size.y * 0.28, 6.0, 12.0)
		var spacing := r * 2.8
		var cy := size.y * 0.5
		for i in range(total):
			var idx := (total - 1 - i) if align_right else i
			var cx := (size.x - r - 4.0 - float(idx) * spacing) if align_right else (r + 4.0 + float(idx) * spacing)
			var is_won := i < won
			draw_circle(Vector2(cx, cy), r + 1.5, Color("#0A0D12"))
			draw_circle(Vector2(cx, cy), r, active_color if is_won else Color("#232936"))
			draw_arc(Vector2(cx, cy), r, 0.0, TAU, 20, Color("#FFF3B0") if is_won else Color("#4A5366"), 1.6)


class SuperMeterControl extends Control:
	var is_left_side: bool = true
	var fill_color: Color = Color("#2C6AE6")
	var ready_color: Color = Color("#D4AF37")
	var border_color: Color = Color("#D4AF37")
	var value: int = 0
	var max_value: int = 1000

	func set_meter(val: int, max_val: int) -> void:
		value = val
		max_value = maxi(100, max_val)
		queue_redraw()

	func _draw() -> void:
		var w := size.x
		var h := size.y
		if w <= 4.0 or h <= 4.0:
			return

		var badge_w := clampf(h * 1.15, 28.0, 48.0)
		var bar_x := badge_w + 6.0 if is_left_side else 0.0
		var bar_w := w - badge_w - 6.0
		var badge_x := 0.0 if is_left_side else (w - badge_w)

		var ratio := clampf(float(value) / float(max_value), 0.0, 1.0)
		var stock := int(floor(ratio * 4.0 + 0.0001))

		# Fond jauge Super (4 paliers de 25 %)
		draw_rect(Rect2(bar_x, 4.0, bar_w, h - 8.0), Color(0.05, 0.07, 0.11, 0.88), true)
		if ratio > 0.0:
			var fill_w := (bar_w - 4.0) * ratio
			var fx := (bar_x + 2.0) if is_left_side else (bar_x + bar_w - 2.0 - fill_w)
			var col := ready_color if stock >= 4 else fill_color
			draw_rect(Rect2(fx, 6.0, fill_w, h - 12.0), col, true)
			draw_rect(Rect2(fx, 6.0, fill_w, maxf(2.0, (h - 12.0) * 0.25)), Color(1, 1, 1, 0.28), true)

		# 3 separateurs nets pour les 4 paliers de 25 %
		for seg in range(1, 4):
			var sx := bar_x + bar_w * (float(seg) / 4.0)
			draw_line(Vector2(sx, 2.0), Vector2(sx, h - 2.0), Color("#0B0E14"), 3.0)
			draw_line(Vector2(sx, 4.0), Vector2(sx, h - 4.0), border_color, 1.0)

		draw_rect(Rect2(bar_x, 4.0, bar_w, h - 8.0), border_color, false, 2.0)

		# Badge de stock (0..4) + repere gachette Xbox RT
		var badge_rect := Rect2(badge_x, 0.0, badge_w, h)
		draw_rect(badge_rect, Color(0.07, 0.09, 0.14, 0.94), true)
		draw_rect(badge_rect, ready_color if stock > 0 else border_color, false, 2.0)
		var font := ThemeDB.fallback_font
		var txt := str(stock)
		var fsize := int(clampf(h * 0.56, 15.0, 26.0))
		var tsize := font.get_string_size(txt, HORIZONTAL_ALIGNMENT_CENTER, -1, fsize)
		var pos := Vector2(badge_x + (badge_w - tsize.x) * 0.5, (h + tsize.y * 0.45) * 0.48)
		draw_string(font, pos, txt, HORIZONTAL_ALIGNMENT_LEFT, -1, fsize, ready_color if stock >= 1 else Color("#9AA5B8"))

		# Indice Xbox RT pour Super Art (discret, mis en valeur a 4/4)
		var rt_txt := "RT"
		var rt_col := Color("#FFE082") if stock >= 4 else Color("#94A3B8")
		var rt_pos := Vector2(badge_x + (badge_w - 16.0) * 0.5, h - 4.0)
		draw_string(font, rt_pos, rt_txt, HORIZONTAL_ALIGNMENT_LEFT, -1, 10, rt_col)

		if stock >= 4:
			var ready_txt := "[RT] SUPER PRÊT"
			var rx := (bar_x + 10.0) if is_left_side else (bar_x + bar_w - 118.0)
			draw_string(font, Vector2(rx, h * 0.63), ready_txt, HORIZONTAL_ALIGNMENT_LEFT, -1, 12, Color("#0B0E14"))
			draw_string(font, Vector2(rx - 1.0, h * 0.63 - 1.0), ready_txt, HORIZONTAL_ALIGNMENT_LEFT, -1, 12, Color("#FFF8DC"))


class FactionCrestControl extends Control:
	var faction_id: String = "swordsman_weldyn"
	var bg_color: Color = Color("#1E3F7A")
	var accent_color: Color = Color("#D4AF37")
	var portrait_texture: Texture2D = null

	func _draw() -> void:
		var c := size * 0.5
		var r := minf(size.x, size.y) * 0.46
		if r <= 4.0:
			return
		draw_circle(c, r, bg_color.darkened(0.35))
		if portrait_texture:
			var rect := Rect2(c - Vector2(r * 0.85, r * 0.85), Vector2(r * 1.7, r * 1.7))
			draw_texture_rect(portrait_texture, rect, false)
		else:
			# Embleme vectoriel Wesnoth (Couronne/Epee Weldyn vs Crocs/Hache du Nord)
			if faction_id == "swordsman_weldyn":
				# Lame verticale & garde d'or
				draw_line(c + Vector2(0, -r * 0.58), c + Vector2(0, r * 0.55), Color("#DCE4EE"), 4.0)
				draw_line(c + Vector2(-r * 0.35, r * 0.18), c + Vector2(r * 0.35, r * 0.18), accent_color, 4.0)
				# Couronne 3 pointes
				var crown := PackedVector2Array([
					c + Vector2(-r * 0.38, -r * 0.15),
					c + Vector2(-r * 0.44, -r * 0.45),
					c + Vector2(-r * 0.16, -r * 0.28),
					c + Vector2(0, -r * 0.55),
					c + Vector2(r * 0.16, -r * 0.28),
					c + Vector2(r * 0.44, -r * 0.45),
					c + Vector2(r * 0.38, -r * 0.15)
				])
				draw_colored_polygon(crown, accent_color)
			else:
				# Crocs d'orque & fer de hache crante
				var axe := PackedVector2Array([
					c + Vector2(-r * 0.45, -r * 0.45),
					c + Vector2(r * 0.38, -r * 0.25),
					c + Vector2(r * 0.45, r * 0.22),
					c + Vector2(-r * 0.12, r * 0.42)
				])
				draw_colored_polygon(axe, Color("#6C737E"))
				draw_line(c + Vector2(-r * 0.35, r * 0.50), c + Vector2(r * 0.28, -r * 0.48), Color("#4A3324"), 4.0)
				draw_line(c + Vector2(-r * 0.30, r * 0.25), c + Vector2(-r * 0.15, r * 0.02), Color("#F0E6CE"), 3.5)
				draw_line(c + Vector2(r * 0.30, r * 0.25), c + Vector2(r * 0.15, r * 0.02), Color("#F0E6CE"), 3.5)

		draw_arc(c, r, 0.0, TAU, 32, accent_color, 3.0, true)
