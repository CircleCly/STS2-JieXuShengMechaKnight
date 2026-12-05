extends Node
## JieXusheng voice player: listens to Spine animation events on the sibling
## Visuals SpineSprite and plays the matching voice line.
##
## Event names are authored in scripts/build_cutout_spine.py (voice_* keys).
## Streams are load()ed (not preloaded) so a missing file only warns.

const VOICE_DIR := "res://animations/monsters/mecha_knight/voice/"
const VOICE_FILES := {
	"voice_dash": "dash_attack.mp3",
	"voice_heavy": "heavy_attack.mp3",
	"voice_chain": "chain_male.mp3",
	"voice_wine": "wine_male.mp3",
	"voice_die": "die.mp3",
}

var _streams: Dictionary = {}
var _players: Array[AudioStreamPlayer] = []
var _next_player := 0


func _ready() -> void:
	for event_name in VOICE_FILES:
		var path := VOICE_DIR + String(VOICE_FILES[event_name])
		if not ResourceLoader.exists(path):
			continue
		var stream := load(path) as AudioStream
		if stream == null:
			push_warning("Xusheng voice missing: %s" % VOICE_FILES[event_name])
			continue
		_streams[event_name] = stream
	if _streams.is_empty():
		return
	for i in range(2):
		var player := AudioStreamPlayer.new()
		if AudioServer.get_bus_index(&"SFX") != -1:
			player.bus = &"SFX"
		add_child(player)
		_players.append(player)
	var visuals := get_parent().get_node_or_null("%Visuals")
	if visuals == null:
		push_warning("Xusheng voice: %Visuals not found.")
		return
	if not visuals.has_signal("animation_event"):
		push_warning("Xusheng voice: Visuals has no animation_event signal.")
		return
	visuals.connect("animation_event", _on_spine_event)


func _on_spine_event(_sprite: Object, _state: Object, _entry: Object, event: Object) -> void:
	if event == null or event.get_data() == null:
		return
	var event_name: String = event.get_data().get_event_name()
	if not _streams.has(event_name):
		return
	if event_name == "voice_die":
		_play_transient(_streams[event_name])
		return
	var player := _players[_next_player]
	_next_player = (_next_player + 1) % _players.size()
	player.stream = _streams[event_name]
	player.play()


func _play_transient(stream: AudioStream) -> void:
	# The corpse node is freed shortly after death; a scene-local player
	# would cut the 7s line short. Park one-shot players on the tree root
	# and free them when finished.
	var player := AudioStreamPlayer.new()
	if AudioServer.get_bus_index(&"SFX") != -1:
		player.bus = &"SFX"
	player.stream = stream
	get_tree().root.add_child(player)
	player.finished.connect(player.queue_free)
	player.play()
