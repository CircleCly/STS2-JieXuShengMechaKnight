extends RichTextEffect

var bbcode := "fly_in"


func _process_custom_fx(char_fx: CharFXTransform) -> bool:
	var x_offset := float(char_fx.env.get("offset_x", 0.0))
	var y_offset := float(char_fx.env.get("offset_y", 0.0))
	var progress := clampf(char_fx.elapsed_time * 3.0 - float(char_fx.relative_index) * 0.015, 0.0, 1.0)
	var color := char_fx.color
	color.a *= progress
	char_fx.color = color
	var ease_out := 1.0 - pow(1.0 - progress, 2.0)
	char_fx.offset = Vector2(x_offset, y_offset) * (1.0 - ease_out)
	return true
