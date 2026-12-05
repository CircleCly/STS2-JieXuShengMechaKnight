extends SpineSprite

const HALF_FRAME_WIDTH := 448.0
const MAX_FRAME_HEIGHT := 546.0

var _rest_position: Vector2
var _home_world: Vector2
var _charging := false


func _ready() -> void:
	_rest_position = position
	_home_world = global_position


func _process(_delta: float) -> void:
	var state := get_animation_state()
	var entry := state.get_current(0) if state != null else null
	if entry == null or entry.get_animation() == null or entry.get_animation().get_name() != "charge":
		if _charging:
			position = _rest_position
			_charging = false
		_rest_position = position
		_home_world = global_position
		return

	var path := get_skeleton().find_bone("charge_path")
	var target := get_skeleton().find_bone("charge_target")
	if path == null or target == null:
		return

	_charging = true
	# The game can move the parent during an attack. Offset only the Spine sprite.
	var parent_to_screen := (get_parent() as Node2D).get_global_transform_with_canvas()
	if is_zero_approx(parent_to_screen.determinant()):
		return
	var sprite_to_screen := get_global_transform_with_canvas()
	var home_x := (get_canvas_transform() * _home_world).x
	var view := get_viewport_rect()
	var margin := absf(sprite_to_screen.x.x) * HALF_FRAME_WIDTH + absf(sprite_to_screen.y.x) * MAX_FRAME_HEIGHT + 1.0
	var strike_x := minf(home_x, view.position.x + view.size.x * target.get_y() - sprite_to_screen.x.x * target.get_x())
	var progress := clampf(path.get_x(), 0.0, 1.0)
	var screen_x: float
	match roundi(path.get_y()):
		0:
			screen_x = lerpf(home_x, strike_x, progress)
		1:
			screen_x = lerpf(strike_x, view.position.x - margin, progress)
		_:
			screen_x = lerpf(home_x, view.end.x + margin, progress)
	var screen_y := (parent_to_screen * _rest_position).y
	position = parent_to_screen.affine_inverse() * Vector2(screen_x, screen_y)
