class_name InputRingBuffer
extends RefCounted

## Tampon circulaire de 60 frames avec fenetre d'input buffer de 5 frames (ADR-004).
## Supporte les 6 boutons (LP/MP/HP/LK/MK/HK), notation numpad orientee par facing,
## motions 236 (QCF), 623 (DP), 214 (QCB), 236236 (Super), charge [4]6 et choppe (LP+LK / L+M).

const _FixedMath = preload("res://scripts/combat/FixedMath.gd")

const BTN_UP: int = 1 << 0
const BTN_DOWN: int = 1 << 1
const BTN_LEFT: int = 1 << 2
const BTN_RIGHT: int = 1 << 3
const BTN_LP: int = 1 << 4
const BTN_MP: int = 1 << 5
const BTN_HP: int = 1 << 6
const BTN_LK: int = 1 << 7
const BTN_MK: int = 1 << 8
const BTN_HK: int = 1 << 9
const BTN_THROW: int = 1 << 10

## Standardisation 100 % Manette Xbox ("Xbox Controller First")
const BTN_X: int = BTN_LP      ## Coup Rapide (Light)
const BTN_Y: int = BTN_MP      ## Coup Median (Medium)
const BTN_B: int = BTN_HP      ## Coup Lourd (Heavy)
const BTN_A: int = 1 << 11     ## Raccourci Coup Special (→+A=236, ↑+A=623, ←+A=214)
const BTN_LB: int = BTN_THROW  ## Raccourci Choppe (LB ou X+A)
const BTN_RB: int = 1 << 12    ## Macro Dash / Garde
const BTN_LT: int = 1 << 13    ## Provocation (Taunt)
const BTN_RT: int = 1 << 14    ## Raccourci Super Art (236236H)

const MASK_L: int = BTN_LP | BTN_LK
const MASK_M: int = BTN_MP | BTN_MK
const MASK_H: int = BTN_HP | BTN_HK
const MASK_PUNCH: int = BTN_LP | BTN_MP | BTN_HP
const MASK_KICK: int = BTN_LK | BTN_MK | BTN_HK
const MASK_ATTACK: int = MASK_L | MASK_M | MASK_H
const MASK_DIR: int = BTN_UP | BTN_DOWN | BTN_LEFT | BTN_RIGHT

var capacity: int = _FixedMath.INPUT_RING_CAPACITY
var buffer_window: int = _FixedMath.INPUT_BUFFER_WINDOW

var _frames: Array[int] = []
var _facings: Array[int] = []
var _head: int = -1
var _count: int = 0
var _tick: int = 0
var _consumed_tick: int = -1


func _init(p_capacity: int = _FixedMath.INPUT_RING_CAPACITY, p_buffer_window: int = _FixedMath.INPUT_BUFFER_WINDOW) -> void:
	capacity = p_capacity
	buffer_window = p_buffer_window
	clear()


func clear() -> void:
	_frames.resize(capacity)
	_facings.resize(capacity)
	for i in range(capacity):
		_frames[i] = 0
		_facings[i] = 1
	_head = -1
	_count = 0
	_tick = 0
	_consumed_tick = -1


static func clean_socd(raw_mask: int) -> int:
	## Nettoyage SOCD tournoi (L+R -> Neutre, U+D -> Neutre).
	var cleaned: int = raw_mask
	if (cleaned & BTN_LEFT) != 0 and (cleaned & BTN_RIGHT) != 0:
		cleaned &= ~(BTN_LEFT | BTN_RIGHT)
	if (cleaned & BTN_UP) != 0 and (cleaned & BTN_DOWN) != 0:
		cleaned &= ~(BTN_UP | BTN_DOWN)
	return cleaned


static func mask_to_numpad(mask: int, facing: int) -> int:
	## Convertit un masque directionnel en notation numpad (1..9) selon le facing (+1 / -1).
	var horiz: int = 0
	if (mask & BTN_RIGHT) != 0:
		horiz += 1
	if (mask & BTN_LEFT) != 0:
		horiz -= 1

	var vert: int = 0
	if (mask & BTN_UP) != 0:
		vert += 1
	if (mask & BTN_DOWN) != 0:
		vert -= 1

	var rel_x: int = horiz if facing >= 0 else -horiz
	if vert < 0:
		if rel_x < 0:
			return 1
		if rel_x > 0:
			return 3
		return 2
	elif vert > 0:
		if rel_x < 0:
			return 7
		if rel_x > 0:
			return 9
		return 8
	else:
		if rel_x < 0:
			return 4
		if rel_x > 0:
			return 6
		return 5


static func numpad_to_mask(numpad: int, facing: int, buttons_mask: int = 0) -> int:
	## Helper deterministe (tests / IA) : convertit une direction numpad relative + boutons en masque brut.
	var rel_x: int = 0
	var vert: int = 0
	match numpad:
		1:
			rel_x = -1
			vert = -1
		2:
			rel_x = 0
			vert = -1
		3:
			rel_x = 1
			vert = -1
		4:
			rel_x = -1
			vert = 0
		5:
			rel_x = 0
			vert = 0
		6:
			rel_x = 1
			vert = 0
		7:
			rel_x = -1
			vert = 1
		8:
			rel_x = 0
			vert = 1
		9:
			rel_x = 1
			vert = 1

	var horiz: int = rel_x if facing >= 0 else -rel_x
	var out: int = buttons_mask
	if horiz > 0:
		out |= BTN_RIGHT
	elif horiz < 0:
		out |= BTN_LEFT
	if vert > 0:
		out |= BTN_UP
	elif vert < 0:
		out |= BTN_DOWN
	return out


func push_frame(raw_mask: int, facing: int = 1) -> void:
	var cleaned: int = clean_socd(raw_mask)
	_head = (_head + 1) % capacity
	_frames[_head] = cleaned
	_facings[_head] = 1 if facing >= 0 else -1
	if _count < capacity:
		_count += 1
	_tick += 1


func get_mask_at(offset_back: int) -> int:
	if offset_back < 0 or offset_back >= _count:
		return 0
	var idx: int = (_head - offset_back + capacity) % capacity
	return _frames[idx]


func get_facing_at(offset_back: int) -> int:
	if offset_back < 0 or offset_back >= _count:
		return 1
	var idx: int = (_head - offset_back + capacity) % capacity
	return _facings[idx]


func get_numpad_at(offset_back: int, facing_override: int = 0) -> int:
	if offset_back < 0 or offset_back >= _count:
		return 5
	var f: int = facing_override if facing_override != 0 else get_facing_at(offset_back)
	return mask_to_numpad(get_mask_at(offset_back), f)


func get_current_mask() -> int:
	return get_mask_at(0)


func get_current_numpad(facing_override: int = 0) -> int:
	return get_numpad_at(0, facing_override)


func is_held(btn_mask: int) -> bool:
	return (get_mask_at(0) & btn_mask) != 0


func is_just_pressed_at(btn_mask: int, offset_back: int) -> bool:
	if offset_back < 0 or offset_back >= _count:
		return false
	var tick_at_offset: int = _tick - offset_back
	if tick_at_offset <= _consumed_tick:
		return false
	var cur: int = get_mask_at(offset_back) & btn_mask
	if cur == 0:
		return false
	var prev: int = get_mask_at(offset_back + 1) & btn_mask
	return (cur & ~prev) != 0


func find_buffered_press(btn_mask: int, window: int = -1) -> int:
	## Retourne le decalage (0..window-1) de la pression la plus recente non consommee, ou -1.
	var win: int = window if window > 0 else buffer_window
	var limit: int = win if win < _count else _count
	for off in range(limit):
		if is_just_pressed_at(btn_mask, off):
			return off
	return -1


func is_throw_buffered(window: int = -1) -> int:
	## Detecte BTN_LB (BTN_THROW), X+A, LP+LK, ou LP+MP (L+M) avec tolerance 2 frames.
	var win: int = window if window > 0 else buffer_window
	var limit: int = win if win < _count else _count
	for off in range(limit):
		var tick_at_off: int = _tick - off
		if tick_at_off <= _consumed_tick:
			continue
		if is_just_pressed_at(BTN_LB, off):
			return off
		var cur: int = get_mask_at(off)
		var prev: int = get_mask_at(off + 1)
		var both_xa: bool = (cur & BTN_X) != 0 and (cur & BTN_A) != 0
		var both_lpk: bool = (cur & BTN_LP) != 0 and (cur & BTN_LK) != 0
		var both_lm: bool = (cur & BTN_LP) != 0 and (cur & BTN_MP) != 0
		if both_xa and (((prev & BTN_X) == 0) or ((prev & BTN_A) == 0)):
			return off
		if both_lpk and (((prev & BTN_LP) == 0) or ((prev & BTN_LK) == 0)):
			return off
		if both_lm and (((prev & BTN_LP) == 0) or ((prev & BTN_MP) == 0)):
			return off
	return -1


func get_buffered_special_shortcut(facing: int, window: int = -1) -> Dictionary:
	## Detecte le raccourci Xbox Special (BTN_A) : →+A = 236, ↑+A = 623, ←+A = 214, Neutre/↓+A = 236.
	var win: int = window if window > 0 else buffer_window
	var limit: int = win if win < _count else _count
	for off in range(limit):
		var tick_at_off: int = _tick - off
		if tick_at_off <= _consumed_tick:
			continue
		if is_just_pressed_at(BTN_A, off):
			var cur: int = get_mask_at(off)
			if (cur & BTN_X) != 0:
				continue
			var d: int = get_numpad_at(off, facing)
			var motion: String = "236"
			if d == 7 or d == 8 or d == 9:
				motion = "623"
			elif d == 4 or d == 1:
				motion = "214"
			else:
				motion = "236"
			return {"motion": motion, "strength": "M", "offset": off}
	return {"motion": "", "strength": "", "offset": -1}


static func format_xbox_notation(move_id: String) -> String:
	## Retourne la commande officielle en langage Manette Xbox (X, Y, B, A, LB, RB, LT, RT).
	match move_id:
		"5L": return "Neutre + X (Rapide)"
		"2L": return "↓ + X"
		"5M": return "Neutre + Y (Médian)"
		"2M": return "↓ + Y"
		"5H": return "Neutre + B (Lourd)"
		"2H": return "↓ + B"
		"j.L": return "Saut + X"
		"j.M": return "Saut + Y"
		"j.H": return "Saut + B"
		"throw": return "LB (ou X + A)"
		"236L": return "↓ ↘ → + X (ou → + A)"
		"236M": return "↓ ↘ → + Y (ou → + A)"
		"236H": return "↓ ↘ → + B (ou → + A)"
		"623L": return "→ ↓ ↘ + X (ou ↑ + A)"
		"623M": return "→ ↓ ↘ + Y (ou ↑ + A)"
		"623H": return "→ ↓ ↘ + B (ou ↑ + A)"
		"214L": return "↓ ↙ ← + X (ou ← + A)"
		"214M": return "↓ ↙ ← + Y (ou ← + A)"
		"214H": return "↓ ↙ ← + B (ou ← + A)"
		"236236H": return "RT (ou ↓ ↘ → ↓ ↘ → + B / RT)"
		"dash_fwd": return "RB (ou → →)"
		"backdash": return "← + RB (ou ← ←)"
		"guard": return "← / ↙ (ou RB)"
		"taunt": return "LT"

	var formatted: String = move_id
	formatted = formatted.replace("236236", "↓ ↘ → ↓ ↘ → + ")
	formatted = formatted.replace("623", "→ ↓ ↘ + ")
	formatted = formatted.replace("236", "↓ ↘ → + ")
	formatted = formatted.replace("214", "↓ ↙ ← + ")
	if formatted.ends_with("L"):
		formatted = formatted.substr(0, formatted.length() - 1) + "X"
	elif formatted.ends_with("M"):
		formatted = formatted.substr(0, formatted.length() - 1) + "Y"
	elif formatted.ends_with("H"):
		formatted = formatted.substr(0, formatted.length() - 1) + "B"
	return formatted


func consume_buffer() -> void:
	_consumed_tick = _tick


func match_motion_sequence(sequence: Array, max_span_frames: int, facing: int, end_offset: int = 0) -> bool:
	## Verifie si la sequence numpad apparait dans l'ordre dans [end_offset .. end_offset + max_span_frames].
	if sequence.is_empty() or _count == 0:
		return false
	var seq_idx: int = sequence.size() - 1
	var max_off: int = end_offset + max_span_frames
	if max_off >= _count:
		max_off = _count - 1

	# Tolerance : la derniere direction de la motion peut etre sur end_offset..end_offset+2
	var started: bool = false
	for off in range(end_offset, max_off + 1):
		var d: int = get_numpad_at(off, facing)
		if not started:
			if off - end_offset > 3:
				return false
			if d == sequence[seq_idx]:
				started = true
				seq_idx -= 1
				if seq_idx < 0:
					return true
		else:
			if d == sequence[seq_idx]:
				seq_idx -= 1
				if seq_idx < 0:
					return true
	return false


func detect_motion(motion_name: String, facing: int, end_offset: int = 0) -> bool:
	match motion_name:
		"236":
			return match_motion_sequence([2, 3, 6], 16, facing, end_offset)
		"214":
			return match_motion_sequence([2, 1, 4], 16, facing, end_offset)
		"623":
			# Autorise 6->2->3 ou 6->2->3->6 (over-rotation)
			if match_motion_sequence([6, 2, 3], 13, facing, end_offset):
				return true
			return match_motion_sequence([6, 2, 3, 6], 14, facing, end_offset)
		"236236":
			return match_motion_sequence([2, 3, 6, 2, 3, 6], 28, facing, end_offset)
		"[4]6":
			return detect_charge_back_forward(30, facing, end_offset)
	return false


func detect_charge_back_forward(charge_frames: int, facing: int, end_offset: int = 0) -> bool:
	if _count < charge_frames + 1:
		return false
	# Verifier direction avant (6, 3 ou 9) a end_offset..end_offset+2
	var fwd_off: int = -1
	for off in range(end_offset, _FixedMath.min_i(end_offset + 3, _count)):
		var d: int = get_numpad_at(off, facing)
		if d == 6 or d == 3 or d == 9:
			fwd_off = off
			break
	if fwd_off < 0:
		return false

	# Chercher au moins `charge_frames` consecutives de 4/1/7 dans les ~10 frames precedant fwd_off
	var consecutive: int = 0
	var search_end: int = _FixedMath.min_i(_count - 1, fwd_off + charge_frames + 10)
	for off in range(fwd_off + 1, search_end + 1):
		var d: int = get_numpad_at(off, facing)
		if d == 4 or d == 1 or d == 7:
			consecutive += 1
			if consecutive >= charge_frames:
				return true
		else:
			if consecutive > 0:
				consecutive = 0
	return false


func get_buffered_strength(window: int = -1) -> Dictionary:
	## Retourne { "strength": "L"|"M"|"H"|"", "offset": int } pour le bouton le plus recent.
	var win: int = window if window > 0 else buffer_window
	var limit: int = win if win < _count else _count
	for off in range(limit):
		var tick_at_off: int = _tick - off
		if tick_at_off <= _consumed_tick:
			continue
		if is_just_pressed_at(MASK_H, off):
			return {"strength": "H", "offset": off}
		if is_just_pressed_at(MASK_M, off):
			return {"strength": "M", "offset": off}
		if is_just_pressed_at(MASK_L, off):
			return {"strength": "L", "offset": off}
	return {"strength": "", "offset": -1}


func serialize() -> Dictionary:
	return {
		"capacity": capacity,
		"buffer_window": buffer_window,
		"frames": _frames.duplicate(),
		"facings": _facings.duplicate(),
		"head": _head,
		"count": _count,
		"tick": _tick,
		"consumed_tick": _consumed_tick,
	}


func deserialize(data: Dictionary) -> void:
	capacity = int(data.get("capacity", _FixedMath.INPUT_RING_CAPACITY))
	buffer_window = int(data.get("buffer_window", _FixedMath.INPUT_BUFFER_WINDOW))
	_frames.clear()
	for v in data.get("frames", []):
		_frames.append(int(v))
	_facings.clear()
	for v in data.get("facings", []):
		_facings.append(int(v))
	if _frames.size() != capacity:
		_frames.resize(capacity)
	if _facings.size() != capacity:
		_facings.resize(capacity)
	_head = int(data.get("head", -1))
	_count = int(data.get("count", 0))
	_tick = int(data.get("tick", 0))
	_consumed_tick = int(data.get("consumed_tick", -1))
