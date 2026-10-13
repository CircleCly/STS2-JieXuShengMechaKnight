extends Node2D
## JieXusheng combat speech bubbles: polls the sibling Visuals SpineSprite
## for charge / heavy-cleave and shows the matching line above the head.
## World-space (no CanvasLayer) so it follows the creature and the camera.
## Art + motion ported from the previewer reference_speech_bubble.gd.

const BUBBLE_TEXTURE_PATH := "res://animations/monsters/mecha_knight/ui/speech_bubble3.png"
const BUBBLE_SHADER_PATH := "res://animations/monsters/mecha_knight/ui/speech_bubble_hsv.gdshader"
const FLY_IN_SCRIPT_PATH := "res://animations/monsters/mecha_knight/speech_bubble_fly_in.gd"
const SPEECH_BUBBLE_LIFETIME := 1.9
const LINES := {
	"charge": "[center][fly_in offset_x=60 offset_y=40]犯大吴疆土者，盛必击而破之[/fly_in][/center]",
	"attack_cleave": "[center][fly_in offset_x=60 offset_y=40]区区数百魏军，看我一击灭之[/fly_in][/center]",
}

var anchor_point := Vector2.ZERO
var speech_root: Control
var speech_contents: Node2D
var speech_bubble: Sprite2D
var speech_quote: RichTextLabel
var active_speech_clip := ""
var speech_elapsed := 0.0
var speech_active := false
var _visuals: Node = null
var _last_clip := ""


func _ready() -> void:
	_build_speech_bubble()
	_visuals = get_parent().get_node_or_null("%Visuals")


func _process(delta: float) -> void:
	speech_elapsed += delta
	_poll_current_clip()
	_update_anchor()
	_update_speech_bubble()


func _poll_current_clip() -> void:
	if _visuals == null:
		return
	var state = _visuals.get_animation_state()
	if state == null:
		return
	var entry = state.get_current(0)
	if entry == null or entry.get_animation() == null:
		return
	var clip: String = entry.get_animation().get_name()
	if clip != _last_clip:
		_last_clip = clip
		show_clip(clip)


func show_clip(clip: String) -> void:
	if LINES.has(clip):
		_start_speech_bubble(clip)
	else:
		speech_active = false
		speech_root.visible = false


func _build_speech_bubble() -> void:
	var bubble_texture: Texture2D = load(BUBBLE_TEXTURE_PATH)
	speech_root = Control.new()
	speech_root.name = "SpeechBubbleVfx"
	speech_root.mouse_filter = Control.MOUSE_FILTER_IGNORE
	speech_root.visible = false
	add_child(speech_root)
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
	speech_bubble.texture = bubble_texture
	var bubble_shader = load(BUBBLE_SHADER_PATH) as Shader
	if bubble_shader != null:
		var bubble_material := ShaderMaterial.new()
		bubble_material.shader = bubble_shader
		bubble_material.set_shader_parameter("h", 1.0)
		bubble_material.set_shader_parameter("s", 0.9)
		bubble_material.set_shader_parameter("v", 0.5)
		speech_bubble.material = bubble_material
	speech_contents.add_child(speech_bubble)
	var speech_shadow := Sprite2D.new()
	speech_shadow.name = "Shadow"
	speech_shadow.position = Vector2(0.0, -8.0)
	speech_shadow.offset = Vector2(18.0, 18.0)
	speech_shadow.modulate = Color(0.0, 0.0, 0.0, 0.25)
	speech_shadow.show_behind_parent = true
	speech_shadow.flip_h = true
	speech_shadow.texture = bubble_texture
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
	var fly_in = load(FLY_IN_SCRIPT_PATH)
	if fly_in != null:
		speech_quote.custom_effects.append(fly_in.new())
	speech_contents.add_child(speech_quote)


func _start_speech_bubble(clip_name: String) -> void:
	active_speech_clip = clip_name
	speech_elapsed = 0.0
	speech_active = true
	speech_quote.visible_ratio = 0.0
	speech_quote.add_theme_font_size_override("normal_font_size", 20)
	speech_quote.text = LINES[clip_name]
	speech_root.visible = true


func _update_anchor() -> void:
	if _visuals == null:
		return
	var head = _visuals.get_skeleton().find_bone("head")
	if head == null:
		return
	anchor_point = _visuals.position + Vector2(head.get_world_x(), head.get_world_y()) * _visuals.scale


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
	speech_root.position = anchor_point + Vector2(-45.0, -10.0)
	speech_contents.position = Vector2(-155.0, sin(t * 4.5) * 2.0)
	speech_quote.visible_ratio = clampf(t / 0.4, 0.0, 1.0)
