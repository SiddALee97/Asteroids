import pygame
from constants import SFX_VOLUME, MUSIC_VOLUME
from enum import Enum, auto

sounds = {}
_current_playlist = None
_current_track = 0
_fade_state = None             # Out In or None
_fade_timer = 0.0
_fade_duration = 0.0
_pending_playlist = None
_pending_loop = False

sfx_volume = SFX_VOLUME
music_volume = MUSIC_VOLUME


class FadeState(Enum):
    OUT = auto()
    IN = auto()


SOUNDS = {
    "shot": ("assets/audio/sfx/shot.wav", 0.2),
    "shockwave": ("assets/audio/sfx/shockwave.wav", 1.0),
    "laser": ("assets/audio/sfx/laser.wav", 0.5),
    "panel_booting": ("assets/audio/sfx/panel_booting.wav", 0.75),
    "panel_opening": ("assets/audio/sfx/panel_opening.wav", 0.25),
    "panel_closing": ("assets/audio/sfx/panel_closing.wav", 0.40),
    "player_hit": ("assets/audio/sfx/player_hit.wav", 0.75),
    "player_death": ("assets/audio/sfx/player_death.wav", 0.5),
    "scrap_1": ("assets/audio/sfx/scrap_1.wav", 1.0),
    "scrap_2": ("assets/audio/sfx/scrap_2.wav", 1.0),
    "scrap_3": ("assets/audio/sfx/scrap_3.wav", 1.0),
    "scrap_4": ("assets/audio/sfx/scrap_4.wav", 1.0),
    "scrap_5": ("assets/audio/sfx/scrap_5.wav", 1.0),
    "scrap_6": ("assets/audio/sfx/scrap_6.wav", 1.0),
    "scrap_7": ("assets/audio/sfx/scrap_7.wav", 1.0),
    "scrap_8": ("assets/audio/sfx/scrap_8.wav", 1.0),
    "scrap_9": ("assets/audio/sfx/scrap_9.wav", 1.0),
    "scrap_10": ("assets/audio/sfx/scrap_10.wav", 1.0),
    "scrap_11": ("assets/audio/sfx/scrap_11.wav", 1.0),
    "blocked_shot_1": ("assets/audio/sfx/blocked_shot_1.wav", 2.0),
    "blocked_shot_2": ("assets/audio/sfx/blocked_shot_2.wav", 2.0),
    "blocked_shot_3": ("assets/audio/sfx/blocked_shot_3.wav", 2.0),
    "asteroid_chipped_1": ("assets/audio/sfx/asteroid_chipped_1.wav", 1.0),
    "asteroid_chipped_2": ("assets/audio/sfx/asteroid_chipped_2.wav", 1.0),
    "asteroid_chipped_3": ("assets/audio/sfx/asteroid_chipped_3.wav", 1.0),
    "asteroid_break_apart": ("assets/audio/sfx/asteroid_break_apart.wav", 2.0),
}

menu_playlist = [
    "assets/audio/music/cb_green_bird.mp3",
]

game_playlist = [
    "assets/audio/music/cb_too_good_too_bad.mp3",
    "assets/audio/music/cb_piano_black.mp3",
    "assets/audio/music/cb_ganymade.mp3",
]

inspect_playlist = [
    "assets/audio/music/cb_space_lion.mp3",
]

boss_playlist = [
    "assets/audio/music/cb_bad_dogs_no_biscuits.mp3",
]

resolve_playlist = [
    "assets/audio/music/cb_egg_and_i.mp3",
]

def set_sfx_volume(v):
    global sfx_volume
    sfx_volume = max(0.0, min(1.0, v))
    for name, (path, base) in SOUNDS.items():
        if name in sounds:
            sounds[name].set_volume(sfx_volume * base)

def set_music_volume(v):
    global music_volume
    music_volume = max(0.0, min(1.0, v))
    pygame.mixer.music.set_volume(music_volume)

def load_sounds():
    # so rapid cannon doesnt drop sounds
    pygame.mixer.set_num_channels(32)
    # call this in main to load all the sounds
    for name, (path, volume) in SOUNDS.items():
        try:
            s = pygame.mixer.Sound(path)
            s.set_volume(SFX_VOLUME * volume)
            sounds[name] = s
        except (FileNotFoundError, pygame.error):
            print(f"missing sound: {path}")

def play(name):
    s = sounds.get(name)
    if s:
        s.play()

def play_music(playlist, loop=False, fade_seconds = 0.8):
    global _current_playlist, _current_track, _fade_state, _fade_duration, _fade_timer, _pending_playlist, _pending_loop

    # ignore if playing or transitioning to the same playlist
    if playlist == _current_playlist or playlist == _pending_playlist:
        return

    # if nothing is playing or fade is, start immediately
    if not pygame.mixer.music.get_busy() or fade_seconds <= 0:
        _current_playlist = playlist
        _current_track = 0
        _pending_playlist = None
        if fade_seconds > 0:
            _fade_duration = fade_seconds
            _fade_timer = 0.0
            _fade_state = FadeState.IN
            start_track(loop, start_silent = True)
        else:
            _fade_state = None
            start_track(loop, start_silent = False)
        return


    
    # otherwise queue new track and start fade the current one out
    _pending_playlist = playlist
    _pending_loop = loop
    _fade_duration = fade_seconds / 2.0  # Half the time fading out, half fading in
    _fade_timer = _fade_duration
    _fade_state = FadeState.OUT


def start_track(loop=False, start_silent=False):
    track_path = _current_playlist[_current_track]
    try:
        pygame.mixer.music.load(track_path)
        # always set volume BEFORE calling .play() so there is zero audio pop
        pygame.mixer.music.set_volume(0.0 if start_silent else music_volume)
        pygame.mixer.music.play(-1 if loop else 0)
    except (FileNotFoundError, pygame.error):
        print(f"missing music: {track_path}")


def next_track():
    global _current_track
    if not _current_playlist:
        return

    _current_track = (_current_track + 1) % len(_current_playlist)
    start_track(loop = False)



def stop_music():
    global _current_playlist
    _current_playlist = None
    pygame.mixer.music.stop()

def update(dt):
    global _fade_state, _fade_timer, _current_playlist, _current_track, _pending_playlist

    if _fade_state == FadeState.OUT:
        _fade_timer -= dt
        if _fade_timer <= 0:
            # old song is silen so switch to new playlista and start fade in
            _current_playlist = _pending_playlist
            _current_track = 0
            _pending_playlist = None
            start_track(_pending_loop, start_silent = True)
            _fade_timer = 0.0
            _fade_state = FadeState.IN
        else:
            # smoothly lower volume 
            ratio = _fade_timer / _fade_duration
            pygame.mixer.music.set_volume(music_volume * ratio)

    elif _fade_state == FadeState.IN:
        _fade_timer += dt
        if _fade_timer >= _fade_duration:
            pygame.mixer.music.set_volume(music_volume)
            _fade_state = None
        else:
            # smoothly raise volume
            ratio = _fade_timer / _fade_duration
            pygame.mixer.music.set_volume(music_volume * ratio)