extends Node2D

const VIEW_SIZE := Vector2(960, 720)
const GROUND_Y := 610.0
const CYCLE_CLIPS := ["charge", "attack_flame", "wind_up", "attack_cleave"]
const CYCLE_LENGTHS := [0.72, 1.25, 1.15, 1.45]
const CYCLE_TOTAL_LENGTH := 4.57
const IRON_CHAIN_CARD: Texture2D = preload("res://assets/cards/iron_chain.png")
const ANALEPTIC_CARD: Texture2D = preload("res://assets/cards/analeptic.png")
const SPEECH_BUBBLE_TEXTURE: Texture2D = preload("res://assets/ui/speech_bubble3.png")
const SPEECH_BUBBLE_LIFETIME := 1.9
const CLIP_LABELS := {
	"idle_loop": "Idle",
	"charge": "Charge",
	"attack_flame": "Flamethrower",
	"wind_up": "Windup",
	"attack_cleave": "Heavy Cleave",
	"hurt": "Hurt",
	"hurt_wound": "Hurt (Wounded)",
	"die": "Death",
}

const DEFAULTS := {
	"CharacterRoot:position": Vector2(330, GROUND_Y),
	"CharacterRoot/Torso:rotation": 0.0,
	"CharacterRoot/Torso/Head:rotation": 0.0,
	"CharacterRoot/Cape:rotation": 0.0,
	"CharacterRoot/SwordUpperArm:rotation": 0.0,
	"CharacterRoot/SwordUpperArm/SwordElbow:rotation": 0.0,
	"CharacterRoot/SwordUpperArm/SwordElbow/SwordWrist/Sword:rotation": 0.0,
	"CharacterRoot/FreeUpperArm:rotation": 0.0,
	"CharacterRoot/FreeUpperArm/FreeElbow:rotation": 0.0,
	"CharacterRoot/NearHip:rotation": 0.0,
	"CharacterRoot/NearHip/NearKnee:rotation": 0.0,
	"CharacterRoot/FarHip:rotation": 0.0,
	"CharacterRoot/FarHip/FarKnee:rotation": 0.0,
}

@onready var rig_root: Node2D = %CharacterRoot
@onready var animation_player: AnimationPlayer = %AnimationPlayer
@onready var pose_guide: Sprite2D = %ApprovedPoseGuide
@onready var rig_overlay: Node2D = %RigOverlay

var current_clip := "idle_loop"
var current_effect_time := 0.0
var cycle_running := false
var playback_paused := false
var cycle_animation: Animation
var show_joints := false
var seek_slider: HSlider
var speed_slider: HSlider
var status_label: Label
var time_label: Label
var cue_label: Label
var play_button: Button
var cycle_checkbox: CheckBox
var card_cue: Sprite2D
var speech_layer: CanvasLayer
var speech_root: Control
var speech_contents: Node2D
var speech_bubble: Sprite2D
var speech_shadow: Sprite2D
var speech_quote: RichTextLabel
var active_speech_clip := ""
var speech_active := false
var speech_elapsed := 0.0


func _ready() -> void:
	_build_animations()
	_build_ui()
	_build_card_cue()
	_build_speech_bubble()
	var startup_clip := "idle_loop"
	var startup_cycle := false
	for argument in OS.get_cmdline_user_args():
		if argument == "joints":
			show_joints = true
		if argument == "guide":
			pose_guide.modulate.a = 0.3
		if argument == "cycle":
			startup_cycle = true
		if argument.begins_with("clip=") and CLIP_LABELS.has(argument.trim_prefix("clip=")):
			startup_clip = argument.trim_prefix("clip=")
	if startup_cycle:
		_start_cycle()
	else:
		_play_clip(startup_clip)
	rig_overlay.visible = show_joints
	set_process(true)


func _process(_delta: float) -> void:
	if not is_instance_valid(animation_player):
		return
	if speech_active and not playback_paused:
		speech_elapsed += _delta * animation_player.speed_scale
	var active_animation := String(animation_player.current_animation)
	var effect_time := animation_player.current_animation_position
	if cycle_running and active_animation == "enemy_cycle":
		var segment_start := 0.0
		for i in range(CYCLE_CLIPS.size()):
			if effect_time < segment_start + CYCLE_LENGTHS[i] or i == CYCLE_CLIPS.size() - 1:
				var segment_clip: String = CYCLE_CLIPS[i]
				effect_time -= segment_start
				if current_clip != segment_clip:
					current_clip = segment_clip
					status_label.text = CLIP_LABELS[current_clip]
					_update_cue_label()
					if current_clip == "charge" or current_clip == "attack_cleave":
						_start_speech_bubble(current_clip)
				break
			segment_start += CYCLE_LENGTHS[i]
		if not cycle_checkbox.button_pressed and animation_player.current_animation_position >= CYCLE_TOTAL_LENGTH and not animation_player.is_playing():
			cycle_running = false
	var length := animation_player.current_animation_length
	if length > 0.0:
		seek_slider.max_value = length
		seek_slider.set_value_no_signal(animation_player.current_animation_position)
		time_label.text = "%.2f / %.2f s" % [animation_player.current_animation_position, length]
	play_button.text = "Pause" if animation_player.is_playing() else "Play"
	var t := effect_time
	current_effect_time = t
	_update_card_cue(t)
	_update_speech_bubble()
	queue_redraw()


func _unhandled_key_input(event: InputEvent) -> void:
	if not event is InputEventKey or not event.pressed or event.echo:
		return
	match event.keycode:
		KEY_1: _play_clip("idle_loop")
		KEY_2: _play_clip("charge")
		KEY_3: _play_clip("attack_flame")
		KEY_4: _play_clip("wind_up")
		KEY_5: _play_clip("attack_cleave")
		KEY_6: _play_clip("hurt")
		KEY_7: _play_clip("hurt_wound")
		KEY_8: _play_clip("die")
		KEY_C: _start_cycle()
		KEY_SPACE: _toggle_playback()
		KEY_R: _restart_clip()


func _build_animations() -> void:
	var library := AnimationLibrary.new()
	var clip_data := {
		"idle_loop": [1.2, true, {
			"CharacterRoot:position": [[0.0, Vector2(330, GROUND_Y)], [0.3, Vector2(330, GROUND_Y - 1.5)], [0.6, Vector2(330, GROUND_Y)], [0.9, Vector2(330, GROUND_Y + 1.5)], [1.2, Vector2(330, GROUND_Y)]],
			"CharacterRoot/Torso:rotation": [[0.0, 0.0], [0.3, -0.012], [0.6, 0.0], [0.9, 0.012], [1.2, 0.0]],
			"CharacterRoot/Torso/Head:rotation": [[0.0, 0.0], [0.3, 0.01], [0.6, 0.0], [0.9, -0.01], [1.2, 0.0]],
			"CharacterRoot/Cape:rotation": [[0.0, 0.0], [0.3, 0.025], [0.6, 0.0], [0.9, -0.025], [1.2, 0.0]],
		}],
		"charge": [0.72, false, {
			"CharacterRoot:position": [[0.0, Vector2(330, GROUND_Y)], [0.2, Vector2(330, GROUND_Y + 5)], [0.42, Vector2(285, GROUND_Y - 4)], [0.72, Vector2(300, GROUND_Y)]],
			"CharacterRoot/Torso:rotation": [[0.0, 0.0], [0.2, -0.14], [0.42, 0.13], [0.72, 0.0]],
			"CharacterRoot/Torso/Head:rotation": [[0.0, 0.0], [0.2, 0.08], [0.42, -0.04], [0.72, 0.0]],
			"CharacterRoot/SwordUpperArm:rotation": [[0.0, 0.0], [0.2, -0.58], [0.42, 0.25], [0.72, 0.0]],
			"CharacterRoot/SwordUpperArm/SwordElbow:rotation": [[0.0, 0.0], [0.2, -0.35], [0.42, 0.18], [0.72, 0.0]],
			"CharacterRoot/SwordUpperArm/SwordElbow/SwordWrist/Sword:rotation": [[0.0, 0.0], [0.18, -0.18], [0.34, -0.08], [0.48, 0.22], [0.72, 0.0]],
			"CharacterRoot/FreeUpperArm:rotation": [[0.0, 0.0], [0.2, 0.3], [0.42, -0.3], [0.72, 0.0]],
			"CharacterRoot/FreeUpperArm/FreeElbow:rotation": [[0.0, 0.0], [0.2, 0.15], [0.42, -0.2], [0.72, 0.0]],
			"CharacterRoot/NearHip:rotation": [[0.0, 0.0], [0.2, -0.12], [0.42, 0.4], [0.72, 0.0]],
			"CharacterRoot/NearHip/NearKnee:rotation": [[0.0, 0.0], [0.2, 0.15], [0.42, -0.48], [0.72, 0.0]],
			"CharacterRoot/FarHip:rotation": [[0.0, 0.0], [0.2, 0.12], [0.42, -0.35], [0.72, 0.0]],
			"CharacterRoot/FarHip/FarKnee:rotation": [[0.0, 0.0], [0.2, -0.12], [0.42, 0.42], [0.72, 0.0]],
		}],
		"attack_flame": [1.25, false, {
			"CharacterRoot/Torso:rotation": [[0.0, 0.0], [0.22, -0.1], [0.56, 0.08], [1.25, 0.0]],
			"CharacterRoot/Torso/Head:rotation": [[0.0, 0.0], [0.22, 0.04], [0.56, -0.02], [1.25, 0.0]],
			"CharacterRoot/SwordUpperArm:rotation": [[0.0, 0.0], [0.22, -0.62], [0.56, -0.72], [1.25, 0.0]],
			"CharacterRoot/SwordUpperArm/SwordElbow:rotation": [[0.0, 0.0], [0.22, -0.28], [0.56, -0.2], [1.25, 0.0]],
			"CharacterRoot/FreeUpperArm:rotation": [[0.0, 0.0], [0.22, -0.42], [0.56, -0.55], [1.25, 0.0]],
			"CharacterRoot/FreeUpperArm/FreeElbow:rotation": [[0.0, 0.0], [0.22, 0.25], [0.56, 0.22], [1.25, 0.0]],
			"CharacterRoot/Cape:rotation": [[0.0, 0.0], [0.22, 0.04], [0.56, -0.05], [1.25, 0.0]],
		}],
		"wind_up": [1.15, false, {
			"CharacterRoot:position": [[0.0, Vector2(330, GROUND_Y)], [0.25, Vector2(330, GROUND_Y + 9)], [0.62, Vector2(330, GROUND_Y + 7)], [1.15, Vector2(330, GROUND_Y)]],
			"CharacterRoot/Torso:rotation": [[0.0, 0.0], [0.25, -0.12], [0.62, -0.09], [1.15, 0.0]],
			"CharacterRoot/Torso/Head:rotation": [[0.0, 0.0], [0.25, 0.08], [0.62, 0.04], [1.15, 0.0]],
			"CharacterRoot/SwordUpperArm:rotation": [[0.0, 0.0], [0.25, -0.86], [0.62, -0.72], [1.15, 0.0]],
			"CharacterRoot/SwordUpperArm/SwordElbow:rotation": [[0.0, 0.0], [0.25, 0.56], [0.62, 0.48], [1.15, 0.0]],
			"CharacterRoot/FreeUpperArm:rotation": [[0.0, 0.0], [0.25, 0.48], [0.62, 0.42], [1.15, 0.0]],
			"CharacterRoot/FreeUpperArm/FreeElbow:rotation": [[0.0, 0.0], [0.25, -0.52], [0.62, -0.45], [1.15, 0.0]],
			"CharacterRoot/NearHip:rotation": [[0.0, 0.0], [0.25, -0.08], [0.62, -0.06], [1.15, 0.0]],
			"CharacterRoot/FarHip:rotation": [[0.0, 0.0], [0.25, 0.08], [0.62, 0.06], [1.15, 0.0]],
		}],
		"attack_cleave": [1.45, false, {
			"CharacterRoot:position": [[0.0, Vector2(330, GROUND_Y)], [0.22, Vector2(330, GROUND_Y + 4)], [0.66, Vector2(292, GROUND_Y - 4)], [0.95, Vector2(282, GROUND_Y)], [1.45, Vector2(300, GROUND_Y)]],
			"CharacterRoot/Torso:rotation": [[0.0, 0.0], [0.22, -0.34], [0.66, 0.28], [0.95, 0.18], [1.45, 0.0]],
			"CharacterRoot/Torso/Head:rotation": [[0.0, 0.0], [0.22, 0.16], [0.66, -0.12], [0.95, -0.04], [1.45, 0.0]],
			"CharacterRoot/SwordUpperArm:rotation": [[0.0, 0.0], [0.22, -1.0], [0.66, 0.72], [0.95, 0.48], [1.45, 0.0]],
			"CharacterRoot/SwordUpperArm/SwordElbow:rotation": [[0.0, 0.0], [0.22, -0.58], [0.66, 0.5], [0.95, 0.3], [1.45, 0.0]],
			"CharacterRoot/SwordUpperArm/SwordElbow/SwordWrist/Sword:rotation": [[0.0, 0.0], [0.22, -0.4], [0.66, 0.88], [0.95, 0.3], [1.45, 0.0]],
			"CharacterRoot/FreeUpperArm:rotation": [[0.0, 0.0], [0.22, 0.3], [0.66, -0.5], [0.95, -0.24], [1.45, 0.0]],
			"CharacterRoot/FreeUpperArm/FreeElbow:rotation": [[0.0, 0.0], [0.22, 0.18], [0.66, 0.32], [0.95, 0.12], [1.45, 0.0]],
			"CharacterRoot/NearHip:rotation": [[0.0, 0.0], [0.22, -0.16], [0.66, 0.36], [0.95, 0.25], [1.45, 0.0]],
			"CharacterRoot/NearHip/NearKnee:rotation": [[0.0, 0.0], [0.22, 0.18], [0.66, -0.42], [0.95, -0.3], [1.45, 0.0]],
			"CharacterRoot/FarHip:rotation": [[0.0, 0.0], [0.22, 0.16], [0.66, -0.25], [0.95, -0.18], [1.45, 0.0]],
		}],
		"hurt": [0.58, false, {
			"CharacterRoot:position": [[0.0, Vector2(330, GROUND_Y)], [0.08, Vector2(342, GROUND_Y)], [0.18, Vector2(318, GROUND_Y)], [0.58, Vector2(330, GROUND_Y)]],
			"CharacterRoot/Torso:rotation": [[0.0, 0.0], [0.1, 0.17], [0.58, 0.0]],
			"CharacterRoot/Torso/Head:rotation": [[0.0, 0.0], [0.1, -0.1], [0.58, 0.0]],
			"CharacterRoot/SwordUpperArm:rotation": [[0.0, 0.0], [0.1, 0.22], [0.58, 0.0]],
			"CharacterRoot/FreeUpperArm:rotation": [[0.0, 0.0], [0.1, 0.28], [0.58, 0.0]],
			"CharacterRoot/Cape:rotation": [[0.0, 0.0], [0.1, 0.12], [0.58, 0.0]],
		}],
		"hurt_wound": [0.68, false, {
			"CharacterRoot:position": [[0.0, Vector2(330, GROUND_Y)], [0.08, Vector2(345, GROUND_Y)], [0.2, Vector2(316, GROUND_Y)], [0.68, Vector2(330, GROUND_Y)]],
			"CharacterRoot/Torso:rotation": [[0.0, 0.0], [0.1, 0.22], [0.68, 0.0]],
			"CharacterRoot/Torso/Head:rotation": [[0.0, 0.0], [0.1, -0.14], [0.68, 0.0]],
			"CharacterRoot/SwordUpperArm:rotation": [[0.0, 0.0], [0.1, 0.34], [0.68, 0.0]],
			"CharacterRoot/FreeUpperArm:rotation": [[0.0, 0.0], [0.1, 0.4], [0.68, 0.0]],
			"CharacterRoot/Cape:rotation": [[0.0, 0.0], [0.1, 0.17], [0.68, 0.0]],
		}],
		"die": [1.35, false, {
			"CharacterRoot:position": [[0.0, Vector2(330, GROUND_Y)], [0.45, Vector2(313, GROUND_Y + 9)], [1.35, Vector2(296, GROUND_Y + 16)]],
			"CharacterRoot/Torso:rotation": [[0.0, 0.0], [0.45, -0.55], [1.35, -1.08]],
			"CharacterRoot/Torso/Head:rotation": [[0.0, 0.0], [0.45, 0.22], [1.35, 0.48]],
			"CharacterRoot/Cape:rotation": [[0.0, 0.0], [0.45, 0.4], [1.35, 0.82]],
			"CharacterRoot/SwordUpperArm:rotation": [[0.0, 0.0], [0.45, 0.55], [1.35, 0.95]],
			"CharacterRoot/SwordUpperArm/SwordElbow:rotation": [[0.0, 0.0], [0.45, -0.55], [1.35, -1.0]],
			"CharacterRoot/FreeUpperArm:rotation": [[0.0, 0.0], [0.45, 0.45], [1.35, 0.9]],
			"CharacterRoot/FreeUpperArm/FreeElbow:rotation": [[0.0, 0.0], [0.45, -0.42], [1.35, -0.85]],
			"CharacterRoot/NearHip:rotation": [[0.0, 0.0], [0.45, -0.25], [1.35, -0.42]],
			"CharacterRoot/NearHip/NearKnee:rotation": [[0.0, 0.0], [0.45, 0.35], [1.35, 0.65]],
			"CharacterRoot/FarHip:rotation": [[0.0, 0.0], [0.45, 0.2], [1.35, 0.38]],
			"CharacterRoot/FarHip/FarKnee:rotation": [[0.0, 0.0], [0.45, -0.25], [1.35, -0.5]],
		}],
	}
	for clip_name in clip_data:
		var data: Array = clip_data[clip_name]
		var clip := _make_clip(clip_name, data[0], data[1], data[2])
		library.add_animation(clip_name, clip)
	cycle_animation = _make_cycle_animation(library)
	library.add_animation("enemy_cycle", cycle_animation)
	animation_player.add_animation_library("", library)
	animation_player.root_node = NodePath("..")


func _make_cycle_animation(library: AnimationLibrary) -> Animation:
	var combined := Animation.new()
	combined.length = CYCLE_TOTAL_LENGTH
	combined.loop_mode = Animation.LOOP_LINEAR
	for property_path in DEFAULTS:
		var combined_track := combined.add_track(Animation.TYPE_VALUE)
		combined.track_set_path(combined_track, NodePath(String(property_path)))
		combined.track_set_interpolation_type(combined_track, Animation.INTERPOLATION_CUBIC)
		var offset := 0.0
		for clip_name in CYCLE_CLIPS:
			var source: Animation = library.get_animation(clip_name)
			var source_track := -1
			for track_idx in range(source.get_track_count()):
				if source.track_get_path(track_idx) == NodePath(String(property_path)):
					source_track = track_idx
					break
			if source_track >= 0:
				for key_idx in range(source.track_get_key_count(source_track)):
					var local_time := source.track_get_key_time(source_track, key_idx)
					if offset > 0.0 and is_zero_approx(local_time):
						continue
					combined.track_insert_key(combined_track, offset + local_time, source.track_get_key_value(source_track, key_idx))
			offset += source.length
	return combined


func _make_clip(_clip_name: String, length: float, should_loop: bool, overrides: Dictionary) -> Animation:
	var clip := Animation.new()
	clip.length = length
	clip.loop_mode = Animation.LOOP_LINEAR if should_loop else Animation.LOOP_NONE
	for property_path in DEFAULTS:
		var track := clip.add_track(Animation.TYPE_VALUE)
		clip.track_set_path(track, NodePath(String(property_path)))
		clip.track_set_interpolation_type(track, Animation.INTERPOLATION_CUBIC)
		var keys: Array = overrides.get(property_path, [[0.0, DEFAULTS[property_path]], [length, DEFAULTS[property_path]]])
		for key_data in keys:
			clip.track_insert_key(track, key_data[0], key_data[1])
	return clip


func _build_ui() -> void:
	var canvas := CanvasLayer.new()
	canvas.name = "PreviewControls"
	add_child(canvas)
	var panel := PanelContainer.new()
	panel.anchor_left = 0.72
	panel.anchor_right = 0.98
	panel.anchor_top = 0.035
	panel.anchor_bottom = 0.965
	panel.offset_left = 0.0
	panel.offset_right = 0.0
	panel.offset_top = 0.0
	panel.offset_bottom = 0.0
	var style := StyleBoxFlat.new()
	style.bg_color = Color("111a29")
	style.border_color = Color("35455b")
	style.set_border_width_all(1)
	style.set_corner_radius_all(8)
	style.content_margin_left = 12.0
	style.content_margin_right = 12.0
	style.content_margin_top = 12.0
	style.content_margin_bottom = 12.0
	panel.add_theme_stylebox_override("panel", style)
	canvas.add_child(panel)
	var column := VBoxContainer.new()
	column.add_theme_constant_override("separation", 7)
	panel.add_child(column)
	var title := Label.new()
	title.text = "MECHA KNIGHT MOVE SET"
	title.add_theme_color_override("font_color", Color("e7c878"))
	title.add_theme_font_size_override("font_size", 16)
	column.add_child(title)
	var sub_title := Label.new()
	sub_title.text = "Jie Xusheng / motion study"
	sub_title.add_theme_color_override("font_color", Color("b5c3d3"))
	column.add_child(sub_title)
	var cycle_caption := Label.new()
	cycle_caption.text = "冲锋第一刀  >  铁索连环  >  酒  >  一击灭之"
	cycle_caption.add_theme_color_override("font_color", Color("e4d2a4"))
	cycle_caption.add_theme_font_size_override("font_size", 11)
	cycle_caption.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	column.add_child(cycle_caption)
	var cycle_button := Button.new()
	cycle_button.text = "Play enemy 4-move cycle  [C]"
	cycle_button.pressed.connect(_start_cycle)
	column.add_child(cycle_button)
	cycle_checkbox = CheckBox.new()
	cycle_checkbox.text = "Repeat cycle"
	cycle_checkbox.button_pressed = true
	cycle_checkbox.toggled.connect(_on_cycle_loop_toggled)
	column.add_child(cycle_checkbox)
	var divider := HSeparator.new()
	column.add_child(divider)
	var clip_rows := [
		["idle_loop", "charge"],
		["attack_flame", "wind_up"],
		["attack_cleave", "hurt"],
		["hurt_wound", "die"],
	]
	for row in clip_rows:
		var buttons := HBoxContainer.new()
		buttons.add_theme_constant_override("separation", 5)
		column.add_child(buttons)
		for clip_name in row:
			var button := Button.new()
			button.text = CLIP_LABELS[clip_name]
			button.size_flags_horizontal = Control.SIZE_EXPAND_FILL
			button.pressed.connect(_play_clip.bind(clip_name))
			buttons.add_child(button)
	var current_heading := Label.new()
	current_heading.text = "SELECTED MOTION"
	current_heading.add_theme_color_override("font_color", Color("e7c878"))
	current_heading.add_theme_font_size_override("font_size", 11)
	column.add_child(current_heading)
	status_label = Label.new()
	status_label.text = "Idle"
	status_label.add_theme_font_size_override("font_size", 18)
	column.add_child(status_label)
	cue_label = Label.new()
	cue_label.add_theme_color_override("font_color", Color("e4d2a4"))
	cue_label.add_theme_font_size_override("font_size", 12)
	cue_label.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	column.add_child(cue_label)
	seek_slider = HSlider.new()
	seek_slider.min_value = 0.0
	seek_slider.max_value = 1.2
	seek_slider.step = 0.01
	seek_slider.value_changed.connect(_on_seek_changed)
	column.add_child(seek_slider)
	time_label = Label.new()
	time_label.text = "0.00 / 1.20 s"
	time_label.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	column.add_child(time_label)
	var playback_row := HBoxContainer.new()
	column.add_child(playback_row)
	play_button = Button.new()
	play_button.text = "Pause"
	play_button.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	play_button.pressed.connect(_toggle_playback)
	playback_row.add_child(play_button)
	var restart_button := Button.new()
	restart_button.text = "Restart [R]"
	restart_button.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	restart_button.pressed.connect(_restart_clip)
	playback_row.add_child(restart_button)
	var speed_label := Label.new()
	speed_label.text = "Speed"
	column.add_child(speed_label)
	speed_slider = HSlider.new()
	speed_slider.min_value = 0.25
	speed_slider.max_value = 1.5
	speed_slider.step = 0.05
	speed_slider.value = 1.0
	speed_slider.value_changed.connect(_on_speed_changed)
	column.add_child(speed_slider)
	var joint_toggle := CheckButton.new()
	joint_toggle.text = "Show rig pivots"
	joint_toggle.toggled.connect(_on_joint_toggle)
	column.add_child(joint_toggle)
	var hint := Label.new()
	hint.text = "Space: pause / resume\n1-8: select motion\nDrag timeline to inspect a pose"
	hint.add_theme_color_override("font_color", Color("aebdd0"))
	hint.add_theme_font_size_override("font_size", 11)
	hint.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	column.add_child(hint)


func _build_card_cue() -> void:
	card_cue = Sprite2D.new()
	card_cue.name = "ThreeKingdomsCardCue"
	card_cue.z_index = 22
	card_cue.scale = Vector2(0.72, 0.72)
	card_cue.visible = false
	add_child(card_cue)


func _build_speech_bubble() -> void:
	speech_layer = CanvasLayer.new()
	speech_layer.name = "CharacterDialogueLayer"
	speech_layer.layer = 2
	add_child(speech_layer)
	speech_root = Control.new()
	speech_root.name = "SpeechBubbleVfx"
	speech_root.mouse_filter = Control.MOUSE_FILTER_IGNORE
	speech_root.visible = false
	speech_layer.add_child(speech_root)
	speech_contents = Node2D.new()
	speech_contents.name = "Contents"
	speech_contents.position.x = -155.0
	speech_contents.scale = Vector2(0.7, 0.7)
	speech_root.add_child(speech_contents)
	speech_bubble = Sprite2D.new()
	speech_bubble.name = "Bubble"
	speech_bubble.position = Vector2(62.0, -47.0)
	speech_bubble.scale = Vector2(0.25, 0.25)
	speech_bubble.flip_h = true
	speech_bubble.texture = SPEECH_BUBBLE_TEXTURE
	var bubble_material := ShaderMaterial.new()
	bubble_material.shader = load("res://shaders/speech_bubble_hsv.gdshader") as Shader
	bubble_material.set_shader_parameter("h", 1.0)
	bubble_material.set_shader_parameter("s", 0.9)
	bubble_material.set_shader_parameter("v", 0.5)
	speech_bubble.material = bubble_material
	speech_contents.add_child(speech_bubble)
	speech_shadow = Sprite2D.new()
	speech_shadow.name = "Shadow"
	speech_shadow.position = Vector2(0.0, -8.0)
	speech_shadow.offset = Vector2(18.0, 18.0)
	speech_shadow.modulate = Color(0.0, 0.0, 0.0, 0.25)
	speech_shadow.show_behind_parent = true
	speech_shadow.flip_h = true
	speech_shadow.texture = SPEECH_BUBBLE_TEXTURE
	speech_bubble.add_child(speech_shadow)
	speech_quote = RichTextLabel.new()
	speech_quote.name = "Text"
	speech_quote.position = Vector2(-78.0, -131.0)
	speech_quote.size = Vector2(280.0, 130.0)
	speech_quote.bbcode_enabled = true
	speech_quote.scroll_active = false
	speech_quote.fit_content = false
	speech_quote.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	speech_quote.vertical_alignment = VERTICAL_ALIGNMENT_CENTER
	speech_quote.add_theme_color_override("default_color", Color("fff6e2"))
	speech_quote.add_theme_color_override("font_shadow_color", Color(0.0, 0.0, 0.0, 0.5))
	speech_quote.add_theme_constant_override("shadow_offset_x", 2)
	speech_quote.add_theme_constant_override("shadow_offset_y", 2)
	speech_quote.add_theme_constant_override("shadow_outline_size", 0)
	speech_quote.add_theme_constant_override("line_separation", -3)
	speech_quote.add_theme_font_size_override("normal_font_size", 24)
	speech_quote.add_theme_font_size_override("bold_font_size", 24)
	speech_quote.modulate.a = 0.9
	speech_quote.visible_ratio = 0.0
	speech_quote.custom_effects.append(load("res://speech_bubble_fly_in.gd").new())
	speech_contents.add_child(speech_quote)


func _start_speech_bubble(clip_name: String) -> void:
	active_speech_clip = clip_name
	speech_elapsed = 0.0
	speech_active = true
	speech_quote.visible_ratio = 0.0
	speech_quote.add_theme_font_size_override("normal_font_size", 20)
	if clip_name == "charge":
		speech_quote.text = "[center][fly_in offset_x=60 offset_y=40]犯大吴疆土者，盛必击而破之[/fly_in][/center]"
	else:
		speech_quote.text = "[center][fly_in offset_x=60 offset_y=40]区区数百魏军，看我一击灭之[/fly_in][/center]"
	speech_root.visible = true


func _update_speech_bubble() -> void:
	if not speech_active:
		speech_root.visible = false
		return
	if speech_elapsed >= SPEECH_BUBBLE_LIFETIME:
		speech_active = false
		speech_root.visible = false
		return
	var t := speech_elapsed
	speech_root.visible = true
	var fade_in := clampf(t / 0.4, 0.0, 1.0)
	var fade_out := sin(clampf((SPEECH_BUBBLE_LIFETIME - t) / 0.4, 0.0, 1.0) * PI * 0.5)
	speech_root.modulate.a = minf(fade_in, fade_out)
	var scale_progress := clampf(t / 0.5, 0.0, 1.0)
	var scale_ease := 1.0 - pow(2.0, -10.0 * scale_progress)
	speech_bubble.scale = Vector2.ONE * lerpf(0.25, 0.75, scale_ease)
	var rotate_progress := clampf(t / 0.3, 0.0, 1.0)
	var rotate_ease := 1.0 - cos(rotate_progress * PI * 0.5)
	speech_root.rotation_degrees = lerpf(7.0, 0.0, rotate_ease)
	speech_root.position = rig_root.to_global(Vector2(-95.0, -660.0))
	speech_contents.position = Vector2(-155.0, sin(t * 4.5) * 2.0)
	speech_quote.visible_ratio = clampf(t / 0.4, 0.0, 1.0)


func _update_cue_label() -> void:
	var cues := {
		"charge": "“犯大吴疆土者，盛必击而破之”\n持古锭刀冲向玩家",
		"attack_flame": "铁索连环",
		"wind_up": "酒 · 蓄力",
		"attack_cleave": "“区区数百魏军，看我一击灭之”",
	}
	cue_label.text = cues.get(current_clip, "")


func _update_card_cue(t: float) -> void:
	var card_duration := 0.0
	if current_clip == "attack_flame":
		card_cue.texture = IRON_CHAIN_CARD
		card_duration = 0.86
	elif current_clip == "wind_up":
		card_cue.texture = ANALEPTIC_CARD
		card_duration = 0.72
	else:
		card_cue.visible = false
		return
	if t >= card_duration:
		card_cue.visible = false
		return
	card_cue.visible = true
	var fade_in := clampf(t / 0.12, 0.0, 1.0)
	var fade_out := clampf((card_duration - t) / 0.18, 0.0, 1.0)
	var pop := sin(clampf(t / 0.16, 0.0, 1.0) * PI * 0.5)
	card_cue.modulate.a = minf(fade_in, fade_out)
	card_cue.position = Vector2(86.0 + 34.0 * pop, 360.0 - 15.0 * pop)
	card_cue.rotation = lerpf(-0.16, 0.04, pop)
	card_cue.scale = Vector2.ONE * lerpf(0.48, 0.72, pop)


func _play_clip(clip_name: String) -> void:
	cycle_running = false
	playback_paused = false
	current_clip = clip_name
	if clip_name == "charge" or clip_name == "attack_cleave":
		_start_speech_bubble(clip_name)
	else:
		active_speech_clip = ""
		speech_active = false
		speech_root.visible = false
	animation_player.play(clip_name)
	status_label.text = CLIP_LABELS.get(clip_name, clip_name)
	_update_cue_label()
	seek_slider.max_value = animation_player.current_animation_length
	seek_slider.set_value_no_signal(0.0)


func _start_cycle() -> void:
	cycle_running = true
	playback_paused = false
	cycle_animation.loop_mode = Animation.LOOP_LINEAR if cycle_checkbox.button_pressed else Animation.LOOP_NONE
	current_clip = CYCLE_CLIPS[0]
	_start_speech_bubble("charge")
	animation_player.play("enemy_cycle")
	status_label.text = CLIP_LABELS[current_clip]
	_update_cue_label()
	seek_slider.max_value = animation_player.current_animation_length
	seek_slider.set_value_no_signal(0.0)


func _on_cycle_loop_toggled(_enabled: bool) -> void:
	if cycle_running:
		cycle_animation.loop_mode = Animation.LOOP_LINEAR if cycle_checkbox.button_pressed else Animation.LOOP_NONE


func _toggle_playback() -> void:
	if animation_player.is_playing():
		animation_player.pause()
		playback_paused = true
	else:
		playback_paused = false
		animation_player.play()


func _restart_clip() -> void:
	playback_paused = false
	if cycle_running:
		_start_cycle()
	else:
		if current_clip == "charge" or current_clip == "attack_cleave":
			_start_speech_bubble(current_clip)
		animation_player.play(current_clip)
	seek_slider.set_value_no_signal(0.0)


func _on_seek_changed(value: float) -> void:
	if animation_player.current_animation == "":
		return
	animation_player.seek(value, true)


func _on_speed_changed(value: float) -> void:
	animation_player.speed_scale = value


func _on_joint_toggle(enabled: bool) -> void:
	show_joints = enabled
	rig_overlay.visible = enabled


func _draw() -> void:
	draw_rect(Rect2(Vector2.ZERO, VIEW_SIZE), Color("101827"))
	draw_rect(Rect2(Vector2(0, 0), Vector2(690, VIEW_SIZE.y)), Color("182438"))
	for x in range(0, 690, 48):
		draw_line(Vector2(x, 0), Vector2(x, VIEW_SIZE.y), Color(0.50, 0.63, 0.78, 0.035), 1.0)
	draw_line(Vector2(0, GROUND_Y), Vector2(690, GROUND_Y), Color("65778b"), 2.0)
	draw_line(Vector2(690, 0), Vector2(690, VIEW_SIZE.y), Color("35455b"), 1.0)
	draw_string(ThemeDB.fallback_font, Vector2(24, 38), "JIE XUSHENG / ANIMATION MVP", HORIZONTAL_ALIGNMENT_LEFT, -1, 16, Color("e5c77d"))
	draw_string(ThemeDB.fallback_font, Vector2(24, 61), "Mecha Knight motion study  |  facing left", HORIZONTAL_ALIGNMENT_LEFT, -1, 12, Color("aab8c9"))
	if current_clip == "attack_flame":
		var t := current_effect_time
		var progress := clampf((t - 0.08) / 0.28, 0.0, 1.0)
		var fade := clampf((0.95 - t) / 0.25, 0.0, 1.0)
		var chain_start := Vector2(0.0, 388.0)
		var chain_end := Vector2(285.0, 364.0)
		var active_end := chain_start.lerp(chain_end, progress)
		draw_line(chain_start, active_end, Color(0.95, 0.75, 0.32, 0.72 * fade), 3.0, true)
		for i in range(18):
			var f := (float(i) + 0.5) / 18.0
			if f > progress:
				break
			var center := chain_start.lerp(chain_end, f)
			center.y += sin(float(i) * 1.8) * 2.5
			draw_arc(center, 5.5, 0.0, TAU, 16, Color(1.0, 0.84, 0.48, 0.86 * fade), 2.3, true)


func _draw_rig_guides() -> void:
	var links := [
		["CharacterRoot/Torso", "CharacterRoot/Torso/Head"],
		["CharacterRoot/Torso", "CharacterRoot/SwordUpperArm"],
		["CharacterRoot/SwordUpperArm", "CharacterRoot/SwordUpperArm/SwordElbow"],
		["CharacterRoot/SwordUpperArm/SwordElbow", "CharacterRoot/SwordUpperArm/SwordElbow/SwordWrist"],
		["CharacterRoot/Torso", "CharacterRoot/FreeUpperArm"],
		["CharacterRoot/FreeUpperArm", "CharacterRoot/FreeUpperArm/FreeElbow"],
		["CharacterRoot/PelvisPivot", "CharacterRoot/NearHip"],
		["CharacterRoot/NearHip", "CharacterRoot/NearHip/NearKnee"],
		["CharacterRoot/NearHip/NearKnee", "CharacterRoot/NearHip/NearKnee/NearAnkle"],
		["CharacterRoot/PelvisPivot", "CharacterRoot/FarHip"],
		["CharacterRoot/FarHip", "CharacterRoot/FarHip/FarKnee"],
		["CharacterRoot/FarHip/FarKnee", "CharacterRoot/FarHip/FarKnee/FarAnkle"],
	]
	for pair in links:
		var a := get_node_or_null(NodePath(pair[0])) as Node2D
		var b := get_node_or_null(NodePath(pair[1])) as Node2D
		if a != null and b != null:
			draw_line(to_local(a.global_position), to_local(b.global_position), Color(0.18, 0.88, 0.83, 0.82), 2.0, true)
	for path in ["CharacterRoot/Torso", "CharacterRoot/Torso/Head", "CharacterRoot/SwordUpperArm", "CharacterRoot/SwordUpperArm/SwordElbow", "CharacterRoot/SwordUpperArm/SwordElbow/SwordWrist", "CharacterRoot/FreeUpperArm", "CharacterRoot/FreeUpperArm/FreeElbow", "CharacterRoot/PelvisPivot", "CharacterRoot/NearHip", "CharacterRoot/NearHip/NearKnee", "CharacterRoot/NearHip/NearKnee/NearAnkle", "CharacterRoot/FarHip", "CharacterRoot/FarHip/FarKnee", "CharacterRoot/FarHip/FarKnee/FarAnkle"]:
		var joint := get_node_or_null(NodePath(path)) as Node2D
		if joint != null:
			var point := to_local(joint.global_position)
			draw_circle(point, 5.0, Color("e5c77d"))
			draw_arc(point, 7.0, 0.0, TAU, 20, Color("101827"), 1.5, true)
