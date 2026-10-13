@tool
extends EditorPlugin

const HANDLE_RADIUS := 8.0
const HANDLE_HIT_RADIUS := 16.0
const MIN_SCALE_FACTOR := 0.05

var _toggle: Button
var _enabled := false
var _drag_target: Sprite2D
var _drag_start_scale := Vector2.ONE
var _drag_origin := Vector2.ZERO
var _drag_start_radius := 1.0


func _enter_tree() -> void:
	_toggle = Button.new()
	_toggle.text = "比例缩放"
	_toggle.tooltip_text = "开启后，拖动选中 Sprite2D 右下角的圆形手柄，可按统一比例缩放。"
	_toggle.toggle_mode = true
	_toggle.toggled.connect(_on_toggle_changed)
	add_control_to_container(CONTAINER_CANVAS_EDITOR_MENU, _toggle)
	set_input_event_forwarding_always_enabled()
	set_process(true)


func _exit_tree() -> void:
	if _drag_target != null and is_instance_valid(_drag_target):
		_drag_target.scale = _drag_start_scale
	if _toggle != null:
		remove_control_from_container(CONTAINER_CANVAS_EDITOR_MENU, _toggle)
		_toggle.queue_free()
	update_overlays()


func _process(_delta: float) -> void:
	if _enabled:
		update_overlays()


func _on_toggle_changed(pressed: bool) -> void:
	_enabled = pressed
	update_overlays()


func _get_selected_sprite() -> Sprite2D:
	var selected := EditorInterface.get_selection().get_selected_nodes()
	if selected.size() != 1:
		return null
	return selected[0] as Sprite2D


func _get_handle_geometry(sprite: Sprite2D) -> Dictionary:
	var canvas_transform := sprite.get_global_transform_with_canvas()
	var local_rect := sprite.get_rect()
	return {
		"origin": canvas_transform.origin,
		"handle": canvas_transform * local_rect.end,
	}


func _forward_canvas_draw_over_viewport(viewport_control: Control) -> void:
	if not _enabled:
		return
	var sprite := _drag_target if _drag_target != null else _get_selected_sprite()
	if sprite == null or not is_instance_valid(sprite):
		return
	var geometry := _get_handle_geometry(sprite)
	var origin: Vector2 = geometry["origin"]
	var handle: Vector2 = geometry["handle"]
	var handle_color := Color(0.18, 0.86, 1.0, 1.0)
	viewport_control.draw_line(origin, handle, Color(0.18, 0.86, 1.0, 0.65), 1.5)
	viewport_control.draw_circle(handle, HANDLE_RADIUS + 2.0, Color(0.02, 0.04, 0.07, 0.9))
	viewport_control.draw_circle(handle, HANDLE_RADIUS, handle_color)
	viewport_control.draw_circle(handle, 3.0, Color.WHITE)


func _forward_canvas_gui_input(event: InputEvent) -> bool:
	if not _enabled:
		return false

	if event is InputEventKey and event.pressed and not event.echo and event.keycode == KEY_ESCAPE:
		if _drag_target != null and is_instance_valid(_drag_target):
			_drag_target.scale = _drag_start_scale
		_drag_target = null
		update_overlays()
		return true

	if event is InputEventMouseButton and event.button_index == MOUSE_BUTTON_LEFT:
		if event.pressed:
			if _drag_target != null:
				return false
			var sprite := _get_selected_sprite()
			if sprite == null:
				return false
			var geometry := _get_handle_geometry(sprite)
			var handle: Vector2 = geometry["handle"]
			if event.position.distance_to(handle) > HANDLE_HIT_RADIUS:
				return false
			_drag_target = sprite
			_drag_start_scale = sprite.scale
			_drag_origin = geometry["origin"]
			_drag_start_radius = maxf(_drag_origin.distance_to(handle), 1.0)
			return true
		elif _drag_target != null:
			_commit_drag()
			return true

	if event is InputEventMouseMotion and _drag_target != null:
		if not is_instance_valid(_drag_target):
			_drag_target = null
			return true
		var current_radius := _drag_origin.distance_to(event.position)
		var factor := maxf(current_radius / _drag_start_radius, MIN_SCALE_FACTOR)
		_drag_target.scale = _drag_start_scale * factor
		update_overlays()
		return true

	return false


func _commit_drag() -> void:
	if _drag_target == null or not is_instance_valid(_drag_target):
		_drag_target = null
		return
	var target := _drag_target
	var end_scale := target.scale
	var start_scale := _drag_start_scale
	_drag_target = null
	if end_scale.is_equal_approx(start_scale):
		update_overlays()
		return
	var undo_redo := get_undo_redo()
	undo_redo.create_action("Proportional sprite scale")
	undo_redo.add_do_property(target, "scale", end_scale)
	undo_redo.add_undo_property(target, "scale", start_scale)
	undo_redo.commit_action()
	update_overlays()
