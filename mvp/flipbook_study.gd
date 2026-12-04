extends Node2D

const SPEECH_BUBBLE_TEXTURE: Texture2D = preload("res://assets/ui/speech_bubble3.png")
@export_dir var asset_directory := "res://assets/flipbook/full_set"
var report: Dictionary
var frame_rate := 0
var sprite: SpineSprite
var entry: SpineTrackEntry
var elapsed := 0.0
var playing := true
var speed := 1.0
var clip_names: Array[String] = []
var current_clip := ""
var speech_bubble: Sprite2D
var speech_quote: Label
var speech_root: Control
var speech_elapsed := 0.0
var timeline: HSlider
var caption: Label


func _ready() -> void:
	report = JSON.parse_string(FileAccess.get_file_as_string(asset_directory.path_join("frames.json")))
	frame_rate = int(report.get("fps", 0))
	var atlas := SpineAtlasResource.new()
	atlas.load_from_atlas_file(ProjectSettings.globalize_path(asset_directory.path_join("jie_xusheng.atlas")))
	var file := SpineSkeletonFileResource.new()
	file.load_from_file(ProjectSettings.globalize_path(asset_directory.path_join("jie_xusheng.spjson")))
	var data := SpineSkeletonDataResource.new()
	data.atlas_res = atlas
	data.skeleton_file_res = file
	if not data.is_skeleton_data_loaded():
		push_error("Painted frame animation set did not load")
		get_tree().quit(1)
		return
	sprite = SpineSprite.new()
	sprite.skeleton_data_res = data
	sprite.update_mode = SpineConstant.UpdateMode_Manual
	sprite.position = Vector2(810, 805)
	sprite.scale = Vector2.ONE * 1.3
	add_child(sprite)
	_build_speech_bubble()
	for clip in report.clips:
		clip_names.append(clip)
	_build_controls()
	if clip_names.is_empty():
		push_error("No painted frame clips have been generated yet")
		get_tree().quit(1)
		return
	_play_clip(clip_names[0])
	for arg in OS.get_cmdline_user_args():
		if arg.begins_with("clip=") and clip_names.has(arg.trim_prefix("clip=")):
			_play_clip(arg.trim_prefix("clip="))
		if arg.begins_with("time="):
			playing = false
			_seek(arg.trim_prefix("time=").to_float())
		if arg.begins_with("snapshot="):
			await get_tree().process_frame
			await RenderingServer.frame_post_draw
			get_viewport().get_texture().get_image().save_png(arg.trim_prefix("snapshot="))
			get_tree().quit()
	if "audit" in OS.get_cmdline_user_args():
		_audit()


func _build_controls() -> void:
	var layer := CanvasLayer.new()
	add_child(layer)
	var box := VBoxContainer.new()
	box.position = Vector2(30, 20)
	box.custom_minimum_size.x = 1530
	layer.add_child(box)
	var title := Label.new()
	title.text = "界徐盛 · 整帧原画动作预览"
	if frame_rate > 0:
		title.text = "界徐盛 · %d FPS 逐帧预览" % frame_rate
	title.add_theme_font_size_override("font_size", 28)
	box.add_child(title)
	var buttons := HFlowContainer.new()
	buttons.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	box.add_child(buttons)
	for clip in clip_names:
		var button := Button.new()
		button.text = str(report.clips[clip].label)
		button.pressed.connect(_play_clip.bind(clip))
		buttons.add_child(button)
	var row := HBoxContainer.new()
	box.add_child(row)
	var play := Button.new()
	play.text = "暂停 / 播放"
	play.pressed.connect(func(): playing = not playing)
	row.add_child(play)
	if frame_rate > 0:
		var previous := Button.new()
		previous.text = "上一帧"
		previous.pressed.connect(_step_frame.bind(-1))
		row.add_child(previous)
		var next := Button.new()
		next.text = "下一帧"
		next.pressed.connect(_step_frame.bind(1))
		row.add_child(next)
	var speed_label := Label.new()
	speed_label.text = "速度"
	row.add_child(speed_label)
	var speed_slider := HSlider.new()
	speed_slider.custom_minimum_size.x = 180
	speed_slider.min_value = 0.25
	speed_slider.max_value = 2.0
	speed_slider.step = 0.25
	speed_slider.value = 1.0
	speed_slider.value_changed.connect(func(value: float): speed = value)
	row.add_child(speed_slider)
	timeline = HSlider.new()
	timeline.step = 0.001
	timeline.value_changed.connect(func(value: float): playing = false; _seek(value))
	box.add_child(timeline)
	caption = Label.new()
	box.add_child(caption)


func _build_speech_bubble() -> void:
	var layer := CanvasLayer.new()
	layer.layer = 2
	add_child(layer)
	speech_root = Control.new()
	speech_root.mouse_filter = Control.MOUSE_FILTER_IGNORE
	speech_root.visible = false
	layer.add_child(speech_root)
	var contents := Node2D.new()
	contents.position.x = -155.0
	contents.scale = Vector2.ONE * 0.7
	speech_root.add_child(contents)
	speech_bubble = Sprite2D.new()
	speech_bubble.position = Vector2(62.0, -47.0)
	speech_bubble.scale = Vector2.ONE * 0.75
	speech_bubble.flip_h = true
	speech_bubble.texture = SPEECH_BUBBLE_TEXTURE
	contents.add_child(speech_bubble)
	speech_quote = Label.new()
	speech_quote.position = Vector2(-78.0, -131.0)
	speech_quote.size = Vector2(280.0, 130.0)
	speech_quote.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	speech_quote.vertical_alignment = VERTICAL_ALIGNMENT_CENTER
	speech_quote.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	speech_quote.add_theme_color_override("font_color", Color("fff6e2"))
	speech_quote.add_theme_color_override("font_shadow_color", Color(0, 0, 0, 0.7))
	speech_quote.add_theme_constant_override("shadow_offset_x", 2)
	speech_quote.add_theme_constant_override("shadow_offset_y", 2)
	speech_quote.add_theme_font_size_override("font_size", 22)
	contents.add_child(speech_quote)


func _play_clip(clip: String) -> void:
	current_clip = clip
	elapsed = 0.0
	var meta: Dictionary = report.clips[clip]
	timeline.max_value = float(meta.duration)
	entry = sprite.get_animation_state().set_animation(clip, bool(meta.loop), 0)
	var quote := ""
	if clip == "charge":
		quote = "犯大吴疆土者，盛必击而破之"
	elif clip == "attack_cleave":
		quote = "区区数百魏军，看我一击灭之"
	speech_root.visible = not quote.is_empty()
	speech_elapsed = 0.0
	if not quote.is_empty():
		speech_quote.text = quote
		var bubble_x := -155.0 if clip == "charge" else -70.0
		speech_root.position = sprite.to_global(Vector2(bubble_x, -360.0))
		speech_root.modulate.a = 0.0
		speech_bubble.scale = Vector2.ONE * 0.25
	_seek(0.0)


func _seek(time: float) -> void:
	if entry == null:
		return
	var duration := float(report.clips[current_clip].duration)
	elapsed = clampf(time, 0.0, duration)
	entry.set_track_time(elapsed)
	sprite.update_skeleton(0)
	timeline.set_value_no_signal(elapsed)
	var frames: Array = report.clips[current_clip].frames
	var frame_index := 0
	for i in range(frames.size()):
		if elapsed >= float(frames[i].time):
			frame_index = i
	var frame_description := "完整原画切换，无骨骼变形"
	if frame_rate > 0:
		frame_description = "%d FPS · 固定脚底锚点" % frame_rate
	caption.text = "%s   第 %02d / %02d 帧   %.2f / %.2f 秒   %s" % [
		str(report.clips[current_clip].label), frame_index + 1, frames.size(), elapsed, duration, frame_description]


func _step_frame(offset: int) -> void:
	playing = false
	var last: int = report.clips[current_clip].frames.size() - 1
	var index := mini(floori(elapsed * frame_rate + 0.0001), last)
	var target := clampi(index + offset, 0, last)
	_seek((target + 0.01) / frame_rate)


func _process(delta: float) -> void:
	if playing and entry != null:
		var duration := float(report.clips[current_clip].duration)
		if bool(report.clips[current_clip].loop):
			_seek(fmod(elapsed + delta * speed, duration))
		else:
			_seek(minf(elapsed + delta * speed, duration))
	if speech_root.visible:
		speech_elapsed += delta
		var fade := clampf(speech_elapsed / 0.35, 0.0, 1.0) * clampf((1.9 - speech_elapsed) / 0.35, 0.0, 1.0)
		speech_root.modulate.a = fade
		speech_bubble.scale = Vector2.ONE * lerpf(0.25, 0.75, 1.0 - exp(-speech_elapsed * 8.0))
		if speech_elapsed >= 1.9:
			speech_root.visible = false
	queue_redraw()


func _draw() -> void:
	draw_rect(Rect2(0, 0, 1600, 960), Color("18212c"))
	draw_line(Vector2(250, 805), Vector2(1350, 805), Color("526372"), 2)
	if frame_rate > 0:
		draw_line(Vector2(810, 791), Vector2(810, 819), Color("526372"), 2)
	var footer := "研究预览：逐张切换完整角色原画；动画帧尚未接入游戏战斗。"
	if frame_rate > 0:
		footer = "方向键逐帧。空格暂停。短竖线标出脚底锚点。"
	draw_string(ThemeDB.fallback_font, Vector2(35, 930),
		footer, HORIZONTAL_ALIGNMENT_LEFT, -1, 19, Color("c5cbd1"))


func _unhandled_key_input(event: InputEvent) -> void:
	if not event is InputEventKey or not event.pressed or event.echo:
		return
	if event.keycode == KEY_SPACE:
		playing = not playing
	elif frame_rate > 0 and event.keycode in [KEY_LEFT, KEY_RIGHT]:
		_step_frame(-1 if event.keycode == KEY_LEFT else 1)
	elif event.keycode >= KEY_1 and event.keycode <= KEY_9:
		var index := int(event.keycode - KEY_1)
		if index < clip_names.size():
			_play_clip(clip_names[index])
	elif event.keycode == KEY_R:
		_play_clip(current_clip)


func _audit() -> void:
	for clip in clip_names:
		_play_clip(clip)
		var frames: Array = report.clips[clip].frames
		for frame in frames:
			var seek_time := float(frame.time)
			if frame_rate > 0:
				seek_time += 0.25 / frame_rate
			_seek(seek_time)
			var attachment = sprite.get_skeleton().find_slot("actor").get_attachment()
			if attachment == null or attachment.get_attachment_name() != str(frame.attachment):
				push_error("Frame switch failed for %s at %s" % [clip, frame.attachment])
				get_tree().quit(1)
				return
	if frame_rate > 0:
		print("FLIPBOOK_60FPS_OK: %d clips, %d frames at %d FPS" % [clip_names.size(), int(report.total_frames), frame_rate])
	else:
		print("FLIPBOOK_SET_OK: %d clips, %d complete drawings; zero bone/deform tracks" % [clip_names.size(), int(report.total_drawings)])
	get_tree().quit()
