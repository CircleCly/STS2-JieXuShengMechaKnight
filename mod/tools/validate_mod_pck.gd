extends SceneTree

# Usage: godot --headless --path <mvp project> --script res://mod/tools/validate_mod_pck.gd -- <mod pck path>
# Validate the mod resources with no game PCK. Use the dual-pack test for the game scene.
const EXPECTED_FRAMES := {
	"attack_cleave": 87, "attack_flame": 75, "charge": 129, "die": 81, "hurt": 35,
	"hurt_wound": 41, "idle_loop": 72, "idle_loop_wound": 72, "wind_up": 92,
}
const EXPECTED_BONES := ["root", "head", "launch_flame_attach", "flame_thrower_attach",
	"charge_path", "charge_target"]
const EXPECTED_SLOTS := ["actor", "engine_flame"]
const MONSTER := "res://animations/monsters/mecha_knight/"
const SCENE := "res://scenes/creature_visuals/mecha_knight.tscn"
const CHARGE_SCRIPT := MONSTER + "xusheng_charge.gd"
const EXPECTED_FILES := [
	MONSTER + "mecha_knight_skel_data.tres",
	MONSTER + "xusheng.spatlas",
	MONSTER + "xusheng.spjson",
	MONSTER + "xusheng_voice.gd",
	CHARGE_SCRIPT,
	SCENE,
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
	var json_text := FileAccess.get_file_as_string(MONSTER + "xusheng.spjson")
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
	var charge_path: Array = animations["charge"].get("bones", {}).get("charge_path", {}).get("translate", [])
	if charge_path.size() != EXPECTED_FRAMES["charge"] + 1:
		push_error("Charge movement must have one key per frame and a final hold.")
		quit(8)
		return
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
	var scene := FileAccess.get_file_as_string(SCENE)
	for name in ["Visuals", "Bounds", "CenterPos", "IntentPos", "TalkPos", "Voice", "Speech"]:
		if not scene.contains('[node name="%s"' % name):
			push_error("Scene missing node: " + name)
			quit(10)
			return
	var charge_script := load(CHARGE_SCRIPT) as GDScript
	if charge_script == null or not charge_script.can_instantiate() or not scene.contains(CHARGE_SCRIPT):
		push_error("Cannot load the charge movement script from the pack.")
		quit(11)
		return
	var data := load(MONSTER + "mecha_knight_skel_data.tres") as SpineSkeletonDataResource
	if data == null or not data.is_skeleton_data_loaded():
		push_error("Visuals could not load the Spine skeleton and atlas.")
		quit(11)
		return
	print("MOD_PCK_OK anims=%d frames=%d files=%d" % [anims.size(), total_frames, EXPECTED_FILES.size()])
	quit()
