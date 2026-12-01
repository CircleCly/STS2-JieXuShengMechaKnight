extends Node2D

const DIRECTORY := "res://assets/spine/xusheng/"
const CLIPS := ["charge", "attack_flame", "wind_up", "attack_cleave", "idle_loop", "hurt", "die", "hurt_wound", "idle_loop_wound"]
const CLIP_LABELS := ["冲刺", "铁索连环", "喝酒", "跳劈", "待机", "受击", "阵亡", "重创受击", "重创待机"]
const BONE_POINTS := {
	"pelvis": "pelvis", "chest": "neck", "head": "head",
	"weapon_upper_arm": "ws", "weapon_forearm": "we", "weapon_hand": "ww",
	"free_upper_arm": "fs", "free_forearm": "fe", "free_hand": "fw",
	"leading_thigh": "lh", "leading_shin": "lk", "leading_foot": "la",
	"rear_thigh": "rh", "rear_shin": "rk", "rear_foot": "ra",
	"weapon": "grip", "cape": "neck", "scarf": "head",
	"weapon_palm": "grip", "hip_armor": "pelvis", "cup": "cup"
}
const ZOOM := 0.86
const REF_ORIGIN := Vector2(430, 800)
const SPINE_ORIGIN := Vector2(1240, 800)

var poses: Dictionary
var sprite: SpineSprite
var reference: Sprite2D
var overlay: Sprite2D
var entry: SpineTrackEntry
var clip_name := "charge"
var elapsed := 0.0
var playing := true
var repeat := false
var show_bones := false
var simulate_lunge := true
var show_speech := true
var lunge_box: CheckBox
var reference_textures := {}
var scrubber: HSlider
var status: Label
var pose_buttons: HBoxContainer
var play_button: Button
var joint_overlay: Node2D
var speech: Node2D


func _ready() -> void:
	poses = JSON.parse_string(FileAccess.get_file_as_string(DIRECTORY + "poses.json"))
	var atlas := SpineAtlasResource.new()
	atlas.load_from_atlas_file(ProjectSettings.globalize_path(DIRECTORY + "xusheng.atlas"))
	var file := SpineSkeletonFileResource.new()
	var load_error := file.load_from_file(ProjectSettings.globalize_path(DIRECTORY + "xusheng.spjson"))
	if load_error != OK:
		push_error("Spine skeleton could not be loaded: %d" % load_error)
		get_tree().quit(1)
		return
	var data := SpineSkeletonDataResource.new()
	data.atlas_res = atlas
	data.skeleton_file_res = file
	if not data.is_skeleton_data_loaded():
		push_error("Spine runtime rejected the generated skeleton.")
		get_tree().quit(1)
		return
	sprite = SpineSprite.new()
	sprite.name = "JieXushengSpine"
	sprite.skeleton_data_res = data
	sprite.update_mode = SpineConstant.UpdateMode_Manual
	sprite.position = SPINE_ORIGIN
	sprite.scale = Vector2.ONE * ZOOM
	add_child(sprite)
	reference = Sprite2D.new()
	reference.centered = false
	add_child(reference)
	overlay = Sprite2D.new()
	overlay.centered = false
	overlay.modulate.a = 0.25
	overlay.visible = false
	add_child(overlay)
	joint_overlay = Node2D.new()
	add_child(joint_overlay)
	joint_overlay.draw.connect(_draw_joint_overlay)
	speech = Node2D.new()
	speech.set_script(load("res://reference_speech_bubble.gd"))
	add_child(speech)
	_build_controls()
	var start_clip := "charge"
	var fixed_time := -1.0
	for arg in OS.get_cmdline_user_args():
		if arg == "bones":
			show_bones = true
		if arg == "no-lunge":
			simulate_lunge = false
			lunge_box.set_pressed_no_signal(false)
		if arg == "no-speech":
			show_speech = false
			speech.hide()
		if arg.begins_with("clip="):
			start_clip = arg.trim_prefix("clip=")
		if arg.begins_with("time="):
			fixed_time = arg.trim_prefix("time=").to_float()
	_play(start_clip)
	if fixed_time >= 0.0:
		playing = false
		_seek(fixed_time)
	if "audit" in OS.get_cmdline_user_args():
		_audit_key_poses()


func _build_controls() -> void:
	var layer := CanvasLayer.new()
	add_child(layer)
	var column := VBoxContainer.new()
	column.position = Vector2(28, 18)
	column.size = Vector2(1540, 140)
	layer.add_child(column)
	var title := Label.new()
	title.text = "界徐盛 · Spine 4.2 动作对照"
	title.add_theme_font_size_override("font_size", 25)
	column.add_child(title)
	var row := HBoxContainer.new()
	column.add_child(row)
	for i in range(CLIPS.size()):
		var button := Button.new()
		button.text = CLIP_LABELS[i]
		button.pressed.connect(_play.bind(CLIPS[i]))
		row.add_child(button)
	play_button = Button.new()
	play_button.text = "暂停 / 播放"
	play_button.pressed.connect(func(): playing = not playing)
	row.add_child(play_button)
	var loop_box := CheckBox.new()
	loop_box.text = "重复"
	loop_box.toggled.connect(func(value: bool): repeat = value)
	row.add_child(loop_box)
	var bones_box := CheckBox.new()
	bones_box.text = "显示关节"
	bones_box.toggled.connect(func(value: bool): show_bones = value)
	row.add_child(bones_box)
	var overlay_box := CheckBox.new()
	overlay_box.text = "叠加原图"
	overlay_box.toggled.connect(func(value: bool): overlay.visible = value)
	row.add_child(overlay_box)
	lunge_box = CheckBox.new()
	lunge_box.text = "模拟游戏位移"
	lunge_box.button_pressed = true
	lunge_box.tooltip_text = "原版位移由父节点代码做 tween，Spine 本体保持原地；此开关在预览器里模拟那一层"
	lunge_box.toggled.connect(func(value: bool): simulate_lunge = value; _seek(elapsed))
	row.add_child(lunge_box)
	pose_buttons = HBoxContainer.new()
	column.add_child(pose_buttons)
	scrubber = HSlider.new()
	scrubber.step = 0.001
	scrubber.value_changed.connect(func(value: float): playing = false; _seek(value))
	column.add_child(scrubber)
	status = Label.new()
	column.add_child(status)


func _play(clip: String) -> void:
	if not poses.clips.has(clip):
		return
	clip_name = clip
	playing = true
	elapsed = 0.0
	sprite.get_animation_state().clear_tracks()
	sprite.get_skeleton().set_to_setup_pose()
	entry = sprite.get_animation_state().set_animation(clip_name, false, 0)
	if show_speech:
		speech.show_clip(clip_name)
	scrubber.max_value = poses.clips[clip].duration
	for child in pose_buttons.get_children():
		pose_buttons.remove_child(child)
		child.queue_free()
	var frames: Array = poses.clips[clip].frames
	for i in range(frames.size()):
		var button := Button.new()
		button.text = "关键姿势 %02d" % (i+1)
		button.pressed.connect(_seek_pose.bind(float(frames[i].time)))
		pose_buttons.add_child(button)
	_seek(0.0)


func _process(delta: float) -> void:
	if entry == null:
		return
	var head = sprite.get_skeleton().find_bone("head")
	speech.anchor_point = _spine_root() + Vector2(head.get_world_x(), head.get_world_y()) * ZOOM
	if playing:
		elapsed += delta
		var duration: float = poses.clips[clip_name].duration
		if elapsed > duration:
			if repeat:
				elapsed = 0.0
			else:
				elapsed = duration
				playing = false
		_seek(elapsed)
	queue_redraw()
	joint_overlay.queue_redraw()


func _seek_pose(time: float) -> void:
	playing = false
	_seek(time)


func _seek(time: float) -> void:
	elapsed = time
	speech.speech_elapsed = time
	entry.set_track_time(time)
	sprite.update_skeleton(0.0)
	sprite.position = _spine_root()
	scrubber.set_value_no_signal(time)
	_update_reference()


func _smooth01(f: float) -> float:
	f = clampf(f, 0.0, 1.0)
	return f * f * (3.0 - 2.0 * f)


# 原版游戏里敌人向玩家位移不是 Spine 根骨骼的位移，而是父节点
#（如 NCreatureVisuals 所在 Node2D）由战斗代码做的位置 tween。
# Spine 动画本身保持原地（只有骨骼内的小幅重心起伏）。
# 这里用 _game_offset 单独模拟那一层，便于对照：
# 关闭“模拟游戏位移”即回到 Spine 本体原地播放。
func _game_offset_px() -> Vector2:
	if not simulate_lunge:
		return Vector2.ZERO
	if clip_name == "charge":
		if elapsed < 0.48:
			return Vector2(-380.0 * _smooth01(elapsed / 0.48), 0)
		if elapsed < 0.56:
			return Vector2(-380.0, 0)
		return Vector2(-380.0 * (1.0 - _smooth01((elapsed - 0.56) / 0.52)), 0)
	if clip_name == "attack_cleave":
		if elapsed < 0.52:
			return Vector2(-120.0 * _smooth01(elapsed / 0.52), 0)
		if elapsed < 0.77:
			return Vector2(-120.0 + 80.0 * _smooth01((elapsed - 0.52) / 0.25), 0)
		if elapsed < 1.40:
			return Vector2(-40.0 * (1.0 - _smooth01((elapsed - 0.77) / 0.63)), 0)
		return Vector2.ZERO
	return Vector2.ZERO


func _spine_root() -> Vector2:
	return SPINE_ORIGIN + _game_offset_px()


func _update_reference() -> void:
	var clip: Dictionary = poses.clips[clip_name]
	var frames: Array = clip.frames
	var index := 0
	for i in range(frames.size()):
		if absf(float(frames[i].time) - elapsed) < absf(float(frames[index].time) - elapsed):
			index = i
	var frame: Dictionary = frames[index]
	var rect: Array = frame.rect
	var texture := AtlasTexture.new()
	var path := String(frame.get("reference", "res://assets/concepts/actions_v1/" + clip.sheet))
	if not reference_textures.has(path):
		reference_textures[path] = load(path)
	texture.atlas = reference_textures[path]
	texture.region = Rect2(rect[0], rect[1], rect[2], rect[3])
	reference.texture = texture
	overlay.texture = texture
	var scale_factor: float = frame.get("scale", clip.scale) * ZOOM
	var offset := Vector2(float(rect[0]) - float(frame.points.pelvis[0]), float(rect[1]) - float(frame.ground)) * scale_factor
	offset.x += float(frame.get("motion", 0.0)) * ZOOM
	reference.position = REF_ORIGIN + offset
	reference.scale = Vector2.ONE * scale_factor
	overlay.position = _spine_root() + offset
	overlay.scale = reference.scale
	status.text = "%s    %.3f / %.2f 秒    原图显示最近的关键姿势 %02d；点击姿势按钮可准确叠图比对" % [clip.label, elapsed, clip.duration, index+1]


func _draw() -> void:
	draw_rect(Rect2(0, 0, 1600, 960), Color("18212c"))
	draw_line(Vector2(800, 155), Vector2(800, 830), Color("556575"), 2)
	for origin in [REF_ORIGIN, SPINE_ORIGIN]:
		draw_line(Vector2(origin.x-390, origin.y), Vector2(origin.x+370, origin.y), Color("748596"), 2)
	var spine_root := _spine_root()
	draw_line(Vector2(spine_root.x-390, spine_root.y), Vector2(spine_root.x+370, spine_root.y), Color("e5c77d"), 1)
	var font := ThemeDB.fallback_font
	var reference_title := "FLIPBOOK STUDY / 动作参考" if poses.clips[clip_name].frames[0].has("reference") else "CONCEPT / 原始概念图"
	draw_string(font, Vector2(35, 190), reference_title, HORIZONTAL_ALIGNMENT_LEFT, -1, 22, Color("c5cfda"))
	draw_string(font, Vector2(840, 190), "SPINE / 加权网格骨骼动画", HORIZONTAL_ALIGNMENT_LEFT, -1, 22, Color("e5c77d"))
	if show_bones and sprite != null:
		for bone_name in BONE_POINTS:
			var bone = sprite.get_skeleton().find_bone(bone_name)
			var point := spine_root + Vector2(bone.get_world_x(), bone.get_world_y()) * ZOOM
			draw_circle(point, 4, Color("42efe0"))
			draw_string(font, point+Vector2(5, -5), BONE_POINTS[bone_name], HORIZONTAL_ALIGNMENT_LEFT, -1, 12, Color("42efe0"))
			var reference_point := point - spine_root + REF_ORIGIN
			draw_circle(reference_point, 4, Color("ff70c0"))
			draw_string(font, reference_point+Vector2(5, -5), BONE_POINTS[bone_name], HORIZONTAL_ALIGNMENT_LEFT, -1, 12, Color("ff70c0"))


func _draw_joint_overlay() -> void:
	if not show_bones:
		return
	var font := ThemeDB.fallback_font
	var spine_root := _spine_root()
	for bone_name in BONE_POINTS:
		var bone = sprite.get_skeleton().find_bone(bone_name)
		var point := spine_root + Vector2(bone.get_world_x(), bone.get_world_y()) * ZOOM
		for marker_position in [point, point - spine_root + REF_ORIGIN]:
			joint_overlay.draw_circle(marker_position, 4, Color("ff70c0"))
			joint_overlay.draw_string(font, marker_position+Vector2(5, -5), BONE_POINTS[bone_name], HORIZONTAL_ALIGNMENT_LEFT, -1, 14, Color("ff70c0"))


func _audit_key_poses() -> void:
	var results: Array = []
	var max_error := 0.0
	for clip in CLIPS:
		_play(clip)
		var definition: Dictionary = poses.clips[clip]
		for i in range(definition.frames.size()):
			var frame: Dictionary = definition.frames[i]
			pose_buttons.get_child(i).pressed.emit()
			if absf(elapsed-float(frame.time)) > 0.00001:
				push_error("Key-pose button selected an incorrect timestamp.")
				get_tree().quit(1)
				return
			var largest := 0.0
			var details: Dictionary = {}
			for bone_name in BONE_POINTS:
				if definition.get("fixed_legs", false) and bone_name in ["leading_shin", "rear_shin", "leading_foot", "rear_foot"]:
					continue
				if definition.has("support_grip_at") and float(frame.time) > float(definition.support_grip_at) and bone_name == "free_hand":
					continue
				var raw: Array = frame.get("cup", frame.points.fw) if bone_name == "cup" else frame.points[BONE_POINTS[bone_name]]
				if bone_name == "weapon_palm":
					raw = frame.points.get("palm", raw)
				var scale_factor := float(frame.get("scale", definition.scale))
				var expected := Vector2((float(raw[0])-float(frame.points.pelvis[0]))*scale_factor+float(frame.get("motion", 0)), (float(frame.ground)-float(raw[1]))*scale_factor)
				var bone = sprite.get_skeleton().find_bone(bone_name)
				var actual := Vector2(bone.get_world_x(), -bone.get_world_y())
				details[bone_name] = {"expected": [expected.x, expected.y], "actual": [actual.x, actual.y]}
				largest = maxf(largest, expected.distance_to(actual))
			if definition.get("fixed_legs", false):
				for side in ["l", "r"]:
					var prefix := "leading" if side == "l" else "rear"
					var lengths: Array = poses.leg_lengths[side]
					var hip := _world_bone(prefix + "_thigh")
					var knee := _world_bone(prefix + "_shin")
					var ankle := _world_bone(prefix + "_foot")
					var actual_lengths := [hip.distance_to(knee), knee.distance_to(ankle)]
					details[prefix + "_leg_lengths"] = {"expected": lengths, "actual": actual_lengths}
					for j in range(2):
						largest = maxf(largest, absf(float(lengths[j])-float(actual_lengths[j])))
			max_error = maxf(max_error, largest)
			results.append({"clip": clip, "pose": i+1, "max_joint_error_px": largest, "joints": details})
	var report := {"runtime": "Spine 4.2", "poses": results, "max_joint_error_px": max_error}
	var file := FileAccess.open(DIRECTORY+"runtime_audit.json", FileAccess.WRITE)
	file.store_string(JSON.stringify(report, "\t"))
	print("SPINE KEY-POSE AUDIT: ", JSON.stringify(report))
	get_tree().quit(0 if max_error < 0.02 else 1)


func _world_bone(bone_name: String) -> Vector2:
	var bone = sprite.get_skeleton().find_bone(bone_name)
	return Vector2(bone.get_world_x(), bone.get_world_y())
