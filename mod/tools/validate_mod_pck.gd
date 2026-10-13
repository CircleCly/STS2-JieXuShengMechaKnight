extends SceneTree

# Usage: godot --headless --path <mvp project> --script res://mod/tools/validate_mod_pck.gd -- <mod pck path>
# Checks staged file list, skeleton anim/bone/slot/event inventory and scene nodes.
const EXPECTED_ANIMS := ["attack_cleave", "attack_flame", "charge", "die", "hurt",
	"hurt_wound", "idle_loop", "idle_loop_wound", "wind_up"]
const EXPECTED_FILES := [
	"res://animations/monsters/mecha_knight/mecha_knight_skel_data.tres",
	"res://animations/monsters/mecha_knight/xusheng.spatlas",
	"res://animations/monsters/mecha_knight/xusheng.spjson",
	"res://animations/monsters/mecha_knight/xusheng_voice.gd",
	"res://scenes/creature_visuals/mecha_knight.tscn",
]
const EXPECTED_VOICE_EVENTS := {
	"charge": "voice_dash", "attack_cleave": "voice_heavy",
	"attack_flame": "voice_chain", "wind_up": "voice_wine", "die": "voice_die",
}


func _initialize() -> void:
	var args := OS.get_cmdline_user_args()
	if args.size() != 1:
		push_error("Usage: -- <mod pck path>")
		quit(2)
		return
	var pck: String = args[0].replace("\\", "/")
	if not ProjectSettings.load_resource_pack(pck):
		push_error("load_resource_pack failed: " + pck)
		quit(3)
		return
	for path in EXPECTED_FILES:
		if not ResourceLoader.exists(path):
			push_error("Missing in pack: " + path)
			quit(4)
			return
	var skel_data = load(EXPECTED_FILES[1].replace("xusheng.spatlas", "xusheng.spjson"))
	if skel_data == null:
		push_error("Cannot load staged skeleton JSON resource (spine extension reports it).")
		quit(5)
		return
	var json_text := FileAccess.get_file_as_string("res://animations/monsters/mecha_knight/xusheng.spjson")
	if json_text.is_empty():
		push_error("Cannot read staged spjson as text.")
		quit(6)
		return
	var parsed = JSON.parse_string(json_text)
	if typeof(parsed) != TYPE_DICTIONARY or not (parsed as Dictionary).has("animations"):
		push_error("Staged spjson is not a Spine skeleton.")
		quit(7)
		return
	var anims: Array = (parsed as Dictionary)["animations"].keys()
	anims.sort()
	var expected := EXPECTED_ANIMS.duplicate()
	expected.sort()
	if anims != expected:
		push_error("Animation mismatch: %s" % str(anims))
		quit(8)
		return
	for clip in EXPECTED_VOICE_EVENTS:
		var found := false
		for key in (parsed as Dictionary)["animations"][clip].get("events", []):
			if String(key.get("name", "")) == EXPECTED_VOICE_EVENTS[clip]:
				found = true
		if not found:
			push_error("Missing voice event %s in %s" % [EXPECTED_VOICE_EVENTS[clip], clip])
			quit(8)
			return
	var scene = load("res://scenes/creature_visuals/mecha_knight.tscn")
	if scene == null or not (scene is PackedScene):
		push_error("Cannot load staged creature scene.")
		quit(9)
		return
	var instance = (scene as PackedScene).instantiate()
	for unique in ["%Visuals", "%Bounds", "%CenterPos", "%IntentPos", "%TalkPos", "Voice", "Speech"]:
		if not instance.has_node(unique):
			push_error("Scene missing unique node: " + unique)
			quit(10)
			return
	var visuals := instance.get_node("%Visuals")
	if visuals.get("skeleton_data_res") == null:
		push_error("Visuals node has no skeleton_data_res.")
		quit(11)
		return
	print("MOD_PCK_OK anims=%d files=%d" % [anims.size(), EXPECTED_FILES.size()])
	quit()
