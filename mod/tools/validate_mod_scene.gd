extends SceneTree

# Mounts base + mod packs and instantiates the creature scene the way the
# bestiary does, then inspects the SpineSprite skeleton state (GDScript
# mirror of NCreatureVisuals._Ready's SpineBody.GetSkeleton()?.GetData()).
func _initialize() -> void:
	call_deferred("_validate")


func _validate() -> void:
	var args = OS.get_cmdline_user_args()
	if args.size() != 2:
		push_error("Usage: -- <base pck> <mod pck>")
		quit(2)
		return
	print("base mounted: ", ProjectSettings.load_resource_pack(args[0], true))
	print("mod mounted: ", ProjectSettings.load_resource_pack(args[1], true))
	var scene = ResourceLoader.load("res://scenes/creature_visuals/mecha_knight.tscn")
	if scene == null or not (scene is PackedScene):
		push_error("SCENE_LOAD_FAILED")
		quit(3)
		return
	var instance = (scene as PackedScene).instantiate()
	root.add_child(instance)
	for _warmup in range(10):
		await process_frame
	var visuals = instance.get_node_or_null("%Visuals")
	print("visuals class: ", visuals.get_class() if visuals != null else "MISSING")
	var intent = instance.get_node_or_null("%IntentPos") as Marker2D
	print("intent y (ours=-750, base=-547): ", intent.position.y if intent != null else "MISSING")
	var data_res = visuals.get("skeleton_data_res")
	print("skel_data_res: ", data_res.resource_path if data_res != null else "NULL")
	if data_res != null:
		print("is_skeleton_data_loaded: ", data_res.is_skeleton_data_loaded())
	var skeleton = visuals.get_skeleton()
	print("get_skeleton null: ", skeleton == null)
	if skeleton != null:
		var skel_data = skeleton.get_data()
		print("get_data null: ", skel_data == null)
		if skel_data != null:
			print("anims: ", skel_data.get_animations().size())
	print("TSCN_INSTANTIATE_OK")
	quit()
