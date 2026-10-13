extends Node2D

const VIEW_SIZE := Vector2(960, 720)
const GROUND_Y := 610.0

@onready var rig_root: Node2D = %CharacterRoot
@onready var torso_bone: Node2D = %Torso
@onready var head_bone: Node2D = %Head
@onready var cape_bone: Node2D = %Cape
@onready var sword_arm_bone: Node2D = %SwordUpperArm
@onready var sword_elbow_bone: Node2D = %SwordElbow
@onready var sword_bone: Node2D = %Sword
@onready var free_arm_bone: Node2D = %FreeUpperArm
@onready var free_elbow_bone: Node2D = %FreeElbow
@onready var guide_sprite: Sprite2D = %ConceptGuide
@onready var approved_pose_guide: Sprite2D = %ApprovedPoseGuide
var mode := "idle"
var idle_clock := 0.0
var base_root_y := GROUND_Y


func _ready() -> void:
	set_process(true)


func _process(delta: float) -> void:
	if mode == "idle":
		idle_clock += delta
		rig_root.position.y = base_root_y + sin(idle_clock * 2.4) * 2.0
		torso_bone.rotation = sin(idle_clock * 1.7) * 0.012
		head_bone.rotation = sin(idle_clock * 1.9 + 0.7) * 0.018
		free_arm_bone.rotation = sin(idle_clock * 2.0) * 0.018
		cape_bone.rotation = sin(idle_clock * 1.4) * 0.012
	queue_redraw()


func _unhandled_key_input(event: InputEvent) -> void:
	if not event is InputEventKey or not event.pressed or event.echo:
		return
	match event.keycode:
		KEY_1:
			play_idle()
		KEY_2, KEY_SPACE:
			play_attack()
		KEY_3:
			play_hurt()
		KEY_G:
			guide_sprite.modulate.a = 0.2 if guide_sprite.modulate.a == 0.0 else 0.0
		KEY_H:
			approved_pose_guide.modulate.a = 0.24 if approved_pose_guide.modulate.a == 0.0 else 0.0


func play_idle() -> void:
	mode = "idle"
	_reset_pose()


func play_attack() -> void:
	_reset_pose()
	mode = "attack"
	var tween := create_tween()
	tween.set_trans(Tween.TRANS_CUBIC).set_ease(Tween.EASE_OUT)
	tween.tween_property(sword_arm_bone, "rotation", -0.30, 0.20)
	tween.parallel().tween_property(sword_elbow_bone, "rotation", -0.48, 0.20)
	tween.parallel().tween_property(torso_bone, "rotation", -0.08, 0.20)
	tween.tween_property(sword_arm_bone, "rotation", 0.48, 0.11)
	tween.parallel().tween_property(sword_elbow_bone, "rotation", 0.22, 0.11)
	tween.parallel().tween_property(sword_bone, "rotation", -0.32, 0.11)
	tween.parallel().tween_property(torso_bone, "rotation", 0.10, 0.11)
	tween.tween_property(sword_arm_bone, "rotation", 0.0, 0.25)
	tween.parallel().tween_property(sword_elbow_bone, "rotation", 0.0, 0.25)
	tween.parallel().tween_property(sword_bone, "rotation", 0.0, 0.25)
	tween.parallel().tween_property(torso_bone, "rotation", 0.0, 0.25)
	tween.tween_callback(play_idle)


func play_hurt() -> void:
	_reset_pose()
	mode = "hurt"
	var tween := create_tween()
	tween.set_trans(Tween.TRANS_SINE)
	tween.tween_property(rig_root, "position:x", 350.0, 0.045)
	tween.tween_property(rig_root, "position:x", 310.0, 0.045)
	tween.tween_property(rig_root, "position:x", 338.0, 0.045)
	tween.tween_property(rig_root, "position:x", 330.0, 0.08)
	tween.parallel().tween_property(torso_bone, "rotation", 0.14, 0.12)
	tween.tween_property(torso_bone, "rotation", 0.0, 0.20)
	tween.tween_callback(play_idle)


func _reset_pose() -> void:
	for tween in get_tree().get_processed_tweens():
		tween.kill()
	rig_root.position = Vector2(330, base_root_y)
	torso_bone.rotation = 0.0
	head_bone.rotation = 0.0
	sword_arm_bone.rotation = 0.0
	sword_elbow_bone.rotation = 0.0
	sword_bone.rotation = 0.0
	free_arm_bone.rotation = 0.0
	free_elbow_bone.rotation = 0.0
	cape_bone.rotation = 0.0


func _draw() -> void:
	draw_rect(Rect2(Vector2.ZERO, VIEW_SIZE), Color("101827"))
	draw_rect(Rect2(Vector2(0, 0), Vector2(690, VIEW_SIZE.y)), Color("182438"))
	for x in range(0, 690, 48):
		draw_line(Vector2(x, 0), Vector2(x, VIEW_SIZE.y), Color(0.50, 0.63, 0.78, 0.035), 1.0)
	draw_line(Vector2(0, GROUND_Y), Vector2(690, GROUND_Y), Color("65778b"), 2.0)
	draw_rect(Rect2(Vector2(690, 0), Vector2(270, VIEW_SIZE.y)), Color("0b111c"))
	var font := ThemeDB.fallback_font
	draw_string(font, Vector2(28, 42), "JIE XUSHENG / RIG MVP", HORIZONTAL_ALIGNMENT_LEFT, -1, 20, Color("e5c77d"))
	draw_string(font, Vector2(28, 68), "Godot bone-attachment prototype", HORIZONTAL_ALIGNMENT_LEFT, -1, 13, Color("aab8c9"))
	draw_string(font, Vector2(720, 62), "MVP STATUS", HORIZONTAL_ALIGNMENT_LEFT, -1, 16, Color("e5c77d"))
	draw_string(font, Vector2(720, 105), "Legs: separate hip / knee pivots", HORIZONTAL_ALIGNMENT_LEFT, -1, 13, Color("c4d0df"))
	draw_string(font, Vector2(720, 128), "Head / torso / pelvis / cape", HORIZONTAL_ALIGNMENT_LEFT, -1, 13, Color("c4d0df"))
	draw_string(font, Vector2(720, 151), "Upper + lower arms / legs / sword", HORIZONTAL_ALIGNMENT_LEFT, -1, 13, Color("c4d0df"))
	draw_string(font, Vector2(720, 205), "Animation checks", HORIZONTAL_ALIGNMENT_LEFT, -1, 15, Color("e5c77d"))
	draw_string(font, Vector2(720, 233), "1  idle", HORIZONTAL_ALIGNMENT_LEFT, -1, 14, Color("c4d0df"))
	draw_string(font, Vector2(720, 257), "2  attack / Space", HORIZONTAL_ALIGNMENT_LEFT, -1, 14, Color("c4d0df"))
	draw_string(font, Vector2(720, 281), "3  hurt", HORIZONTAL_ALIGNMENT_LEFT, -1, 14, Color("c4d0df"))
	draw_string(font, Vector2(720, 305), "G  toggle original reference", HORIZONTAL_ALIGNMENT_LEFT, -1, 14, Color("c4d0df"))
	draw_string(font, Vector2(720, 329), "H  approved anatomy guide", HORIZONTAL_ALIGNMENT_LEFT, -1, 14, Color("c4d0df"))
	draw_string(font, Vector2(720, 368), "Target: STS2 combat slot", HORIZONTAL_ALIGNMENT_LEFT, -1, 13, Color("aab8c9"))
	draw_string(font, Vector2(720, 392), "Check scale, silhouette, pivots", HORIZONTAL_ALIGNMENT_LEFT, -1, 13, Color("aab8c9"))
	draw_string(font, Vector2(720, 416), "and weapon swing arc.", HORIZONTAL_ALIGNMENT_LEFT, -1, 13, Color("aab8c9"))
	draw_string(font, Vector2(720, 668), "Not a Spine export", HORIZONTAL_ALIGNMENT_LEFT, -1, 12, Color("8797aa"))
