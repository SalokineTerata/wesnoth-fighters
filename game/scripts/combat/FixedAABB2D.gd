class_name FixedAABB2D
extends RefCounted

## Boite englobante alignee aux axes (AABB) en entiers fixes deterministes.
## Coordonnees : X horizontal (+ droite), Y vertical (+ haut, 0 = sol).

var min_x: int = 0
var max_x: int = 0
var min_y: int = 0
var max_y: int = 0


func _init(p_min_x: int = 0, p_max_x: int = 0, p_min_y: int = 0, p_max_y: int = 0) -> void:
	min_x = p_min_x
	max_x = p_max_x
	min_y = p_min_y
	max_y = p_max_y


static func from_local(origin_x: int, origin_y: int, facing: int, box_data: Dictionary) -> FixedAABB2D:
	## Construit une AABB monde a partir d'une boite locale {x, y, w, h} et du facing (+1 / -1).
	var lx: int = int(box_data.get("x", 0))
	var ly: int = int(box_data.get("y", 0))
	var lw: int = int(box_data.get("w", 0))
	var lh: int = int(box_data.get("h", 0))

	var wx_min: int
	if facing >= 0:
		wx_min = origin_x + lx
	else:
		wx_min = origin_x - (lx + lw)

	var wy_min: int = origin_y + ly
	return FixedAABB2D.new(wx_min, wx_min + lw, wy_min, wy_min + lh)


func intersects(other: FixedAABB2D) -> bool:
	if other == null:
		return false
	return min_x < other.max_x and max_x > other.min_x and min_y < other.max_y and max_y > other.min_y


func overlap_x(other: FixedAABB2D) -> int:
	if not intersects(other):
		return 0
	var left: int = min_x if min_x > other.min_x else other.min_x
	var right: int = max_x if max_x < other.max_x else other.max_x
	var diff: int = right - left
	return diff if diff > 0 else 0


func width() -> int:
	return max_x - min_x


func height() -> int:
	return max_y - min_y


func center_x() -> int:
	return (min_x + max_x) / 2


func center_y() -> int:
	return (min_y + max_y) / 2


func serialize() -> Dictionary:
	return {
		"min_x": min_x,
		"max_x": max_x,
		"min_y": min_y,
		"max_y": max_y,
	}


static func deserialize(data: Dictionary) -> FixedAABB2D:
	return FixedAABB2D.new(
		int(data.get("min_x", 0)),
		int(data.get("max_x", 0)),
		int(data.get("min_y", 0)),
		int(data.get("max_y", 0))
	)
