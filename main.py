#========================== IMPORTS =========================

import os
import sys
if sys.platform != "win32":                         # only run pulse audio when on linux
    os.environ["SDL_AUDIODRIVER"] = "pulseaudio"   
import random
import pygame
import datetime
import traceback
import platform


#-------- game systems ---------
import audio
from audio import menu_playlist, game_playlist
import viewport
from constants import *
from camera import camera
from world import world
from hit import Hit, HitKind, HitOutcome, HitResult
from logger import log_event, log_state
from debug import debug
from states import GameState
from sequence import Sequence, Beat
from tutorial import STEPS, trigger, pending
from hints import HintManager
from boss import BossFight, BossPhase
from runstate import RunState

#-------- game objects --------
from player import Player, DashState
from asteroid import Asteroid
from asteroidfield import AsteroidField
from cargodrone import CargoDrone
from shot import Shot
from shockwave import Shockwave
from explosion import Explosion
from pickups import Pickup
from upgrades import Upgrade
from score import ScoreKeeper, InitialsPrompt, ScoreRowButton, RunDetailCard
from cluster import Cluster
from portal import Portal
from derelict import DerelictShip
from spaceworm import SpaceWorm, BossWorm, AllyWorm, WormBossFight

#---------- UI --------------
from button import Button
from slider import Slider
from background import BackgroundLayer
from comms import hud_comms
from hud import (
    comms_rect, harry_panel, barry_panel, update_hud, kick_hud, PanelState,
    mouse_over_panel, open_panel_for, reset_hud,
)
from upgrades_shop import affordable_slots



#============================== MODULE-LEVEL HELPERS ================


def resolve_hit(source, target, run_state = None):
    # Connects any hit source to any target
    # source builds the Hit, target decides the result, source records it
    hit = source.make_hit()
    result = target.take_hit(hit)
    if result.outcome == HitOutcome.NOTHING:
        return result
    source.register_hit(target, result)
    source.already_hit.update(result.spawned)
    # deleted upgrade check to handle it in asteroids.py

    # adding counters and desc for destroyed outcomes depending what is destroyed
    if result.outcome is HitOutcome.DESTROYED:

        # player died
        if hasattr(target, "run_state"):
            cause = getattr(source, "death_label", "Unknown")
            target.run_state.record_death(cause)

        # asteroid destroyed
        if getattr(target, "counts_as_asteroid", False) and run_state is not None:
            run_state.record_asteroid_destroyed()

    return result

def draw_reticle(screen, pos):
    # Fallback circle reticle, drawn on top of reticle sprite
    if pos[1] >= PLAY_HEIGHT:
        return
    center = (int(pos[0]), int(pos[1]))
    pygame.draw.circle(screen, "white", center, 8, 1)


crash_context = {
    "state": "STARTING",
    "stack": [],
    "asteroids": 0,
    "player_pos": (0, 0),
    "panels_open": False,
    "dt": 0.0,
    "fps": 0.0,
    "os": platform.system(),  # Automatically logs 'Windows' or 'Linux'
}


def log_crash(exc_type, exc_value, exc_tb):
  # Don't log manual Ctrl+C exits in the terminal as game crashes
  if issubclass(exc_type, KeyboardInterrupt):
    sys.__excepthook__(exc_type, exc_value, exc_tb)
    return

  try:
    old_logs = ""
    if os.path.exists("crash_log.txt"):
      with open("crash_log.txt", "r", encoding="utf-8") as f:
        old_logs = f.read()

    with open("crash_log.txt", "w", encoding="utf-8") as f:
      f.write(
          f"-------------------- CRASH AT {datetime.datetime.now()}"
          " --------------------\n"
      )
      f.write(f"Game Context: {crash_context}\n\n")
      traceback.print_exception(exc_type, exc_value, exc_tb, file=f)
      f.write("\n" + old_logs)
  except Exception as log_err:
    print(f"Failed to write crash log: {log_err}", file=sys.stderr)

  sys.__excepthook__(exc_type, exc_value, exc_tb)


sys.excepthook = log_crash

    
def main():

    #================== SETUP ==============
 
    pygame.mixer.pre_init(44100, -16, 2, 256)
    pygame.init()
    
    font = pygame.font.Font("assets/fonts/future_earth.ttf", 36)
    hint_font = pygame.font.Font("assets/fonts/future_earth.ttf", 18)
    hints = HintManager()
    sequence = Sequence(camera)
    run_state = RunState()
    boss_fight_manager = None
    initials_prompt = None
    
    #---------- creating sprite groups ----------
    
    interactables = pygame.sprite.Group()
    portals = pygame.sprite.Group()
    derelictships = pygame.sprite.Group()
    clusters = pygame.sprite.Group()
    pickups = pygame.sprite.Group()
    shockwaves = pygame.sprite.Group()
    shots = pygame.sprite.Group()
    asteroids = pygame.sprite.Group()
    upgrades = pygame.sprite.Group()
    cargo_drones = pygame.sprite.Group()
    updatable = pygame.sprite.Group()
    drawable = pygame.sprite.Group()

    # specifying containers the class belongs to which adds any new objects too the assigned groups

    DerelictShip.containers = (derelictships, drawable, updatable, interactables)
    Portal.containers = (portals, interactables, updatable, drawable)
    Cluster.containers = (clusters, updatable, drawable)
    Pickup.containers = (pickups, drawable, updatable)
    Shockwave.containers = (shockwaves, updatable, drawable)
    Shot.containers = (shots, updatable, drawable)
    AsteroidField.containers = ()
    Asteroid.containers = (updatable, drawable, asteroids)
    Player.containers = (updatable, drawable)
    ScoreKeeper.containers = ()
    Explosion.containers = (drawable, updatable)
    Upgrade.containers = (upgrades, drawable, updatable)
    CargoDrone.containers = (drawable, updatable, cargo_drones)



    #================= HELPER FUNCTIONS =======================
    #      (local to main because they use the groups)

    def load_sprite(path: str):
        return pygame.image.load(path).convert_alpha()

    def slice_sheet(path, count = 5, size = 16):
        # cuts a horizontal sprite strip into "count" frames with "size" amount of pixels each frame
        sheet = load_sprite(path)
        return [sheet.subsurface(pygame.Rect(i * size, 0, size, size)) for i in range(count)]

    def clear_map():
        nonlocal initials_prompt, portal_timer
        for group in (
            updatable, drawable, interactables, cargo_drones, upgrades,
            asteroids, shots, shockwaves, clusters, pickups, portals
        ):
            group.empty()

        world.reset_base()
        camera.fit_world(instant=True)
        hud_comms.reset()
        reset_hud()
        harry_panel.reset()
        barry_panel.reset()
        hints.reset()
        pending.clear()
        initials_prompt = None
        portal_timer = 0.0

        if boss_fight_manager is not None:
            boss_fight_manager.end()

    def new_game():
        clear_map()
        fresh_run_state = RunState()
        fresh_field = AsteroidField()
        fresh_player = Player(world.width / 2, world.height / 2, PLAYER_RADIUS, fresh_run_state)
        fresh_score_keeper = ScoreKeeper()

        return fresh_field, fresh_player, fresh_score_keeper, fresh_run_state

    state_stack = []
    def push_state(new_state, keeper = None):
        nonlocal game_state, selected_entry, highscore_rows
        state_stack.append(game_state)       # save current state in a stack

        if game_state is GameState.GAME_OVER:     # stop hud shake after any switch from gameover
            reset_hud()

        if new_state is GameState.HIGHSCORES:   # generate the highscore buttons on gamestate change
            selected_entry = None
            highscore_rows = enter_highscores(keeper)
        game_state = new_state
    def pop_state():
        nonlocal game_state
        if state_stack:
            game_state = state_stack.pop()


    def trigger_game_over():
        nonlocal game_state, initials_prompt
        if game_state is GameState.GAME_OVER:
            return
        if score_keeper.is_top_10:
            initials_prompt = InitialsPrompt(score_keeper.is_new_record)
        else:
            initials_prompt = None
        game_state = GameState.GAME_OVER


    def event_triggered(name):
        # single place for event handling
        hints.on_event(name)                    # hints listen for events and show hints
        trigger(sequence, name, player)         # tutorial sequence listens for events and advances if the event is relevant

    #----------------- highscores -----------------
    # using a helper to generate the buttons when gamestate changes
    def enter_highscores(score_keeper):

        highscore_rows = []
        start_y = 150
        screen_center_x = SCREEN_WIDTH // 2
        row_width = 420
        row_height = 44
        spacing_y = 52
        col_gap = 40

        # Center both columns symmetrically around center_x
        left_col_x = screen_center_x - (col_gap // 2) - row_width
        right_col_x = screen_center_x + (col_gap // 2)

        for i, entry in enumerate(score_keeper.high_scores):
            col = i // 5   # 0 for #1-5 and 1 for #6-10
            row = i % 5    # vertical slot

            x = left_col_x if (i < 5) else right_col_x
            y = start_y + (row * spacing_y)



            # high light the run player just finished
            is_latest = (entry.get("id") == score_keeper.last_run_id)
            base_clr = "cyan" if is_latest else "gray"

            btn = ScoreRowButton(
                x = x,
                y = y,
                width = row_width,
                height = row_height,
                rank = i + 1,
                entry = entry,
                font = font,
                base_color = base_clr,
                hover_color = "white",
            )
            highscore_rows.append(btn)

        return highscore_rows

    selected_entry = None
    highscore_rows = []


    # create asteroid field now so it runs on the menu for background
    field = AsteroidField()

    #=================== WINDOW AND CLOCK ==========================
    camera.fit_world(instant=True)
    pygame.display.set_mode((SCREEN_WIDTH, SCREEN_HEIGHT), pygame.RESIZABLE)
    screen = pygame.Surface((SCREEN_WIDTH, SCREEN_HEIGHT)) # we draw here, viewport.present() scales it to the window
    clock = pygame.time.Clock()
    dt = 0.0
    fullscreen = False
    window_size = (SCREEN_WIDTH, SCREEN_HEIGHT)
    player = None
    dim = pygame.Surface((SCREEN_WIDTH, SCREEN_HEIGHT), pygame.SRCALPHA)
    portal_timer = 0.0                      # timer for during the game, used for portal spawn timing
    run_time = 0.0                          
    portal_spawned = False

    #===================== LOAD AUDIO ==================================
    #                  (after mixer init)
    SONG_END = pygame.USEREVENT + 1
    pygame.mixer.music.set_endevent(SONG_END)
    audio.load_sounds()
    audio.play_music(menu_playlist) # opening menu track

    #===================== LOAD SPRITES ================================
    #                 (must be after set mode)

    #-------- title -------------
    title_image = load_sprite("assets/sprites/title.png")

    #-------- backgrounds ---------
    background_default = load_sprite("assets/sprites/background_default.png")
    bg_far = BackgroundLayer(load_sprite("assets/sprites/background_1.png"), (-2, 1))
    bg_near = BackgroundLayer(load_sprite("assets/sprites/background_2.png"), (-8, 2))
    bg_images = [
        load_sprite("assets/sprites/background_1.png"),
        load_sprite("assets/sprites/background_2.png"),
    ]

    #---------- UI art -----------
    reticle_image = load_sprite("assets/sprites/reticle.png")
    reticle_image_armed = load_sprite("assets/sprites/reticle_2.png")
    reticle_cursor = load_sprite("assets/sprites/reticle_3.png")
    
    comms_image = load_sprite("assets/sprites/comms_panel.png")
    harry_panel.set_image(load_sprite("assets/sprites/harry_panel.png"))
    barry_panel.set_image(load_sprite("assets/sprites/barry_panel.png"))

    #---------- pickups ----------
    Pickup.scrap_sprite_lucky = load_sprite("assets/sprites/scrap_1.png")
    Pickup.scrap_sprites_rare = [
        load_sprite("assets/sprites/scrap_3.png"),
    ]
    Pickup.scrap_sprites_common = [
        load_sprite("assets/sprites/scrap_2.png"),
    ]

    Pickup.salvage_sprite_lucky = load_sprite("assets/sprites/salvage_3.png")
    Pickup.salvage_sprites_rare = [
        load_sprite("assets/sprites/salvage_2.png"),
    ]
    Pickup.salvage_sprites_common = [
        load_sprite("assets/sprites/salvage_1.png"),
    ]

    #---------- cargo drone (one sprite per health value 3=healthy) -------------------
    cargo_sprites = {}
    for h in (3, 2, 1):
        n = 4 - h # health 3 -> file 1, health 1 -> file
        try:
            cargo_sprites[h] = load_sprite(f"assets/sprites/cargo_drone_{n}.png")
        except FileNotFoundError:
            # fallback if file is missing
            cargo_sprites[h] = pygame.Surface((64, 64), pygame.SRCALPHA)
            fallback_color = "cyan" if h == 3 else ("yellow" if h == 2 else "orange")
            pygame.draw.ellipse(cargo_sprites[h], fallback_color, (0, 0, 100, 100))
                # specifying sprites
    CargoDrone.sprites = cargo_sprites

    #---------- cluster sprites (one sprite per health value 5=healthy) -------------------
    cluster_sprites = {}
    for h in (5, 4, 3, 2, 1):
        if h == 5 or h == 4:
            n = 1
        elif h == 3 or h == 2:
            n = 2
        else:
            n = 3
        try:
            cluster_sprites[h] = load_sprite(f"assets/sprites/cluster_{n}.png")
        except FileNotFoundError:
            # fallback if file is missing
            cluster_sprites[h] = pygame.Surface((64, 64), pygame.SRCALPHA)
            fallback_color = "cyan" if h == 3 else ("yellow" if h == 2 else "orange")
            pygame.draw.ellipse(cluster_sprites[h], fallback_color, (0, 0, 100, 100))
                # specifying sprites
    Cluster.sprites = cluster_sprites

    #--------- asteroids: list of variants per tier, random selected on spawn ---------------
    Asteroid.sprites = {
        0: [load_sprite("assets/sprites/asteroid_small_1.png"), load_sprite("assets/sprites/asteroid_small_2.png")],
        1: [load_sprite("assets/sprites/asteroid_medium_1.png")],
        2: [load_sprite("assets/sprites/asteroid_large_1.png"), load_sprite("assets/sprites/asteroid_large_2.png")],
        }

    #----------- ship thruster animation strips ----------
    Player.thruster_frames = {
        "start": slice_sheet("assets/sprites/ship_startup_1.png"),
        "run": slice_sheet("assets/sprites/ship_trail_1.png"),
        "stop": slice_sheet("assets/sprites/ship_stop_1.png"),
    }

    #----------- portal animation sheet --------------
    Portal.anim_frames = slice_sheet("assets/sprites/portal_sheet.png", 7,  128)

    #------------ Derelict ship animation sheet ---------
    DerelictShip.anim_frames = None

    #-------------- shots -----------------
    Shot.sprites = {
        "shot": load_sprite("assets/sprites/shot_1.png"),
        "laser_head": load_sprite("assets/sprites/laser_head_1.png"),
        # later will add "laser_trail": load_sprite("assets/laser_trail_1.png"),
    }



    # prints startup message
    print(f"Starting Asteroids with pygame version: {pygame.version.ver}")
    print(f"Screen width: {SCREEN_WIDTH}")
    print(f"Screen height: {SCREEN_HEIGHT}")


    #========================== GAME STATE =====================


    # Game State (possible: TITLE, MENU, TUTORIAL, PLAYING, PAUSED, GAME_OVER, SETTINGS)

    game_state = GameState.TITLE
    # drone initial timer
    drone_spawn_timer = DRONE_SPAWN_COOLDOWN
    # cluster initial timer
    cluster_spawn_timer = CLUSTER_SPAWN_COOLDOWN
    score_keeper = ScoreKeeper()

    #======================= MENU UI ================================
    #                 (on block per screen)
    btn_width, btn_height = 330, 50
    center_x = (SCREEN_WIDTH // 2) - (btn_width // 2)
    center_y = PLAY_HEIGHT // 2
    detail_card = RunDetailCard()


    #--------------- settings screen ---------------------
    music_slider = Slider(center_x - 60, 260, 360, "MUSIC", audio.music_volume)
    sfx_slider = Slider(center_x - 60, 340, 360, "SOUND", audio.sfx_volume)
    back_button = Button(center_x, 460, btn_width, btn_height, "Back", font, "darkgray", "cyan")
    
    #--------------- main menu ----------------
    play_button = Button(center_x, center_y - 100, btn_width, btn_height, "Commence", font, "darkgray", "cyan")
    menu_settings_button = Button(center_x, center_y - 30, btn_width, btn_height, "Settings", font, "darkgrey", "cyan")
    highscores_button = Button(center_x, center_y + 40, btn_width, btn_height, "Highscores", font, "darkgray", "cyan")   
    quit_button = Button(center_x, center_y + 110, btn_width, btn_height, "Quit", font, "darkgray", "cyan")
    menu_buttons = [play_button, menu_settings_button, highscores_button, quit_button]

    #----------------- game over -----------------------
    game_over_r = Button(center_x, center_y - 100, btn_width, btn_height, "Restart", font, "darkgray", "cyan")
    game_over_m = Button(center_x, center_y - 30, btn_width, btn_height, "Main Menu", font, "darkgray", "cyan")
    game_over_settings_button = Button(center_x, center_y + 110, btn_width, btn_height, "Settings", font, "darkgrey", "cyan")  
    game_over_buttons = [game_over_r, game_over_m, highscores_button, game_over_settings_button]


    #---------------- pause ------------------
    pause_m = Button(center_x, center_y + 10, btn_width, btn_height, "Main Menu", font, "darkgray", "cyan")
    pause_settings_button = Button(center_x, center_y + 80, btn_width, btn_height, "Settings", font, "darkgrey", "cyan")
    pause_resume = Button(center_x, center_y - 60, btn_width, btn_height, "Resume", font, "darkgray", "cyan")
    pause_buttons = [pause_m, pause_settings_button, pause_resume]

    #---------------- confirm ------------------
    decline = Button(center_x, center_y + 10, btn_width, btn_height, "Decline", font, "darkgray", "cyan")
    confirm = Button(center_x, center_y - 60, btn_width, btn_height, "Confirm", font, "darkgray", "cyan")
    confirm_buttons = [decline, confirm]

    #---------------- derelict choice --------------
    derelict_choice_confirm = Button(center_x, center_y + 10, btn_width, btn_height, "Assist", font, "darkgray", "cyan")
    derelict_choice_refuse = Button(center_x, center_y + 80, btn_width, btn_height, "Abandon", font, "darkgrey", "cyan")
    derelict_choice_buttons = [derelict_choice_confirm, derelict_choice_refuse]

    #---------------- boss choice ------------------
    boss_choice_confirm = Button(center_x, center_y + 10, btn_width, btn_height, "Leap of Faith", font, "darkgray", "cyan")
    boss_choice_refuse = Button(center_x, center_y + 80, btn_width, btn_height, "Play it Safe", font, "darkgrey", "cyan")
    boss_choice_buttons = [boss_choice_confirm, boss_choice_refuse]
    #---------------- boss prep ------------------
    boss_prep_confirm = Button(center_x, center_y - 30, btn_width, btn_height, "READY", font, "darkgray", "cyan")

    #============================ MAIN LOOP ===================================
    while True:
            log_state()
            crash_context["state"] = game_state.name
            crash_context["stack"] = [s.name for s in state_stack]
            crash_context["asteroids"] = len(asteroids)
            crash_context["panels_open"] = harry_panel.state and barry_panel.state

            if player is not None:
                crash_context["player_pos"] = (int(player.position.x), int(player.position.y))
            else:
                crash_context["player_pos"] = None

            

            #======================== EVENT HANDLING ======================

            for event in pygame.event.get():

                # audio loop for playlists
                if event.type == SONG_END:
                    audio.next_track()
                    

                if game_state in (GameState.PLAYING, GameState.BOSS) and not player.input_locked and event.type == pygame.KEYDOWN and event.key == pygame.K_LSHIFT:
                    player.try_dash()
                if game_state in (GameState.PLAYING, GameState.BOSS) and not player.input_locked and event.type == pygame.MOUSEBUTTONDOWN and event.button == 3:
                    player.press_mod()
                    if player.levels["DASH"] > 0:
                        event_triggered("dash_preview")

                if game_state in (GameState.PLAYING, GameState.BOSS) and event.type == pygame.MOUSEBUTTONDOWN:
                    hints.mouse_clicked(event.button)



                #------ convert window mouse positions to game-surface positions ------
                if event.type in (pygame.MOUSEBUTTONDOWN, pygame.MOUSEBUTTONUP, pygame.MOUSEMOTION):
                    event = pygame.event.Event(event.type, {**event.dict, "pos": viewport.to_game(event.pos)})
                if event.type == pygame.QUIT:
                        return

                #----- in-game panel clicks (shop buttons, slots, AUTO toggle) -------
                if game_state in (GameState.PLAYING, GameState.BOSS) and event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                    bought = harry_panel.handle_click(event.pos, player) or barry_panel.handle_click(event.pos, player)
                    if bought:
                        event_triggered(f"bought:{bought}")
                        sequence.notify(bought)

                #----- per-state mouse button clicks -------
                if game_state is GameState.TITLE:
                    if event.type == pygame.MOUSEBUTTONDOWN:
                        if event.button == 1:
                            game_state = GameState.MENU

                elif game_state == GameState.MENU:
                    if play_button.is_clicked(event):
                        # audio
                        audio.play_music(game_playlist)
                        # use helper to create new game
                        field, player, score_keeper, run_state = new_game()
                        # reset timer and change game state
                        drone_spawn_timer = DRONE_SPAWN_COOLDOWN
                        game_state = GameState.PLAYING
                        event_triggered("game_start")             
                        break
                    elif quit_button.is_clicked(event):
                        pygame.quit()
                        sys.exit()
                    elif menu_settings_button.is_clicked(event):
                        push_state(GameState.SETTINGS)
                    elif highscores_button.is_clicked(event):
                        push_state(GameState.HIGHSCORES, keeper = score_keeper)

                elif game_state == GameState.GAME_OVER:

                    if initials_prompt is not None:
                        confirmed_initials = initials_prompt.handle_event(event)
                        if confirmed_initials is not None:
                            score_keeper.save_run(confirmed_initials, run_state)
                            initials_prompt = None  # goes back to normal buttons

                    elif game_over_r.is_clicked(event):
                        # use helper to start new game
                        field, player, score_keeper, run_state = new_game()
                        drone_spawn_timer = DRONE_SPAWN_COOLDOWN
                        game_state = GameState.PLAYING
                        break
                    elif game_over_m.is_clicked(event):
                        # use helper to clear map
                        clear_map()
                        field = AsteroidField()
                        game_state = GameState.MENU
                        break
                    elif game_over_settings_button.is_clicked(event):
                        push_state(GameState.SETTINGS)
                    elif highscores_button.is_clicked(event):
                        push_state(GameState.HIGHSCORES, keeper = score_keeper)

                elif game_state == GameState.PAUSED:
                    if pause_m.is_clicked(event):
                        push_state(GameState.CONFIRM_QUIT)
                    elif pause_settings_button.is_clicked(event):
                        push_state(GameState.SETTINGS)
                    elif pause_resume.is_clicked(event):
                        pop_state()

                elif game_state == GameState.CONFIRM_QUIT:
                    if decline.is_clicked(event):
                        pop_state()
                    elif confirm.is_clicked(event):
                        # helper to clear map
                        clear_map()
                        field = AsteroidField()
                        state_stack.clear()
                        game_state = GameState.MENU
                        break

                elif game_state == GameState.SETTINGS:
                    if music_slider.handle_event(event):
                        audio.set_music_volume(music_slider.value)
                    if sfx_slider.handle_event(event):
                        audio.set_sfx_volume(sfx_slider.value)
                    if back_button.is_clicked(event):
                        pop_state()

                elif game_state is GameState.HIGHSCORES:
                    if selected_entry is not None:
                        if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                            if not detail_card.rect.collidepoint(event.pos):
                                selected_entry = None

                    for btn in highscore_rows:
                        if btn.is_clicked(event):
                            selected_entry = btn.entry
                            break

                elif game_state is GameState.TUTORIAL and event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                    if sequence.waiting:
                        bought = harry_panel.handle_click(event.pos, player) or barry_panel.handle_click(event.pos, player)
                        if bought:
                            event_triggered(f"bought:{bought}")
                            sequence.notify(bought)
                    else:
                        sequence.advance()

                elif game_state is GameState.DERELICT_CHOICE and event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                    if derelict_choice_confirm.is_clicked(event):
                        for ship in derelictships:
                            ship.kill()
                        print ("assist confirm")
                        game_state = GameState.PLAYING
                    elif derelict_choice_refuse.is_clicked(event):
                        game_state = GameState.PLAYING


                elif game_state is GameState.BOSS_CHOICE and event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                    if boss_choice_confirm.is_clicked(event):
                        # player chose to enter the portal and goes to BOSS_PREP state
                        world.enter_boss()
                        camera.fit_world(speed=0.8)
                        # re-center player
                        player.position = pygame.Vector2(world.width / 2, world.height / 2)
                        player.velocity = pygame.Vector2(0, 0)
                        portal.kill()  # remove the portal from the world
                        # clear leftover map cluuter once on transition (instead of every frame)
                        
                        # play audio
                        audio.play_music(audio.inspect_playlist, loop = True, fade_seconds = 1.0)              # smooth transition with fade
                        
                        for group in (cargo_drones, upgrades, asteroids, shots, shockwaves, clusters, pickups, portals):
                            for sprite in group:
                                sprite.kill()

                        game_state = GameState.BOSS_PREP
                    elif boss_choice_refuse.is_clicked(event):
                        # player chose to stay in the normal world and goes back to PLAYING state and resets the portal cooldown
                        portal.cooldown = PORTAL_COOLDOWN
                        game_state = GameState.PLAYING

                elif game_state is GameState.BOSS_PREP and event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                    # allow player to click on the panels to read the dialogue, and interact with the shop if they want to
                    harry_panel.handle_click(event.pos, player)
                    barry_panel.handle_click(event.pos, player)

                    if boss_prep_confirm.is_clicked(event):
                        # check and pop boss queue first as a guard
                        BossClass = run_state.pop_next_boss()
                        if BossClass is None:
                            game_state = GameState.PLAYING
                            continue
                        
                        # player is ready to enter the boss fight, so we go to ToDo:BOSS_FIGHT state and close panels
                        harry_panel.close_panel()
                        barry_panel.close_panel()
                        harry_panel.auto_timer = 0.0
                        barry_panel.auto_timer = 0.0

                        # spawn the boss and ally
                        ally_worm = AllyWorm(world.width * 0.5, world.height * 0.4, world)
                        boss_worm = BossWorm(world.width * 0.5, -500, world)           # spawn boss in offscreen above

                        boss_fight_manager = BossClass(camera, sequence, world)
                        boss_fight_manager.start(player, ally_worm, boss_worm)
                        run_state.start_boss_encounter(boss_fight_manager.boss_id)

                        game_state = GameState.BOSS


                elif game_state is GameState.BOSS:
                    if sequence.active:
                        # Let the player click or press space/enter to advance boss dialogue
                        # (Use whatever input call your GameState.TUTORIAL uses to advance sequence!)
                        if (event.type == pygame.MOUSEBUTTONDOWN and event.button == 1) or (
                            event.type == pygame.KEYDOWN and event.key in (pygame.K_SPACE, pygame.K_RETURN)
                        ):
                            sequence.advance()
                    elif event.type == pygame.KEYDOWN and event.key == pygame.K_f:
                        # Checks if in INSPECT phase and close enough to ally_worm -> starts INITIATE!
                        boss_fight_manager.interact()

                

                #------------------------ keyboard ---------------------------

                if event.type == pygame.KEYDOWN:

                    # continue to next state if in title
                    if game_state is GameState.TITLE:
                        game_state = GameState.MENU

                    debug.handle_key(event, player, game_state, field)  # debug injection F1 - F10 hotkeys

                    if debug.visible:
                        if event.key == pygame.K_c:
                            hud_comms.say("Test message for comms panel display. This message should wrap correctly and be displayed character by character. Still not sure if I will fix the issue of the text going of the screen or just make sure i dont render any long texts but that kind of sounds annoying. So i will probably just fix it.")

                        if event.key == pygame.K_t:
                            sequence.set_enabled()

                        if event.key == pygame.K_F12 and game_state is GameState.PLAYING:
                            beats = [
                                Beat("harry", "I am supposed to test the comms. Am I coming through the speaker", open_panel=True),
                                Beat("barry", "this one should only play once", open_panel=False, zoom = 3, key = "once"),
                            ]
                            sequence.start(beats, player)
                            if sequence.active:
                                game_state = GameState.TUTORIAL
                                open_panel_for(sequence.current.speaker)
                                            

                    if event.key == pygame.K_F11:   # fullscreen toggle (restore scale is buggy in WSL but works in native windows)
                        if not fullscreen:
                            window_size = pygame.display.get_surface().get_size()
                            pygame.display.set_mode((0, 0), pygame.FULLSCREEN)
                            fullscreen = True
                        else:
                            pygame.display.set_mode(window_size, pygame.RESIZABLE)
                            fullscreen = False
                        continue

                    if event.key == pygame.K_ESCAPE:    # pause / resume / back out of settings
                        if game_state in (GameState.PLAYING, GameState.BOSS, GameState.BOSS_PREP, GameState.BOSS_CHOICE):
                            push_state(GameState.PAUSED)
                        elif game_state in (GameState.PAUSED, GameState.SETTINGS, GameState.MENU):
                            pop_state()
                        elif game_state is GameState.HIGHSCORES:
                            if selected_entry is not None:
                                selected_entry = None
                            else:
                                pop_state()

                    if game_state == GameState.TUTORIAL:
                        if event.key == pygame.K_ESCAPE:
                            sequence.skip()
   
                    if game_state in (GameState.PLAYING, GameState.BOSS) and not player.input_locked:

                        if event.key == pygame.K_f:
                            result = player.try_interact(interactables, sequence)
                            if isinstance(result, GameState):
                                game_state = result

                        hints.key_pressed(event.key)
                        if event.key == pygame.K_1:
                            harry_panel.toggle()
                        elif event.key == pygame.K_2:
                            barry_panel.toggle()
                        elif event.key == pygame.K_TAB:
                            harry_panel.close_panel()
                            barry_panel.close_panel()


                    if game_state == GameState.GAME_OVER and event.key == pygame.K_r:     # quick restart on death
                        # use helper to start new game
                        field, player, score_keeper, run_state = new_game()
                        drone_spawn_timer = DRONE_SPAWN_COOLDOWN
                        game_state = GameState.PLAYING


                    if game_state is GameState.BOSS and event.key == pygame.K_m:
                        game_state = GameState.PLAYING
                        field, player, score_keeper, run_state = new_game()

            #======================= FRAME SETUP ===================================
            #                 (camera, background, cursor)

            camera.update(dt)  # runs in every state so zooms keep easing during pause and cutscenes
            screen.blit(background_default, (0, 0))
            bg_far.draw(screen)
            bg_near.draw(screen)
            audio.update(dt)

            mx, my = viewport.mouse_pos()
            



            #=================== DRAW THE WORLD ==================================
            #      (always, so objects stay visible when paused)
            screen.set_clip(pygame.Rect(0, 0, PLAY_WIDTH, PLAY_HEIGHT))
            for obj in drawable:
                obj.draw(screen)
            screen.set_clip(None)

            if boss_fight_manager is not None:
                boss_fight_manager.draw(screen)

            # draw hitboxes (debug)
            if debug.show_hitboxes:                         # F10 overlay
                debug.draw_hitboxes(screen, player, (
                    (asteroids, "red"),
                    (shockwaves, "orange"),
                    (cargo_drones, "cyan"),
                    (shots, "orange"),
                    (upgrades, "green")                 # ToDo: add pickup hitboxes here
                ))

            #============================ PER-STATE UPDATE and DRAW =======================

            #---------------------------- TITLE ------------------------------
            if game_state is GameState.TITLE:
                updatable.update(dt)      # asteroid field keeps moving
                field.update(dt, player, asteroids)
                bg_far.update(dt)
                bg_near.update(dt)

                title_w, title_h = title_image.get_size()
                title_img = pygame.transform.scale(title_image, (title_w * 2, title_h * 2))

                title_rect = title_img.get_rect(center=(SCREEN_WIDTH // 2, SCREEN_HEIGHT // 2))
                screen.blit(title_img, title_rect)



            #------------------------------ MENU -------------------------------
            if game_state is GameState.MENU:
                updatable.update(dt)      # asteroid field keeps moving
                field.update(dt, player, asteroids)
                bg_far.update(dt)
                bg_near.update(dt)

                menu_text = font.render("You'll Carry That Weight", True, "yellow")
                text_rect = menu_text.get_rect(center=(SCREEN_WIDTH // 2, center_y - 200))
                screen.blit(menu_text, text_rect)

                for button in menu_buttons:
                    button.draw(screen)
            #----------------------------- TUTORIAL -----------------------------
            elif game_state is GameState.TUTORIAL:
                sequence.update(dt)
                update_hud(dt, player)
                harry_panel.update_animation(dt)
                barry_panel.update_animation(dt)
                bg_far.update(dt)
                bg_near.update(dt)
                if GameState.BOSS in state_stack:
                    boss_fight_manager.draw(screen)
                
                if not sequence.active and sequence.dim_alpha < 1:
                    harry_panel.auto_timer = 0
                    barry_panel.auto_timer = 0
                    pop_state()
                    if not sequence.keep_panel_open:
                        harry_panel.close_panel()
                        barry_panel.close_panel()
                    

            #---------------------------- Derelict Choice --------------------------
            elif game_state is GameState.DERELICT_CHOICE:
                dim.fill((0, 0, 0, int(120)))
                screen.blit(dim, (0, 0))
                # no update so world freezes
                derelict_choice_text = font.render("A STRANGER IS STRANDED", True, "yellow")
                text_rect = derelict_choice_text.get_rect(center = (SCREEN_WIDTH // 2, center_y - 200))
                screen.blit(derelict_choice_text, text_rect)

                for button in derelict_choice_buttons:
                    button.draw(screen)

            #---------------------------- BOSS CHOICE -------------------------------
            elif game_state == GameState.BOSS_CHOICE:
                dim.fill((0, 0, 0, int(120)))
                screen.blit(dim, (0, 0))
                # nothing updates here, which freezes the world, panels and HUD
                boss_choice_text = font.render("THE BACKGROUND RADIATION IS CALLING", True, "yellow")
                text_rect = boss_choice_text.get_rect(center=(SCREEN_WIDTH // 2, center_y - 200))
                screen.blit(boss_choice_text, text_rect)

                for button in boss_choice_buttons:
                    button.draw(screen)


            #--------------------------- BOSS PREP ---------------------------
            elif game_state == GameState.BOSS_PREP:
                dim.fill((0, 0, 0, int(120)))
                screen.blit(dim, (0, 0))
                for panel in (harry_panel, barry_panel):
                    if panel.state is PanelState.CLOSED:
                        panel.state = PanelState.OPENING
                update_hud(dt, player)
                harry_panel.update_animation(dt)
                barry_panel.update_animation(dt)
                bg_far.update(dt)
                bg_near.update(dt)
                boss_prep_text = font.render("PREPARE FOR BATTLE", True, "yellow")
                text_rect = boss_prep_text.get_rect(center=(SCREEN_WIDTH // 2, center_y - 100))
                screen.blit(boss_prep_text, text_rect)
                boss_prep_confirm.draw(screen)

            #---------------------- BOSS --------------------------------
            elif game_state is GameState.BOSS:

                
                #---- update run time ----
                run_time += dt

                #---- turn off asteroids spawn ----
                field.active = False

                sequence.update(dt)
                player.dash_graze(asteroids)
                player.update_dash_preview(asteroids)
                update_hud(dt, player)                      # spring sway and shake targets
                hud_comms.update(dt)
                hud_comms.update_lights(dt, player, harry_panel, barry_panel)
                harry_panel.update(dt, player)              # animation + auto_buy + repair
                barry_panel.update(dt, player)
                bg_far.update(dt)
                bg_near.update(dt)
                hints.update(dt)     

                if not sequence.active:
                    updatable.update(dt)                # updates player and player shots
                    boss_fight_manager.update(dt)       # manages boss stages


                    # check if boss encounter is finished
                    if not boss_fight_manager.active:
                        # read boss_fight_manager flags to reconfigure next rounds ship
                        run_state.record_boss_result(boss_fight_manager.boss_id, boss_fight_manager.result)
                        boss_fight_manager = None

                        world.reset_base()
                        camera.fit_world(speed=1.5)

                        # center player
                        player.position = pygame.Vector2(world.width / 2, world.height / 2)
                        player.velocity = pygame.Vector2(0, 0)

                        player.input_locked = False
                        field.active = True
                        field.intesity += 0.1
                        field.enable_dynamic_modes()
                        game_state = GameState.PLAYING

                

                if sequence.active:
                    if state_stack == [] or state_stack[-1] is not GameState.TUTORIAL:
                        push_state(GameState.TUTORIAL)

                if boss_fight_manager is not None and boss_fight_manager.phase in (BossPhase.FIGHT, BossPhase.RESOLVE):
                    active_worms = [w for w in (boss_fight_manager.boss, boss_fight_manager.ally) if w is not None and w.health > 0]

                    for worm in active_worms:
                        for shot in shots:
                            if shot.can_hit(worm) and worm.collides_with(shot):
                                result = resolve_hit(shot, worm)
                                score_keeper.add_points(result.points)
                                break
                        # skip collision if grav dash
                        if player.dash_state is DashState.DASHING and player.dash_gravitron:
                            continue
                        if worm.collides_with_player(player) and not debug.god_mode and boss_fight_manager.phase is not BossPhase.RESOLVE:
                            result = resolve_hit(worm, player)

                            if result.outcome is HitOutcome.NOTHING:      # player i frames active
                                continue

                            if result.outcome is HitOutcome.CHIPPED:
                                log_event("player_hit")
                                audio.play("player_hit")
                                kick_hud(player.position - worm.position)

                            elif result.outcome is HitOutcome.DESTROYED:
                                log_event("player_destroyed")
                                Explosion(player.position)
                                audio.play("player_death")
                                kick_hud(player.position - worm.position)
                                player.kill()
                                trigger_game_over()
                                break


            #----------------------------- PLAYING -------------------------------
            elif game_state is GameState.PLAYING:

                # turn back on asteroid field
                field.active = True

                #---- update run time ----
                run_time += dt

                # ---- updates ----
                if debug.no_spawns:
                    field.spawn_timer = 0

                updatable.update(dt)
                field.update(dt, player, asteroids)
                player.dash_graze(asteroids)
                player.update_dash_preview(asteroids)
                update_hud(dt, player)                      # spring sway and shake targets
                hud_comms.update(dt)
                hud_comms.update_lights(dt, player, harry_panel, barry_panel)
                harry_panel.update(dt, player)              # animation + auto_buy + repair
                barry_panel.update(dt, player)
                bg_far.update(dt)
                bg_near.update(dt)
                hints.update(dt)

                # ---- updates check for fire on tutorials ----
                if harry_panel.auto_bought or barry_panel.auto_bought:
                    event_triggered("auto_buy")

                if player.overheated and player.heat <= 0.9:
                    event_triggered("cannon_heat")

                if player.dash_state is DashState.COOLDOWN:
                    event_triggered("first_dash")

                for panel in (harry_panel, barry_panel):
                    for key in panel.purchases:
                        event_triggered(f"bought:{key}")
                    panel.purchases.clear()

                #---- checks for hints ----
                for hint in sequence.released_hints:
                    hints.show(hint)
                
                #---- updates check for pending ----
                if pending and not sequence.active:
                    key = pending.pop(0)
                    sequence.start(STEPS[key], player)
                    if sequence.active:
                        push_state(GameState.TUTORIAL)

                #---- interactables check prox ----
                for obj in interactables:
                    if player is not None:
                        obj.check_proximity(player.position)

                # ---- check for portal spawn ----
                
                # 1. First-time onboarding portal (runs only once per run)
                if not field.dynamic_enabled:
                    portal_timer += dt
                    if (
                        portal_timer >= PORTAL_MIN_SPAWN_TIME
                        and player.levels["LASER"] > 0
                        and player.levels["DASH"] > 0
                        and run_state.has_next_boss()
                    ):
                        event_triggered("portal_spawned")
                        portal = Portal(random.uniform(150, world.width - 150), random.uniform(150, world.height - 150))
                        field.enable_dynamic_modes()  # Hands control over to dynamic phases

                if field.dynamic_enabled and len(portals) == 0 and len(interactables) == 0:
                    if field.consume_encounter():
                        options = run_state.get_available_encounters()
                        if options:
                            picked = random.choice(options)

                            if picked == "BOSS_PORTAL":
                                event_triggered("portal")
                                Portal(random.uniform(150, world.width - 150), random.uniform(150, world.height - 150))


                # ---- cargo drone spawning (max one at a time) ----
                if len(cargo_drones) < 1:
                    drone_spawn_timer -= dt
                if drone_spawn_timer <= 0:
                    # random spawn and capped number
                    if len(cargo_drones) < 1:
                        spawn_x = random.choice([0, world.width])
                        spawn_y = random.uniform(0, world.height)
                        CargoDrone(spawn_x, spawn_y, radius = DRONE_RADIUS,)     
                    drone_spawn_timer = DRONE_SPAWN_COOLDOWN

                # ---- cluster spawning (max one at a time) ----
                if len(clusters) < 1:
                    cluster_spawn_timer -= dt
                if cluster_spawn_timer <= 0:
                    # random spawn and capped number
                    if len(clusters) < 1:
                        spawn_x = random.choice([0, world.width])
                        spawn_y = random.uniform(0, world.height)
                        Cluster(spawn_x, spawn_y, radius = CLUSTER_RADIUS,)
                    cluster_spawn_timer = CLUSTER_SPAWN_COOLDOWN     

                # ---- shots vs drones ----
                for drone in cargo_drones:
                    for shot in shots:
                        if shot.can_hit(drone) and shot.collides_with(drone):
                            log_event("cargo_drone_hit")
                            result = resolve_hit(shot, drone)
                            score_keeper.add_points(result.points)
                            break

                # ---- shots vs clusters ----
                for cluster in clusters:
                    for shot in shots:
                        if shot.can_hit(cluster) and shot.collides_with(cluster):
                            log_event("cluster_hit")
                            result = resolve_hit(shot, cluster)
                            if result.outcome is HitOutcome.BLOCKED:
                                audio.play(f"blocked_shot_{random.randint(1, 3)}")
                            score_keeper.add_points(result.points)
                            break

                # ---- asteroids vs player ----
                # seperate() runs first so the ship never overlaps a rock, even in god mode
                for obj in asteroids:
                    if player.dash_state is DashState.DASHING and player.dash_gravitron: # grav dash goes thru asteroids
                        continue
                    touched = player.separate(obj)
                    if touched and not debug.god_mode:   
                        event_triggered("first_hit")           
                        result = resolve_hit(obj, player)
                        if result.outcome is HitOutcome.NOTHING:        # still invulnerable
                            continue        

                        if result.outcome is HitOutcome.CHIPPED:       
                            log_event("player_hit")
                            audio.play("player_hit")
                            kick_hud(player.position - obj.position)    # panels rattle away from the rock


                        if result.outcome is HitOutcome.DESTROYED:      # hull reached 0
                            log_event("player_destroyed")
                            Explosion(player.position)
                            audio.play("player_death")
                            kick_hud(player.position - obj.position)
                            player.kill()
                            trigger_game_over()
                            break

                # ---- portal vs player ----
                for portal in portals:
                    if player.collides_with(portal) and portal.cooldown <= 0:
                        log_event("portal_touched")
                        game_state = GameState.BOSS_CHOICE 


                # ---- pickups (old upgrades, then scrap/salvage) ----
            
                for upgrade in upgrades:                    # ToDo: old system, may reuse later
                    if player.collides_with(upgrade):
                        log_event(f"upgrade_collected_{upgrade.kind}")
                        upgrade.apply_to_player(player)
                        upgrade.kill()
                        break

                
                for pickup in pickups:
                    if player.collides_with(pickup):
                        log_event(f"{pickup.kind}_collected")
                        audio.play(f"scrap_{random.randint(1, 11)}")
                        pickup.apply_to_player(player)
                        if pickup.kind == "SCRAP":
                            event_triggered("first_scrap")
                        if pickup.kind == "SALVAGE":
                            event_triggered("first_salvage")
                        hud_comms.alert(f"+{pickup.amount} {pickup.kind}")
                        pickup.kill()
                        break

                # ---- weapons vs targets ----
                
                    # shots (cannon + laser) vs asteroids
                for obj in asteroids:
                    for shot in shots:
                        if shot.can_hit(obj) and shot.collides_with(obj):
                            log_event("asteroid_shot")
                            result = resolve_hit(shot, obj, run_state)
                            if result.outcome is HitOutcome.CHIPPED:
                                audio.play(f"asteroid_chipped_{random.randint(1, 3)}")
                            if result.outcome is HitOutcome.DESTROYED:
                                audio.play("asteroid_break_apart")
                            score_keeper.add_points(result.points)
                            if shot.kind is HitKind.LASER:
                                event_triggered("laser")
                            break

                # shockwave vs asteroids and drones (list() because fragments spawn mid-loop)
                for wave in shockwaves:
                    for obj in list(asteroids):
                        if obj not in wave.already_hit and wave.collides_with(obj):
                            result = resolve_hit(wave, obj, run_state)
                            score_keeper.add_points(result.points)
                            wave.already_hit.add(obj)
                    for drone in cargo_drones:
                        if drone not in wave.already_hit and wave.collides_with(drone):
                            result = resolve_hit(wave, drone)
                            score_keeper.add_points(result.points)
                    for cluster in clusters:
                        if cluster not in wave.already_hit and wave.collides_with(cluster):
                            result = resolve_hit(wave, cluster)
                            score_keeper.add_points(result.points)



            #--------------------------------- GAME OVER ---------------------------------------
            elif game_state == GameState.GAME_OVER:
                updatable.update(dt)    # explosion particles keep moving
                field.update(dt, player, asteroids)
                hud_comms.update(dt)

                # update and draw initials prompt
                if initials_prompt is not None:
                    initials_prompt.update(dt)
                    initials_prompt.draw(screen)

                else:
                    # draw game over overlay text if initials prompt is not up
                    menu_text = font.render("MAYDAY! MAYDAY! MAYDAY!", True, "red")
                    text_rect = menu_text.get_rect(center=(SCREEN_WIDTH // 2, PLAY_HEIGHT // 2 - 200))
                    score_text = font.render(f"Final Score: {score_keeper.score}", True, "white")
                    score_rect = score_text.get_rect(center=(SCREEN_WIDTH // 2, text_rect.bottom + 30))
                    screen.blit(menu_text, text_rect)
                    screen.blit(score_text, score_rect)

                    for button in game_over_buttons:
                        button.draw(screen)

            #---------------------------------- High Scores -----------------------------
            elif game_state is GameState.HIGHSCORES:
                updatable.update(dt)      # asteroid field keeps moving
                field.update(dt, player, asteroids)
                bg_far.update(dt)
                bg_near.update(dt)

                title = font.render("High Scores", True, "cyan")
                title_rect = title.get_rect(center = (SCREEN_WIDTH // 2, PLAY_HEIGHT // 2 - 300))
                screen.blit(title, title_rect)
                hint = hint_font.render("Press ESC to go back", True, "lightgray")
                hint_rect = hint.get_rect(center = (SCREEN_WIDTH // 2, PLAY_HEIGHT // 2 - 250))
                screen.blit(hint, hint_rect)
                if highscore_rows == []:
                    empty_text = font.render("No runs recorded", True, "white")
                    empty_rect = empty_text.get_rect(center = (SCREEN_WIDTH // 2, PLAY_HEIGHT // 2))
                    screen.blit(empty_text, empty_rect)
                else:
                    for btn in highscore_rows:
                        btn.draw(screen)

                if selected_entry is not None:
                    dim.fill((0, 0, 0, 175))
                    screen.blit(dim, (0, 0))
                    detail_card.draw(screen, selected_entry)


            #--------------------------------- PAUSED ------------------------------------
            elif game_state == GameState.PAUSED:
                # nothing updates here, which freezes the world, panels and HUD
                pause_text = font.render("PAUSED - Press ESC to Resume", True, "yellow")
                text_rect = pause_text.get_rect(center=(SCREEN_WIDTH // 2, center_y - 200))
                screen.blit(pause_text, text_rect)

                for button in pause_buttons:
                    button.draw(screen)

            #------------------------------- CONFIRM --------------------------------------
            elif game_state == GameState.CONFIRM_QUIT:
                warning_text_1 = font.render("WARNING. All progress will be lost.", True, "red")
                warning_text_2 = font.render("Do you want to continue?", True, "red")
                text_rect_1 = warning_text_1.get_rect(center=(SCREEN_WIDTH // 2, center_y - 200))
                text_rect_2 = warning_text_2.get_rect(center=(SCREEN_WIDTH // 2, center_y - 160))
                screen.blit(warning_text_1, text_rect_1)
                screen.blit(warning_text_2, text_rect_2)

                for button in confirm_buttons:
                    button.draw(screen)

            #------------------------------- SETTINGS -------------------------------------
            elif game_state == GameState.SETTINGS:
                if state_stack[-1] == GameState.MENU:
                    updatable.update(dt)
                    field.update(dt, player, asteroids)
                title = font.render("Settings", True, "white")
                screen.blit(title, title.get_rect(center = (SCREEN_WIDTH // 2, 180)))
                music_slider.draw(screen)
                sfx_slider.draw(screen)
                back_button.draw(screen)


            #================================= OVERLAYS ==================================
            #                (debug text, reticle, HUD (drawn last, on top))

            for obj in interactables:
                obj.draw_prompt(screen)

            #--- tutorial dimmer ---
            sequence.draw_dim(screen, dim)
            #--- hint ---
            if game_state is GameState.PLAYING:
                hints.draw(screen)

            # runtime tracker
            if game_state in (GameState.PLAYING, GameState.BOSS):
                run_state.update(dt)

            # score keeper
            score_keeper.draw(screen, run_state)

            debug.draw(screen, player,
                       {"asteroids": asteroids, "drones": cargo_drones,
                        "shots": shots, "upgrades": upgrades},
                        clock, field, sequence)


            if game_state is not GameState.TITLE:
                hud_comms.draw(screen, comms_rect, comms_image, player, harry_panel, barry_panel)
            harry_panel.draw(screen, player)
            barry_panel.draw(screen, player)

        
            if game_state is GameState.TUTORIAL and sequence.bubble:
                panel, pos = (harry_panel, H_SPEAKER_POS) if sequence.current.speaker == "harry" else (barry_panel, B_SPEAKER_POS)
                if panel.drawn_rect is not None:
                    anchor = (panel.drawn_rect.x + pos[0], panel.drawn_rect.y + pos[1])
                    sequence.bubble.draw(screen, anchor, panel.rect)

                    
            over_panel = mouse_over_panel((mx, my))
            if game_state is GameState.PLAYING and over_panel:
                cursor, hot = reticle_cursor, HAND_HOTSPOT      # fingertip pixel, in screen pixels
            elif game_state is GameState.TUTORIAL and sequence.waiting:
                cursor, hot = reticle_cursor, HAND_HOTSPOT   
            elif game_state is GameState.BOSS_CHOICE or game_state is GameState.BOSS_PREP:
                cursor, hot = reticle_cursor, HAND_HOTSPOT  
            else:
                cursor, hot = reticle_image, (reticle_image.get_width() // 2, reticle_image.get_height() // 2)
            if cursor:
                screen.blit(cursor, (mx - hot[0], my - hot[1]))
            pygame.mouse.set_visible(cursor is None)


            #================================ PRESENT ===================================
            #                        (scale to window and show)
            viewport.present(screen)
            pygame.display.flip()
            dt=clock.tick(60)/1000

            crash_context["dt"] = round(dt, 4)
            crash_context["fps"] = round(clock.get_fps(), 1)
            

if __name__ == "__main__":
    main()

