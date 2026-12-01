extends SceneTree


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
	var dir = DirAccess.open("res://animations/monsters/mecha_knight/")
	if dir == null:
		push_error("DIR_MISSING")
		quit(3)
		return
	print("dir list: ", dir.get_files())
	for f in ["xusheng.spjson", "xusheng.spatlas", "idle_sheet_a.png",
			"cleave_sheet_a.png", "mecha_knight_skel_data.tres"]:
		var p = "res://animations/monsters/mecha_knight/" + f
		print(f, " exists=", ResourceLoader.exists(p))
	var img = Image.load_from_file(
		"res://animations/monsters/mecha_knight/cleave_sheet_a.png")
	if img == null or img.is_empty():
		push_error("PNG_LOAD_FAILED")
		quit(4)
		return
	print("PNG_LOAD_OK ", img.get_size())
	print("PACK_LIST_OK")
	quit()
