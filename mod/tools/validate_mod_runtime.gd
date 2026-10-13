extends SceneTree

# Usage: godot --rendering-driver opengl3 --audio-driver Dummy --path <mvp project>
#   --script <this file> -- <base pck> <mod pck> <output dir>
# Mounts the real game pack plus our mod pack, then plays all 9 animation
# names on a SpineSprite to prove the override resolves and nothing errors.
const ANIMS := ["charge", "attack_flame", "wind_up", "attack_cleave",
	"idle_loop", "idle_loop_wound", "hurt", "hurt_wound", "die"]
const ANIM_MID := {"charge": 0.48, "attack_flame": 0.75, "wind_up": 0.9,
	"attack_cleave": 0.77, "idle_loop": 0.6, "idle_loop_wound": 0.6,
	"hurt": 0.15, "hurt_wound": 0.15, "die": 0.8}
const VOICED := {"charge": ["voice_dash", 0.05], "attack_cleave": ["voice_heavy", 0.72],
	"attack_flame": ["voice_chain", 0.4], "wind_up": ["voice_wine", 0.9],
	"die": ["voice_die", 0.1]}


func _initialize() -> void:
	call_deferred("_validate")


func _validate() -> void:
	var args = OS.get_cmdline_user_args()
	if args.size() != 3:
		push_error("Usage: -- <base pck> <mod pck> <output dir>")
		quit(2)
		return
	if not ProjectSettings.load_resource_pack(args[0], true):
		push_error("MOD_RUNTIME_BASE_PCK_FAILED")
		quit(3)
		return
	if not ProjectSettings.load_resource_pack(args[1], true):
		push_error("MOD_RUNTIME_MOD_PCK_FAILED")
		quit(4)
		return
	DirAccess.make_dir_recursive_absolute(args[2])
	var data = ResourceLoader.load(
		"res://animations/monsters/mecha_knight/mecha_knight_skel_data.tres")
	if data == null or not (data is SpineSkeletonDataResource):
		push_error("MOD_RUNTIME_SKEL_DATA_MISSING")
		quit(5)
		return
	var skel_path: String = (data as SpineSkeletonDataResource).skeleton_file_res.resource_path
	print("MOD_RUNTIME_SKEL_RESOLVED ", skel_path)
	if not ("xusheng" in skel_path):
		push_error("MOD_RUNTIME_OVERRIDE_MISS: base skeleton won")
		quit(6)
		return
	var capture := SubViewport.new()
	capture.size = Vector2i(800, 800)
	capture.transparent_bg = true
	capture.render_target_update_mode = SubViewport.UPDATE_ALWAYS
	root.add_child(capture)
	var host := Node2D.new()
	host.position = Vector2(400, 620)
	capture.add_child(host)
	var spine := SpineSprite.new()
	spine.skeleton_data_res = data
	spine.position = Vector2(0, -100)
	spine.scale = Vector2(0.8, 0.8)
	host.add_child(spine)
	for _warmup in range(10):
		await process_frame
	for anim in ANIMS:
		var entry = spine.get_animation_state().set_animation(anim, true, 0)
		if entry == null:
			push_error("MOD_RUNTIME_ANIM_MISSING " + anim)
			quit(7)
			return
		entry.set_track_time(float(ANIM_MID[anim]))
		spine.update_skeleton(0.0)
		for _frame in range(5):
			await process_frame
		var image = capture.get_texture().get_image()
		if image == null:
			push_error("MOD_RUNTIME_CAPTURE_FAILED " + anim)
			quit(8)
			return
		image.save_png((args[2] as String).path_join(anim + ".png"))
		print("MOD_RUNTIME_ANIM_OK ", anim)
	var scene = ResourceLoader.load("res://scenes/creature_visuals/mecha_knight.tscn")
	if scene == null or not (scene is PackedScene):
		push_error("MOD_RUNTIME_SCENE_MISSING")
		quit(9)
		return
	var instance = (scene as PackedScene).instantiate()
	host.add_child(instance)
	for _warmup2 in range(5):
		await process_frame
	var voice = instance.get_node_or_null("Voice")
	if voice == null or voice.get_script() == null:
		push_error("MOD_RUNTIME_VOICE_MISSING")
		quit(10)
		return
	var visuals2 = instance.get_node_or_null("%Visuals")
	if visuals2 == null:
		push_error("MOD_RUNTIME_SCENE_VISUALS_MISSING")
		quit(11)
		return
	var fired := {}
	visuals2.connect("animation_event",
		func(_sprite: Object, _state: Object, _entry: Object, event: Object) -> void:
			if event != null and event.get_data() != null:
				fired[event.get_data().get_event_name()] = true)
	for clip in VOICED:
		fired.clear()
		var entry = visuals2.get_animation_state().set_animation(clip, false, 0)
		var event_time: float = VOICED[clip][1]
		var waited := 0
		while waited < 900 and (entry == null or entry.get_track_time() < event_time + 0.15):
			await process_frame
			waited += 1
			if entry == null:
				entry = visuals2.get_animation_state().get_current(0)
		if not fired.has(VOICED[clip][0]):
			push_error("MOD_RUNTIME_VOICE_EVENT_MISSING %s %s" % [clip, VOICED[clip][0]])
			quit(12)
			return
		print("MOD_RUNTIME_VOICE_OK ", clip, " ", VOICED[clip][0])
	var speech = instance.get_node_or_null("Speech")
	if speech == null or speech.get_script() == null:
		push_error("MOD_RUNTIME_SPEECH_MISSING")
		quit(13)
		return
	visuals2.get_animation_state().set_animation("charge", false, 0)
	for _frame in range(40):
		await process_frame
	if not bool(speech.get("speech_active")):
		push_error("MOD_RUNTIME_SPEECH_NOT_SHOWN")
		quit(14)
		return
	if not String(speech.speech_quote.text).contains("犯大吴疆土者"):
		push_error("MOD_RUNTIME_SPEECH_TEXT_MISMATCH")
		quit(15)
		return
	print("MOD_RUNTIME_SPEECH_OK")
	print("MOD_RUNTIME_OK")
	quit()
