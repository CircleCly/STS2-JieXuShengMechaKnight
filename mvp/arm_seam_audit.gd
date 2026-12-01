extends SceneTree

# Render actual Spine alpha, rather than inferring coverage from bone positions.
const BASE := "res://assets/spine/xusheng/"
var errors: Array = []

func _initialize() -> void:
	call_deferred("_run")

func _run() -> void:
	var args := OS.get_cmdline_user_args()
	var output := args[0] if args.size() > 0 else "user://arm_seam_audit.json"
	var snapshots := args[1] if args.size() > 1 else ""
	var source := args[2] if args.size() > 2 else BASE
	if not snapshots.is_empty(): DirAccess.make_dir_recursive_absolute(snapshots)
	var poses: Dictionary = JSON.parse_string(FileAccess.get_file_as_string(BASE+"poses.json"))
	var atlas := SpineAtlasResource.new()
	atlas.load_from_atlas_file(ProjectSettings.globalize_path(source.path_join("xusheng.atlas")))
	var file := SpineSkeletonFileResource.new()
	file.load_from_file(ProjectSettings.globalize_path(source.path_join("xusheng.spjson")))
	var data := SpineSkeletonDataResource.new()
	data.atlas_res = atlas
	data.skeleton_file_res = file
	if not data.is_skeleton_data_loaded():
		push_error("Arm seam audit: skeleton failed to load")
		quit(1)
		return
	var capture := SubViewport.new()
	capture.size = Vector2i(2048, 1536)
	capture.transparent_bg = true
	capture.render_target_update_mode = SubViewport.UPDATE_ALWAYS
	root.add_child(capture)
	var sprite := SpineSprite.new()
	sprite.skeleton_data_res = data
	sprite.update_mode = SpineConstant.UpdateMode_Manual
	sprite.position = Vector2(1024, 1000)
	capture.add_child(sprite)
	var checked := 0
	var probes := 0
	var clips: Dictionary = {}
	for clip in poses.clips:
		sprite.get_animation_state().clear_tracks()
		sprite.get_skeleton().set_to_setup_pose()
		var entry = sprite.get_animation_state().set_animation(clip, false, 0)
		var times: Array = []
		for i in range(25): times.append(float(poses.clips[clip].duration)*i/24.0)
		for frame in poses.clips[clip].frames: times.append(float(frame.time))
		times.sort()
		var clip_errors := 0
		for time in times:
			entry.set_track_time(time)
			sprite.update_skeleton(0)
			await process_frame
			await RenderingServer.frame_post_draw
			var rendered := capture.get_texture().get_image()
			if not snapshots.is_empty() and time == times[times.size()/2]:
				rendered.save_png(snapshots.path_join(clip+".png"))
			for bone_name in ["weapon_upper_arm", "free_upper_arm", "weapon_forearm", "free_forearm", "weapon_hand", "free_hand", "weapon_palm", "leading_thigh", "rear_thigh", "leading_shin", "rear_shin", "leading_foot", "rear_foot"]:
				# The separate grip palm is hidden after releasing the sword.
				# The weapon_hand probe still checks the visible open hand at the wrist.
				if bone_name == "weapon_palm":
					var palm := sprite.get_skeleton().find_slot("weapon_palm_fill")
					if palm != null and palm.get_attachment() == null:
						continue
				var bone = sprite.get_skeleton().find_bone(bone_name)
				var point := sprite.position+Vector2(bone.get_world_x(), bone.get_world_y())
				var offsets: Array[Vector2] = [Vector2.ZERO, Vector2(2, 0), Vector2(-2, 0), Vector2(0, 2), Vector2(0, -2)]
				var radius := 10.0 if ("upper_arm" in bone_name or "thigh" in bone_name) else (8.0 if ("forearm" in bone_name or "shin" in bone_name) else 5.0)
				for angle in range(12): offsets.append(Vector2.from_angle(TAU*angle/12.0)*radius)
				for offset in offsets:
					var pixel := Vector2i((point+offset).round())
					probes += 1
					if pixel.x < 0 or pixel.y < 0 or pixel.x >= 2048 or pixel.y >= 1536:
						errors.append({"clip": clip, "time": time, "bone": bone_name, "reason": "outside capture"})
						clip_errors += 1
					elif rendered.get_pixelv(pixel).a < 0.9:
						errors.append({"clip": clip, "time": time, "bone": bone_name, "alpha": rendered.get_pixelv(pixel).a})
						clip_errors += 1
			checked += 1
		clips[clip] = {"samples": times.size(), "uncovered_probes": clip_errors}
	var report := {"frames": checked, "probes": probes, "uncovered_probes": errors.size(), "clips": clips, "errors": errors}
	var report_file := FileAccess.open(output, FileAccess.WRITE)
	report_file.store_string(JSON.stringify(report, "\t"))
	print("LIMB JOINT COVERAGE AUDIT frames=", checked, " probes=", probes, " uncovered=", errors.size())
	quit(0 if errors.is_empty() else 1)
