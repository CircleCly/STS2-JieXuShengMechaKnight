extends SceneTree
func _initialize() -> void:
	call_deferred("_capture")
func _capture() -> void:
	var packed := load("res://AnimationPreviewer.tscn") as PackedScene
	var scene := packed.instantiate()
	root.add_child(scene)
	await process_frame
	scene.call("_on_joint_toggle", true)
	await process_frame
	await RenderingServer.frame_post_draw
	var image := root.get_texture().get_image()
	image.save_png("E:/Projects/STS NSFW/界徐盛替换机甲骑士/.local/animation_capture/current_compare.png")
	quit()
