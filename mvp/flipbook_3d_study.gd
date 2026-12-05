extends Node2D

const PACK := "res://assets/flipbook/study_3d/pack"
const CHARGE_STUDY_PACK := "res://assets/flipbook/charge_study"
const CHARGE_STUDY := "charge_study"
const CHARGED_IDLE := "idle_loop_wound"
const CHARGE_AND_CLEAVE := "charge_and_cleave"
const GROUND := Vector2(810, 804)
const CHARGE_STUDY_GROUND := Vector2(1040, GROUND.y)
const PLAYER_MARK := Vector2(303, GROUND.y)
const ACTOR_SCALE := 1.25
const INK := Color("283440")
const GUIDE := Color("5c6d75")

var report: Dictionary
var charge_study: Dictionary
var pages: Dictionary[String, Texture2D]
var clip := ""
var clip_data: Dictionary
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
		if not _load_pages(PACK, report.clips[name].frames):
			get_tree().quit(1)
			return
	var charge_manifest := CHARGE_STUDY_PACK.path_join("frames.json")
	if FileAccess.file_exists(charge_manifest):
		var study: Variant = JSON.parse_string(FileAccess.get_file_as_string(charge_manifest))
		if study is Dictionary and study.get("frames") is Array and not study.frames.is_empty():
			if _load_pages(CHARGE_STUDY_PACK, study.frames):
				charge_study = study

	actor = Sprite2D.new()
	actor.name = "Actor"
	actor.centered = false
	actor.scale = Vector2.ONE * ACTOR_SCALE
	region.filter_clip = true
	actor.texture = region
	add_child(actor)
	_build_controls()
	_select_clip(report.clip_order[0])


func _load_pages(folder: String, frames: Array) -> bool:
	for frame in frames:
		var path := folder.path_join(frame.page)
		if pages.has(path):
			continue
		var texture := load(path) as Texture2D
		if texture == null:
			push_error("The 3D study atlas page could not load: " + path)
			return false
		pages[path] = texture
	return true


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
		if name == "charge" and not charge_study.is_empty():
			_add_button(row, charge_study.label, _select_clip.bind(CHARGE_STUDY))
		elif name == CHARGED_IDLE:
			_add_button(row, "蓄力接跳劈", _select_clip.bind(CHARGE_AND_CLEAVE))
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
	_open_clip(CHARGED_IDLE if name == CHARGE_AND_CLEAVE else name)


func _open_clip(name: String) -> void:
	clip = name
	clip_data = charge_study if name == CHARGE_STUDY else report.clips[name]
	frame_clock = 0.0
	frame_index = -1
	timeline.set_value_no_signal(0.0)
	timeline.max_value = clip_data.frames.size() - 1
	_show_frame(0)
	queue_redraw()


func _preview_ground() -> Vector2:
	if selected_clip == CHARGE_STUDY:
		return Vector2(charge_study.get("start_x", CHARGE_STUDY_GROUND.x), GROUND.y)
	return GROUND


func _show_frame(index: int) -> void:
	if frame_index == index:
		return
	frame_index = index
	var frame: Dictionary = clip_data.frames[index]
	var rect: Array = frame.rect
	var folder := CHARGE_STUDY_PACK if clip == CHARGE_STUDY else PACK
	region.atlas = pages[folder.path_join(frame.page)]
	region.region = Rect2(rect[0], rect[1], rect[2], rect[3])
	var offset := Vector2(float(frame.offset[0]) + float(frame.get("travel_x", 0)), frame.offset[1])
	var anchor := Vector2(report.anchor[0], report.anchor[1])
	actor.position = _preview_ground() + (offset - anchor) * ACTOR_SCALE
	timeline.set_value_no_signal(index)
	caption.text = "%s   第 %02d / %02d 帧   %d FPS" % [clip_data.label, index + 1, clip_data.frames.size(), int(report.fps)]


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
	var count: int = clip_data.frames.size()
	frame_clock += delta * float(report.fps) * speed
	if frame_clock >= count:
		if selected_clip == CHARGE_AND_CLEAVE and clip == CHARGED_IDLE:
			_open_clip("attack_cleave")
			return
		if clip_data.loop:
			frame_clock = fmod(frame_clock, count)
		else:
			var next_clip: String = clip_data.get("return_to", "")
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
			_select_clip(selected_clip)
		KEY_0:
			if not charge_study.is_empty():
				_select_clip(CHARGE_STUDY)
		_:
			var index := int(event.keycode - KEY_1)
			if index >= 0 and index < report.clip_order.size():
				_select_clip(report.clip_order[index])


func _draw() -> void:
	draw_rect(Rect2(0, 0, 1600, 960), INK)
	var target: Array = charge_study.get("player_target", [PLAYER_MARK.x, PLAYER_MARK.y - 265])
	var top := Vector2(target[0], target[1])
	var floor_left := GROUND.x - 546
	if selected_clip == CHARGE_STUDY:
		floor_left = minf(floor_left, top.x - 36)
	draw_line(Vector2(floor_left, GROUND.y), GROUND + Vector2(546, 0), GUIDE, 2)
	var ground := _preview_ground()
	draw_line(ground - Vector2(0, 12), ground + Vector2(0, 12), GUIDE, 2)
	if selected_clip == CHARGE_STUDY:
		var target_color := Color("e3b777")
		var player := Vector2(top.x, GROUND.y)
		draw_line(top, player + Vector2(0, 7), target_color, 2)
		draw_circle(top, 7, target_color, false, 2, true)
		draw_string(ThemeDB.fallback_font, player + Vector2(-20, 35), "玩家", HORIZONTAL_ALIGNMENT_LEFT, -1, 20, target_color)
	var shortcuts := "1–9 切换动作    ← → 逐帧    空格 暂停或播放    R 重播"
	if not charge_study.is_empty():
		shortcuts += "    0 冲锋试做"
	draw_string(ThemeDB.fallback_font, Vector2(30, 925),
		shortcuts,
		HORIZONTAL_ALIGNMENT_LEFT, -1, 20, Color("d3d9db"))
