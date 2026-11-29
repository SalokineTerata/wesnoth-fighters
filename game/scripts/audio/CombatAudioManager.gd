extends Node
class_name CombatAudioManager

## Gestionnaire audio FGC pour Wesnoth Fighters v1.1 (conforme ADR-004).
## Configure dynamiquement les bus (Master + Limiteur < -0.5 dBFS, BGM, SFX, Voice, UI),
## gère le pool polyphonique avec anti-répétition (±5% pitch) et le Sidechain Ducking BGM (-6 dB / 350 ms).

const AUDIO_DIR := "res://assets/audio/"

const BUS_MASTER := &"Master"
const BUS_BGM := &"BGM"
const BUS_SFX := &"SFX"
const BUS_VOICE := &"Voice"
const BUS_UI := &"UI"

const MASTER_LIMITER_CEILING_DB := -0.8
const BGM_NOMINAL_DB := -2.0
const SFX_NOMINAL_DB := 0.0
const VOICE_NOMINAL_DB := 0.0
const UI_NOMINAL_DB := -2.0

const DUCK_REDUCTION_DB := -6.0
const DUCK_HOLD_SEC := 0.35
const DUCK_ATTACK_SEC := 0.015
const DUCK_RELEASE_SEC := 0.25

const SFX_POOL_SIZE := 12

const SFX_FILES := {
	"hit_light": "sfx_hit_light.wav",
	"hit_medium": "sfx_hit_medium.wav",
	"hit_heavy": "sfx_hit_heavy.wav",
	"block_guard": "sfx_block_guard.wav",
	"counter_parry": "sfx_counter_parry.wav",
	"swing_whoosh": "sfx_swing_whoosh.wav",
	"throw_tech": "sfx_throw_tech.wav",
	"super_flash": "sfx_super_flash.wav",
	"ko_bell": "sfx_ko_bell.wav",
	"ui_move": "sfx_ui_move.wav",
	"ui_confirm": "sfx_ui_confirm.wav",
}

const BGM_DEFAULT_FILE := "bgm_weldyn_courtyard.wav"

## Événements déclenchant le sidechain ducking BGM (-6 dB / 350 ms) selon ADR-004.
const DUCKING_EVENTS := {
	"hit_heavy": true,
	"counter_parry": true,
	"super_flash": true,
	"ko_bell": true,
}

## Événements utilisant une variation de pitch ±5% pour éviter l'effet mitraillette.
const PITCH_JITTER_EVENTS := {
	"hit_light": true,
	"hit_medium": true,
	"block_guard": true,
	"swing_whoosh": true,
	"throw_tech": true,
}

@export var auto_start_bgm: bool = true

var _streams: Dictionary = {}
var _sfx_pool: Array[AudioStreamPlayer] = []
var _sfx_cursor: int = 0
var _bgm_player: AudioStreamPlayer
var _ui_player: AudioStreamPlayer
var _voice_player: AudioStreamPlayer

var _rng := RandomNumberGenerator.new()

# État du sidechain ducking
var _bgm_base_db: float = BGM_NOMINAL_DB
var _duck_current_offset_db: float = 0.0
var _duck_target_offset_db: float = 0.0
var _duck_hold_timer: float = 0.0
var _is_ducking: bool = false


func _ready() -> void:
	# Garantit le fonctionnement du ducking même pendant les freezes/hitstops ou menus en pause.
	process_mode = Node.PROCESS_MODE_ALWAYS
	_rng.randomize()
	setup_audio_buses()
	_create_players()
	_preload_audio_streams()
	if auto_start_bgm and not DisplayServer.get_name().to_lower().contains("headless"):
		play_bgm(false)


func _process(delta: float) -> void:
	_update_ducking(delta)


## Configure dynamiquement l'architecture de bus Godot 4 + Limiteur Master (< -0.5 dBFS).
func setup_audio_buses() -> void:
	_ensure_bus(BUS_BGM, BUS_MASTER, BGM_NOMINAL_DB)
	_ensure_bus(BUS_SFX, BUS_MASTER, SFX_NOMINAL_DB)
	_ensure_bus(BUS_VOICE, BUS_MASTER, VOICE_NOMINAL_DB)
	_ensure_bus(BUS_UI, BUS_MASTER, UI_NOMINAL_DB)

	var master_idx := AudioServer.get_bus_index(BUS_MASTER)
	if master_idx != -1:
		var has_limiter := false
		for i in range(AudioServer.get_bus_effect_count(master_idx)):
			var fx := AudioServer.get_bus_effect(master_idx, i)
			if fx is AudioEffectLimiter:
				fx.ceiling_db = MASTER_LIMITER_CEILING_DB
				fx.threshold_db = -1.5
				fx.soft_clip_db = 1.0
				has_limiter = true
				break
		if not has_limiter:
			var limiter := AudioEffectLimiter.new()
			limiter.ceiling_db = MASTER_LIMITER_CEILING_DB
			limiter.threshold_db = -1.5
			limiter.soft_clip_db = 1.0
			AudioServer.add_bus_effect(master_idx, limiter)


func _ensure_bus(bus_name: StringName, send_to: StringName, volume_db: float) -> int:
	var idx := AudioServer.get_bus_index(bus_name)
	if idx == -1:
		idx = AudioServer.bus_count
		AudioServer.add_bus(idx)
		AudioServer.set_bus_name(idx, String(bus_name))
	AudioServer.set_bus_send(idx, send_to)
	AudioServer.set_bus_volume_db(idx, volume_db)
	return idx


func _create_players() -> void:
	_sfx_pool.clear()
	for i in range(SFX_POOL_SIZE):
		var p := AudioStreamPlayer.new()
		p.name = "SFXPlayer_%02d" % i
		p.bus = BUS_SFX
		add_child(p)
		_sfx_pool.append(p)

	_bgm_player = AudioStreamPlayer.new()
	_bgm_player.name = "BGMPlayer"
	_bgm_player.bus = BUS_BGM
	_bgm_player.finished.connect(_on_bgm_finished)
	add_child(_bgm_player)

	_ui_player = AudioStreamPlayer.new()
	_ui_player.name = "UIPlayer"
	_ui_player.bus = BUS_UI
	add_child(_ui_player)

	_voice_player = AudioStreamPlayer.new()
	_voice_player.name = "VoicePlayer"
	_voice_player.bus = BUS_VOICE
	add_child(_voice_player)


func _preload_audio_streams() -> void:
	for key in SFX_FILES.keys():
		var full_path := AUDIO_DIR + String(SFX_FILES[key])
		if ResourceLoader.exists(full_path):
			var stream := ResourceLoader.load(full_path)
			if stream is AudioStream:
				_streams[key] = stream

	var bgm_path := AUDIO_DIR + BGM_DEFAULT_FILE
	if ResourceLoader.exists(bgm_path):
		var bgm_stream := ResourceLoader.load(bgm_path)
		if bgm_stream is AudioStream:
			_configure_bgm_loop(bgm_stream)
			_streams["bgm"] = bgm_stream


func _configure_bgm_loop(stream: AudioStream) -> void:
	if stream is AudioStreamWAV:
		var wav := stream as AudioStreamWAV
		wav.loop_mode = AudioStreamWAV.LOOP_FORWARD
		wav.loop_begin = 0
		wav.loop_end = int(wav.get_length() * wav.mix_rate)
	elif stream is AudioStreamOggVorbis:
		(stream as AudioStreamOggVorbis).loop = true


func _on_bgm_finished() -> void:
	if _bgm_player != null and _bgm_player.stream != null and _bgm_player.is_inside_tree():
		_bgm_player.play()


## Déclenche le sidechain ducking dynamique du bus BGM (ADR-004).
func trigger_bgm_ducking(reduction_db: float = DUCK_REDUCTION_DB, hold_sec: float = DUCK_HOLD_SEC) -> void:
	_duck_target_offset_db = minf(reduction_db, 0.0)
	_duck_hold_timer = maxf(_duck_hold_timer, hold_sec)
	_is_ducking = true


func _update_ducking(delta: float) -> void:
	var bgm_idx := AudioServer.get_bus_index(BUS_BGM)
	if bgm_idx == -1:
		return

	if _is_ducking:
		var attack_rate := absf(_duck_target_offset_db) / maxf(DUCK_ATTACK_SEC, 0.001)
		_duck_current_offset_db = move_toward(_duck_current_offset_db, _duck_target_offset_db, attack_rate * delta)
		_duck_hold_timer -= delta
		if _duck_hold_timer <= 0.0:
			_is_ducking = false
			_duck_hold_timer = 0.0
	else:
		var release_rate := absf(DUCK_REDUCTION_DB) / maxf(DUCK_RELEASE_SEC, 0.001)
		_duck_current_offset_db = move_toward(_duck_current_offset_db, 0.0, release_rate * delta)

	AudioServer.set_bus_volume_db(bgm_idx, _bgm_base_db + _duck_current_offset_db)


## Joue un SFX de combat par clé symbolique, avec ducking et jitter de pitch automatiques.
func play_combat_sfx(event_name: String, force_pitch_jitter: bool = true) -> void:
	var stream: AudioStream = _streams.get(event_name, null)
	if stream == null:
		return

	if DUCKING_EVENTS.has(event_name):
		trigger_bgm_ducking(DUCK_REDUCTION_DB, DUCK_HOLD_SEC)

	if event_name.begins_with("ui_"):
		_ui_player.stream = stream
		_ui_player.pitch_scale = 1.0
		if _ui_player.is_inside_tree():
			_ui_player.play()
		return

	var player := _sfx_pool[_sfx_cursor]
	_sfx_cursor = (_sfx_cursor + 1) % _sfx_pool.size()
	player.stream = stream
	if force_pitch_jitter and PITCH_JITTER_EVENTS.has(event_name):
		player.pitch_scale = _rng.randf_range(0.95, 1.05)
	else:
		player.pitch_scale = 1.0
	if player.is_inside_tree():
		player.play()


func play_hit(strength: String) -> void:
	match strength.to_lower():
		"light", "l":
			play_combat_sfx("hit_light")
		"medium", "med", "m":
			play_combat_sfx("hit_medium")
		"heavy", "h":
			play_combat_sfx("hit_heavy")
		_:
			play_combat_sfx("hit_medium")


func play_block() -> void:
	play_combat_sfx("block_guard")


func play_counter_parry() -> void:
	play_combat_sfx("counter_parry")


func play_swing() -> void:
	play_combat_sfx("swing_whoosh")


func play_throw_tech() -> void:
	play_combat_sfx("throw_tech")


func play_super_flash() -> void:
	play_combat_sfx("super_flash", false)


func play_ko() -> void:
	play_combat_sfx("ko_bell", false)


func play_ui_move() -> void:
	play_combat_sfx("ui_move", false)


func play_ui_confirm() -> void:
	play_combat_sfx("ui_confirm", false)


func play_voice(stream: AudioStream, pitch_scale: float = 1.0) -> void:
	if stream == null or _voice_player == null:
		return
	_voice_player.stream = stream
	_voice_player.pitch_scale = clampf(pitch_scale, 0.8, 1.25)
	if _voice_player.is_inside_tree():
		_voice_player.play()


func play_bgm(restart: bool = false) -> void:
	var bgm_stream: AudioStream = _streams.get("bgm", null)
	if bgm_stream == null or _bgm_player == null:
		return
	if _bgm_player.stream != bgm_stream:
		_bgm_player.stream = bgm_stream
	if _bgm_player.is_inside_tree() and (restart or not _bgm_player.playing):
		_bgm_player.play()


func stop_bgm() -> void:
	if _bgm_player != null:
		_bgm_player.stop()


func set_bus_volume_db(bus_name: StringName, db: float) -> void:
	var idx := AudioServer.get_bus_index(bus_name)
	if idx == -1:
		return
	if bus_name == BUS_BGM:
		_bgm_base_db = db
		AudioServer.set_bus_volume_db(idx, _bgm_base_db + _duck_current_offset_db)
	else:
		AudioServer.set_bus_volume_db(idx, db)


## Snapshot d'état pour l'audit technique headless et la QA Audio.
func get_bus_snapshot() -> Dictionary:
	var buses := {}
	for bname in [BUS_MASTER, BUS_BGM, BUS_SFX, BUS_VOICE, BUS_UI]:
		var idx := AudioServer.get_bus_index(bname)
		var fx_list: Array[String] = []
		if idx != -1:
			for i in range(AudioServer.get_bus_effect_count(idx)):
				fx_list.append(AudioServer.get_bus_effect(idx, i).get_class())
		buses[String(bname)] = {
			"index": idx,
			"volume_db": AudioServer.get_bus_volume_db(idx) if idx != -1 else null,
			"send": String(AudioServer.get_bus_send(idx)) if idx != -1 else "",
			"effects": fx_list,
		}
	return {
		"buses": buses,
		"loaded_streams": _streams.keys(),
		"is_ducking": _is_ducking,
		"duck_offset_db": _duck_current_offset_db,
	}
