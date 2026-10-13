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
	print("MOD_RUNTIME_OK")
	quit()
