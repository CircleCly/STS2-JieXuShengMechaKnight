extends Node2D

const PACK := "res://assets/flipbook/study_3d/pack"
const GROUND := Vector2(810, 804)
const ACTOR_SCALE := 1.25
const INK := Color("283440")
const GUIDE := Color("5c6d75")

var report: Dictionary
var pages: Dictionary[String, Texture2D]
var clip := ""
var selected_clip := ""
var frame_clock := 0.0
var frame_index := -1
var speed := 1.0
var playing := true
var actor: Sprite2D
var region := AtlasTexture.new()
var timeline: HSlider
var caption: Label
var play_button: Button
var return_toggle: CheckButton


func _ready() -> void:
	var parsed: Variant = JSON.parse_string(FileAccess.get_file_as_string(PACK.path_join("frames.json")))
	if not parsed is Dictionary:
		push_error("The 3D study frame manifest could not load.")
		get_tree().quit(1)
		return
	report = parsed
	for name in report.clip_order:
		for frame in report.clips[name].frames:
			var page: String = frame.page
			if not pages.has(page):
				var texture := load(PACK.path_join(page)) as Texture2D
				if texture == null:
					push_error("The 3D study atlas page could not load: " + page)
					get_tree().quit(1)
					return
				pages[page] = texture

	actor = Sprite2D.new()
	actor.name = "Actor"
	actor.centered = false
	actor.scale = Vector2.ONE * ACTOR_SCALE
	region.filter_clip = true
	actor.texture = region
	add_child(actor)
	_build_controls()
	_select_clip(report.clip_order[0])


func _build_controls() -> void:
	var layer := CanvasLayer.new()
	add_child(layer)
	var box := VBoxContainer.new()
	box.position = Vector2(30, 20)
	box.custom_minimum_size.x = 1540
	box.add_theme_constant_override("separation", 7)
	layer.add_child(box)

	var title := Label.new()
	title.text = "界徐盛 · 3D 动作预览"
	title.add_theme_font_size_override("font_size", 28)
	box.add_child(title)

	var row := HBoxContainer.new()
	row.add_theme_constant_override("separation", 10)
	box.add_child(row)
	for name in report.clip_order:
		_add_button(row, report.clips[name].label, _select_clip.bind(name))
	play_button = _add_button(row, "暂停", _toggle_pause)
	_add_button(row, "上一帧", _step_frame.bind(-1))
	_add_button(row, "下一帧", _step_frame.bind(1))
	return_toggle = CheckButton.new()
	return_toggle.text = "接回待机"
	return_toggle.focus_mode = Control.FOCUS_NONE
	row.add_child(return_toggle)

	var speed_label := Label.new()
	speed_label.text = "速度"
	row.add_child(speed_label)
	var speed_slider := HSlider.new()
	speed_slider.custom_minimum_size.x = 170
	speed_slider.min_value = 0.25
	speed_slider.max_value = 2.0
	speed_slider.step = 0.25
	speed_slider.value = speed
	speed_slider.focus_mode = Control.FOCUS_NONE
	speed_slider.value_changed.connect(func(value: float): speed = value)
	row.add_child(speed_slider)

	timeline = HSlider.new()
	timeline.step = 1
	timeline.focus_mode = Control.FOCUS_NONE
	timeline.value_changed.connect(_seek_frame)
	box.add_child(timeline)
	caption = Label.new()
	box.add_child(caption)


func _add_button(row: HBoxContainer, title: String, callback: Callable) -> Button:
	var button := Button.new()
	button.text = title
	button.focus_mode = Control.FOCUS_NONE
	button.pressed.connect(callback)
	row.add_child(button)
	return button


func _select_clip(name: String) -> void:
	selected_clip = name
	_open_clip(name)


func _open_clip(name: String) -> void:
	clip = name
	frame_clock = 0.0
	frame_index = -1
	timeline.set_value_no_signal(0.0)
	timeline.max_value = report.clips[clip].frames.size() - 1
	_show_frame(0)


func _show_frame(index: int) -> void:
	if frame_index == index:
		return
	frame_index = index
	var meta: Dictionary = report.clips[clip]
	var frame: Dictionary = meta.frames[index]
	var rect: Array = frame.rect
	region.atlas = pages[frame.page]
	region.region = Rect2(rect[0], rect[1], rect[2], rect[3])
	var offset := Vector2(frame.offset[0], frame.offset[1])
	var anchor := Vector2(report.anchor[0], report.anchor[1])
	actor.position = GROUND + (offset - anchor) * ACTOR_SCALE
	timeline.set_value_no_signal(index)
	caption.text = "%s   第 %02d / %02d 帧   %d FPS" % [meta.label, index + 1, meta.frames.size(), int(report.fps)]


func _seek_frame(index: float) -> void:
	playing = false
	play_button.text = "播放"
	frame_clock = index
	_show_frame(int(index))


func _step_frame(step: int) -> void:
	_seek_frame(clampi(frame_index + step, 0, int(timeline.max_value)))


func _toggle_pause() -> void:
	playing = not playing
	play_button.text = "暂停" if playing else "播放"


func _process(delta: float) -> void:
	if not playing or clip.is_empty():
		return
	var meta: Dictionary = report.clips[clip]
	var count: int = meta.frames.size()
	frame_clock += delta * float(report.fps) * speed
	if meta.loop:
		frame_clock = fmod(frame_clock, count)
	elif frame_clock >= count:
		var next_clip: String = meta.get("return_to", "")
		if return_toggle.button_pressed and not next_clip.is_empty():
			_open_clip(next_clip)
			return
		frame_clock = count
	_show_frame(mini(floori(frame_clock), count - 1))


func _unhandled_key_input(event: InputEvent) -> void:
	if not event is InputEventKey or not event.pressed or event.echo or clip.is_empty():
		return
	match event.keycode:
		KEY_SPACE:
			_toggle_pause()
		KEY_LEFT, KEY_RIGHT:
			_step_frame(-1 if event.keycode == KEY_LEFT else 1)
		KEY_R:
			_open_clip(selected_clip)
		_:
			var index := int(event.keycode - KEY_1)
			if index >= 0 and index < report.clip_order.size():
				_select_clip(report.clip_order[index])


func _draw() -> void:
	draw_rect(Rect2(0, 0, 1600, 960), INK)
	draw_line(GROUND - Vector2(546, 0), GROUND + Vector2(546, 0), GUIDE, 2)
	draw_line(GROUND - Vector2(0, 12), GROUND + Vector2(0, 12), GUIDE, 2)
	draw_string(ThemeDB.fallback_font, Vector2(30, 925),
		"1–9 切换动作    ← → 逐帧    空格 暂停或播放    R 重播",
		HORIZONTAL_ALIGNMENT_LEFT, -1, 20, Color("d3d9db"))
