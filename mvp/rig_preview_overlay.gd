extends Node2D

const JOINT_PATHS := [
	"CharacterRoot/Torso",
	"CharacterRoot/Torso/Head",
	"CharacterRoot/SwordUpperArm",
	"CharacterRoot/SwordUpperArm/SwordElbow",
	"CharacterRoot/SwordUpperArm/SwordElbow/SwordWrist",
	"CharacterRoot/FreeUpperArm",
	"CharacterRoot/FreeUpperArm/FreeElbow",
	"CharacterRoot/PelvisPivot",
	"CharacterRoot/NearHip",
	"CharacterRoot/NearHip/NearKnee",
	"CharacterRoot/NearHip/NearKnee/NearAnkle",
	"CharacterRoot/FarHip",
	"CharacterRoot/FarHip/FarKnee",
	"CharacterRoot/FarHip/FarKnee/FarAnkle",
]

const LINKS := [
	[0, 1], [0, 2], [2, 3], [3, 4], [0, 5], [5, 6],
	[0, 7], [7, 8], [8, 9], [9, 10], [7, 11], [11, 12], [12, 13],
]


func _process(_delta: float) -> void:
	queue_redraw()


func _draw() -> void:
	var joints: Array[Vector2] = []
	var preview_root := get_parent()
	for path in JOINT_PATHS:
		var joint := preview_root.get_node_or_null(NodePath(path)) as Node2D
		joints.append(to_local(joint.global_position) if joint != null else Vector2.ZERO)
	for link in LINKS:
		draw_line(joints[link[0]], joints[link[1]], Color("101827"), 7.0, true)
		draw_line(joints[link[0]], joints[link[1]], Color("31e5d6"), 3.0, true)
	for point in joints:
		draw_circle(point, 7.0, Color("e5c77d"))
		draw_arc(point, 9.0, 0.0, TAU, 24, Color("101827"), 2.0, true)
