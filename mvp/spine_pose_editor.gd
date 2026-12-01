@tool
extends Node2D

const DATA_PATH := "res://assets/spine/xusheng/poses.json"
const CLIP_NAMES := ["charge", "attack_flame", "wind_up", "attack_cleave", "idle_loop", "hurt", "die", "hurt_wound", "idle_loop_wound"]

@export_enum("冲刺", "铁索连环", "喝酒", "跳劈", "待机", "受击", "倒地", "重创受击", "重创待机") var selected_clip := 0:
	set(value):
		if selected_clip == value: return
		selected_clip = value
		if is_inside_tree(): call_deferred("_rebuild")
@export_range(1, 12, 1) var pose_number := 1:
	set(value):
		if pose_number == value: return
		pose_number = value
		if is_inside_tree(): call_deferred("_rebuild")
@export var show_coordinate_grid := false
@export_tool_button("保存关节点并重建 Spine") var save_button := _save_and_build

var data: Dictionary
var definition: Dictionary
var texture: AtlasTexture
var handles: Dictionary = {}


func _ready() -> void:
	if not Engine.is_editor_hint():
		for arg in OS.get_cmdline_user_args():
			if arg.begins_with("clip="):
				selected_clip = CLIP_NAMES.find(arg.trim_prefix("clip="))
			if arg.begins_with("pose="):
				pose_number = arg.trim_prefix("pose=").to_int()
			if arg == "grid": show_coordinate_grid = true
		scale = Vector2.ONE * 1.40
	_rebuild()


func _rebuild() -> void:
	data = JSON.parse_string(FileAccess.get_file_as_string(DATA_PATH))
	var clip: Dictionary = data.clips[CLIP_NAMES[selected_clip]]
	pose_number = mini(pose_number, clip.frames.size())
	definition = clip.frames[pose_number-1]
	var rect: Array = definition.rect
	texture = AtlasTexture.new()
	texture.atlas = load(definition.get("reference", "res://assets/concepts/actions_v1/"+clip.sheet))
	texture.region = Rect2(rect[0], rect[1], rect[2], rect[3])
	for marker in get_children():
		if marker is Marker2D:
			remove_child(marker)
			marker.queue_free()
	handles.clear()
	var points: Dictionary = definition.points.duplicate(true)
	if definition.has("cup"): points["cup"] = definition.cup
	for key in points:
		var marker := Marker2D.new()
		marker.name = key
		marker.position = Vector2(points[key][0]-rect[0], points[key][1]-rect[1])
		add_child(marker)
		if Engine.is_editor_hint(): marker.owner = get_tree().edited_scene_root
		handles[key] = marker
	queue_redraw()


func _process(_delta: float) -> void:
	queue_redraw()


func _draw() -> void:
	if texture == null: return
	draw_texture(texture, Vector2.ZERO)
	var font := ThemeDB.fallback_font
	var rect: Array = definition.rect
	if show_coordinate_grid:
		for x in range(0, rect[2], 50):
			draw_line(Vector2(x, 0), Vector2(x, rect[3]), Color(0, 0.3, 1, .26), 1)
			for y in range(40, rect[3], 100):
				draw_string(font, Vector2(x+2, y), str(x+rect[0]), HORIZONTAL_ALIGNMENT_LEFT, -1, 10, Color("0066ff"))
		for y in range(0, rect[3], 50):
			draw_line(Vector2(0, y), Vector2(rect[2], y), Color(1, 0, .3, .26), 1)
			for x in range(0, rect[2], 150):
				draw_string(font, Vector2(x+3, y+11), str(y+rect[1]), HORIZONTAL_ALIGNMENT_LEFT, -1, 10, Color("e00066"))
	for key in handles:
		var point: Vector2 = handles[key].position
		draw_circle(point, 3, Color("ff36b1"))
		draw_string(font, point+Vector2(4, -3), key, HORIZONTAL_ALIGNMENT_LEFT, -1, 11, Color("a00080"))


func _save_and_build() -> void:
	var rect: Array = definition.rect
	for key in handles:
		var point: Vector2 = handles[key].position+Vector2(rect[0], rect[1])
		if key == "cup": definition.cup = [point.x, point.y]
		else: definition.points[key] = [point.x, point.y]
	data.clips[CLIP_NAMES[selected_clip]].frames[pose_number-1] = definition
	var file := FileAccess.open(DATA_PATH, FileAccess.WRITE)
	file.store_string(JSON.stringify(data, "\t"))
	file.close()
	var output: Array = []
	var script := ProjectSettings.globalize_path("res://../scripts/build_cutout_spine.py")
	var code := OS.execute("python", [script], output, true)
	if code == 0: print("Spine 已重建。重新运行预览场景查看结果。", output)
	else: push_error("Spine 重建失败："+str(output))
