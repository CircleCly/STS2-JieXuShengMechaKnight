extends SceneTree


func _initialize() -> void:
	var args := OS.get_cmdline_user_args()
	if args.size() != 2:
		push_error("Usage: -- <staged mod directory> <output PCK>")
		quit(2)
		return
	var stage := args[0].replace("\\", "/")
	var output := args[1].replace("\\", "/")
	var packer := PCKPacker.new()
	var result := packer.pck_start(output)
	if result == OK:
		result = _add_directory(packer, stage, "")
	if result == OK:
		result = packer.flush()
	if result != OK:
		push_error("Cannot build the mod PCK: " + error_string(result))
		quit(1)
		return
	print("MOD_PACK_OK ", output)
	quit()


func _add_directory(packer: PCKPacker, stage: String, relative: String) -> Error:
	var directory := DirAccess.open(stage.path_join(relative))
	if directory == null:
		return DirAccess.get_open_error()
	directory.include_hidden = true
	for file in directory.get_files():
		var path := relative.path_join(file)
		var result := packer.add_file("res://" + path, stage.path_join(path))
		if result != OK:
			return result
	for child in directory.get_directories():
		var result := _add_directory(packer, stage, relative.path_join(child))
		if result != OK:
			return result
	return OK
