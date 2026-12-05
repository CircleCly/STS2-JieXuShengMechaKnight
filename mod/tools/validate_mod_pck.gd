extends SceneTree

# Usage: godot --headless --path <mvp project> --script res://mod/tools/validate_mod_pck.gd -- <mod pck path>
# Checks staged file list, skeleton anim/bone/slot/event inventory and scene nodes.
const EXPECTED_FRAMES := {
	"attack_cleave": 87, "attack_flame": 75, "charge": 43, "die": 81, "hurt": 35,
	"hurt_wound": 41, "idle_loop": 72, "idle_loop_wound": 72, "wind_up": 92,
}
const EXPECTED_BONES := ["root", "head", "launch_flame_attach", "flame_thrower_attach"]
const EXPECTED_SLOTS := ["actor", "engine_flame"]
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
	var skeleton: Dictionary = parsed
	var animations: Dictionary = skeleton["animations"]
	var anims := animations.keys()
	anims.sort()
	var expected := EXPECTED_FRAMES.keys()
	expected.sort()
	if anims != expected:
		push_error("Animation mismatch: %s" % str(anims))
		quit(8)
		return
	var fps := int(skeleton.get("skeleton", {}).get("fps", 0))
	if fps != 60:
		push_error("Expected 60 FPS, got %d" % fps)
		quit(8)
		return
	var bone_names: Array = skeleton["bones"].map(func(bone: Dictionary): return bone["name"])
	var slot_names: Array = skeleton["slots"].map(func(slot: Dictionary): return slot["name"])
	for bone in EXPECTED_BONES:
		if bone not in bone_names:
			push_error("Missing bone: " + bone)
			quit(8)
			return
	for slot in EXPECTED_SLOTS:
		if slot not in slot_names:
			push_error("Missing slot: " + slot)
			quit(8)
			return
	var total_frames := 0
	for clip in anims:
		var attachments: Array = animations[clip].get("slots", {}).get("actor", {}).get("attachment", [])
		var count: int = EXPECTED_FRAMES[clip]
		if attachments.size() != count + 1 or not is_equal_approx(float(attachments[-1]["time"]), float(count) / fps):
			push_error("Frame count or duration mismatch: " + clip)
			quit(8)
			return
		total_frames += count
	var events: Dictionary = skeleton["events"]
	for clip in EXPECTED_VOICE_EVENTS:
		var event: String = EXPECTED_VOICE_EVENTS[clip]
		var found := false
		for key in animations[clip].get("events", []):
			if String(key.get("name", "")) == event:
				found = true
		if not found or not events.has(event):
			push_error("Missing timeline event or declaration for %s in %s" % [event, clip])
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
	var data := visuals.get("skeleton_data_res") as SpineSkeletonDataResource
	if data == null or not data.is_skeleton_data_loaded():
		push_error("Visuals could not load the Spine skeleton and atlas.")
		quit(11)
		return
	print("MOD_PCK_OK anims=%d frames=%d files=%d" % [anims.size(), total_frames, EXPECTED_FILES.size()])
	quit()
