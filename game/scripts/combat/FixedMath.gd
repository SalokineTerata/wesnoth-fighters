class_name FixedMath
extends RefCounted

## Arithmetique entiere 100% deterministe (1 metre = 1000 sous-unites).
## Aucun calcul flottant n'est utilise dans la simulation de combat 60 Hz.

const SCALE: int = 1000
const TICK_RATE_HZ: int = 60

const STAGE_MIN_X: int = -4500
const STAGE_MAX_X: int = 4500
const MAX_FIGHTER_SEPARATION: int = 6000
const GROUND_Y: int = 0

## Constantes FGC deterministes (ADR-004)
const INPUT_RING_CAPACITY: int = 60
const INPUT_BUFFER_WINDOW: int = 5
const THROW_TECH_WINDOW: int = 8
const WAKEUP_THROW_INVULN_FRAMES: int = 5
const EXIT_STUN_THROW_INVULN_FRAMES: int = 5
const MAX_COMBO_SCALING_FLOOR_PCT: int = 20


static func abs_i(v: int) -> int:
	return -v if v < 0 else v


static func sign_i(v: int) -> int:
	if v > 0:
		return 1
	if v < 0:
		return -1
	return 0


static func clamp_i(v: int, lo: int, hi: int) -> int:
	if v < lo:
		return lo
	if v > hi:
		return hi
	return v


static func min_i(a: int, b: int) -> int:
	return a if a < b else b


static func max_i(a: int, b: int) -> int:
	return a if a > b else b


static func meters_to_units(meters: float) -> int:
	return int(round(meters * float(SCALE)))


static func units_to_meters(units: int) -> float:
	return float(units) / float(SCALE)


static func scaled_percent(value: int, pct: int) -> int:
	## Division entiere deterministe : (value * pct) / 100, minimum 1 si value > 0 et pct > 0.
	if value <= 0 or pct <= 0:
		return 0
	var res: int = (value * pct) / 100
	return 1 if res < 1 else res


static func next_rng(state: int) -> int:
	## LCG 32-bit deterministe (Numerical Recipes) masque sur 32 bits non signes.
	return ((state * 1664525) + 1013904223) & 0xFFFFFFFF


static func hash_mix(h: int, value: int) -> int:
	## Melange FNV-1a deterministe sur 64 bits (masque 63 bits positifs).
	var mixed: int = (h ^ (value & 0xFFFFFFFF)) * 1099511628211
	return mixed & 0x7FFFFFFFFFFFFFFF
