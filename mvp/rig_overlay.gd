@tool
extends Node2D

const LINKS := [
	["NeckPivot", "ChestPivot"],
	["ChestPivot", "PelvisRoot"],
	["ChestPivot", "ShoulderLeft"],
	["ShoulderLeft", "ElbowLeft"],
	["ElbowLeft", "WristLeft"],
	["ChestPivot", "ShoulderRight"],
	["ShoulderRight", "ElbowRight"],
	["ElbowRight", "WristRight"],
	["PelvisRoot", "HipLeft"],
	["HipLeft", "KneeLeft"],
	["KneeLeft", "AnkleLeft"],
	["PelvisRoot", "HipRight"],
	["HipRight", "KneeRight"],
	["KneeRight", "AnkleRight"],
]

const JOINT_IDS := {
	"NeckPivot": "01",
	"ShoulderLeft": "02",
	"ElbowLeft": "03",
	"WristLeft": "04",
	"ShoulderRight": "05",
	"ElbowRight": "06",
	"WristRight": "07",
	"PelvisRoot": "08",
	"HipLeft": "09",
	"KneeLeft": "10",
	"AnkleLeft": "11",
	"HipRight": "12",
	"KneeRight": "13",
	"AnkleRight": "14",
	"ChestPivot": "15",
}


func _ready() -> void:
	if Engine.is_editor_hint():
		set_process(true)
	else:
		set_process(false)


func _process(_delta: float) -> void:
	queue_redraw()


func _draw() -> void:
	for link in LINKS:
		var start_marker := get_node_or_null(NodePath(link[0])) as Marker2D
		var end_marker := get_node_or_null(NodePath(link[1])) as Marker2D
		if start_marker == null or end_marker == null:
			continue
		draw_line(start_marker.position, end_marker.position, Color(0.04, 0.08, 0.12, 0.88), 14.0, true)
		draw_line(start_marker.position, end_marker.position, Color(0.20, 0.82, 0.80, 0.96), 6.0, true)

	for marker_name in JOINT_IDS:
		var marker := get_node_or_null(NodePath(marker_name)) as Marker2D
		if marker == null:
			continue
		draw_circle(marker.position, 21.0, Color(0.08, 0.13, 0.19, 0.96))
		draw_arc(marker.position, 21.0, 0.0, TAU, 32, Color(0.96, 0.77, 0.32, 1.0), 5.0, true)
		draw_string(ThemeDB.fallback_font, marker.position + Vector2(-14.0, 7.0), JOINT_IDS[marker_name], HORIZONTAL_ALIGNMENT_LEFT, -1.0, 18, Color(1.0, 0.95, 0.82, 1.0))
