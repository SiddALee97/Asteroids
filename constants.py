
#----------------------- WORLD CONSTANTS -----------------------#
SCREEN_WIDTH = 1280
SCREEN_HEIGHT = 720
WORLD_BASE_SCALE = 1.5
BOSS_WORLD_SCALE = 3.5
LINE_WIDTH = 2
BG_FAR_SPEED = ()
BG_NEAR_SPEED = ()
MUSIC_VOLUME = 0.20
SFX_VOLUME = 0.5
INTERACT_RANGE = 60

#----------------------- HUD CONSTANTS --------------------------#

PLAY_WIDTH = SCREEN_WIDTH
PLAY_HEIGHT = SCREEN_HEIGHT
HUD_MARGIN = 25
HUD_LEAN_PIXELS = 50     # max sideways sway from turning
HUD_ACCEL_PIXELS = 5    # max shove from thrust / bumps
HUD_SWAY_PIXELS = 3     # idle drift anim
HUD_HIT_KICK = 100        # extra pixels on hit
HUD_SHAKE_PIXELS = 40
HUD_SHAKE_TIME = 0.5
COMMS_STIFFNESS = 10      # for the spring of the hud sway snappier is higher
COMMS_DAMPING = 10         # lower damping is more wobble
HUD_DEPTH_COMMS = 0.5
HUD_DEPTH_HARRY = 1.0
HUD_DEPTH_BARRY = 1.0
HUD_INWARD_SCALE = 0.5
TUTORIAL_TEXT_SPEED = 75.0
BEAT_DIM = 150
HAND_HOTSPOT = (12, 10)
ALERT_TIME = 1.5
ALERT_MAX = 3
HINT_LINGER = 3
HINT_FADE = 0.8
HINT_Y = 40



#----------------------- COMMS CONSTANTS -----------------------#
COMMS_WIDTH = 420
COMMS_HEIGHT = 132
COMMS_SCREEN_RECT = (34, 16, 352, 100)
COMMS_CHARS_PER_SECOND = 30.0
COMMS_HOLD_TIME = 3.0
COMMS_SPRITE_SCALE = 2.0
COMMS_LIGHTS = ((400, 72, 8, 8), (400, 90, 8, 8), (400, 108, 8, 8))
LIGHT_BLINK_INVUL = 6.0  # blinks per second
LIGHT_BLINK_SLOW = 0.5
LIGHT_BLINK_FAST = 6.0

#----------------------- PANEL CONSTANTS -----------------------#
HARRY_STIFFNESS = 20
HARRY_DAMPING = 3
H_PANEL_WIDTH = 300
H_PANEL_HEIGHT = 400
H_SLOT_RECTS =((32, 260, 78, 22),(158, 260, 78, 22), (32, 292, 78, 22), (158, 292, 78, 22))
H_SCREEN_RECT = (32, 56, 236, 178)
H_LIGHT_RECTS = ((118, 260, 24, 22), (244, 260, 24, 22), (118, 292, 24, 22), (244, 292, 24, 22))
H_AUTO_RECT = (18, 348, 40, 36)
H_SPEAKER_POS = (256, 354)
BARRY_STIFFNESS = 20
BARRY_DAMPING = 3
B_PANEL_WIDTH = 300
B_PANEL_HEIGHT = 400
B_SLOT_RECTS =((64, 260, 78, 22), (190, 260, 78, 22), (64, 292, 78, 22), (190, 292, 78, 22))
B_SCREEN_RECT = (32, 56, 236, 178)
B_LIGHT_RECTS = ((32, 260, 24, 22), (158, 260, 24, 22), (32, 292, 24, 22), (158, 292, 24, 22))
B_AUTO_RECT = (242, 348, 40, 36)
B_SPEAKER_POS = (42, 354)
PANEL_SLIDE_TIME = 0.25   # lower is faster
PANEL_BOOT_TIME = 0.7
PANEL_CLOSE_TIME = 0.10
PANEL_BOTTOM_GAP = 100
PANEL_OPEN_TIME_SCALE = 0.25   # how much the auto buy timer slows down if panel is open
PANEL_IDLE_TIME = 8.0          # the timer for auto buy
PANEL_PULSE_SPEED = 3.0
REPAIR_TIME = 10.0
REPAIR_COST = 4
REPAIR_RUSH_COST = 8

#----------------------- PLAYER CONSTANTS -----------------------#
PLAYER_RADIUS = 20
PLAYER_START_ROTATION = 180
PLAYER_TURN_SPEED = 300
PLAYER_SPEED = 200
PLAYER_REVERSE_MULT = 0.5 # mult speed going backwards
SHIP_SPRITE_SCALE = 2.0 # on screen size mult for ship sprite
PLAYER_HITBOX_SCALE = 1.1
PLAYER_HITBOX_WIDTH = 1.4
THRUSTER_FRAME_TIME = 0.125   # seconds per frame
THRUSTER_OFFSET = 41         # world units behind ship center   
PLAYER_START_HULL = 5
PLAYER_MASS = 20
PLAYER_INVULNERABILITY_TIME = 1.5
RAM_DAMAGE_CAP = 100
PLAYER_CONTACT_RADIUS = 26
SHIELD_BOUNCE = 0.1  


#----------------------- ASTEROID CONSTANTS -----------------------#
ASTEROID_SCORES = (5, 10, 15)
ASTEROID_HEALTHS = (1, 2, 3) # scores sizes and healths have to be the same tuple length
ASTEROID_SIZES = (28, 42, 56)
ASTEROID_SPAWN_TIERS = 3
ASTEROID_MIN_RADIUS = max(ASTEROID_SIZES)
ASTEROID_KINDS = 3
ASTEROID_SPAWN_RATE_SECONDS = 5.0    # in seconds so higher is slower
ASTEROID_SPAWN_RATE_SCALE = 0.87   # how much the spawn rate increases every ASTEROID_SPAWN_SCALE_TIMER seconds
ASTEROID_SPAWN_SCALE_TIMER = 15 
ASTEROID_MAX_RADIUS = ASTEROID_MIN_RADIUS * ASTEROID_KINDS
ASTEROID_MAX_SPEED = 400
ASTEROID_MASS_EXPONENT = 1 
ASTEROID_SPRITE_SCALE = 2.0
ASTEROID_SPIN_RANGE = 60  # max degrees per second
ASTEROID_CONTACT_DAMAGE = (1, 2, 3) # damage for each tier as a tuple, must be same length as asteroid tiers

#----------------------- CLUSTER -----------------------#
CLUSTER_SPAWN_COOLDOWN = 45
CLUSTER_SCORE = 50
CLUSTER_SPRITE_SCALE = 1.5
CLUSTER_RADIUS = 56

#----------------------- CARGO DRONE -----------------------#
DRONE_SPAWN_COOLDOWN = 15
DRONE_SCORE = 20
DRONE_SPRITE_SCALE = 1.25
DRONE_RADIUS = 25

#----------------------- SALVAGE / SCRAP ------------------------#

STANDARD_DROP_TABLE = [1, 1, 1, 2, 2]
RARE_DROP_TABLE = [1, 1, 1, 2, 5]
SPECIAL_DROP_TABLE = [2, 2, 3, 5, 5]
SCRAP_DROP_CHANCE = (0.10, 0.15, 0.25) # one per tier, same length as len(asteroid_sizes)
SCRAP_DROP_TABLES = (STANDARD_DROP_TABLE, RARE_DROP_TABLE, SPECIAL_DROP_TABLE) # which table does each tier pull from


#----------------------- UPGRADES ------------------------------#

SPEED_BONUS = (0, 40, 80, 120, 160) # 4 purchases -> 5 entries
HULL_BONUS = (0, 1, 2, 3)


#----------------------- WEAPON CONSTANTS -----------------------#
PLAYER_SHOOT_SPEED = 500
PLAYER_SHOOT_COOLDOWN_SECONDS = 0.3
SHOT_RADIUS = 5
MAX_WEAPON_LEVEL = 5
FORCE_SCALE = 20
CANNON_HEAT_PER_SHOT = 0.045    
CANNON_COOL_DELAY = 0.4
CANNON_COOL_RATE = 0.5
CANNON_OVERHEAT_COOL_RATE = 0.12
CANNON_RESUME_HEAT = 0.2
COOL_RUSH_COST = 4

#----------------------- SHOT CONSTANTS -----------------------#

SHOT_SPRTIE_SCALE = 2.0 


#----------------------- LASER CONSTANTS -----------------------#
LASER_GENERATIONS = (0, 1, 1, 2, 2, 3)
LASER_COOLDOWN_MULT = 4.0
LASER_BASE_DAMAGE = 2
LASER_DAMAGE_PER_LEVEL = 1
LASER_SPEED_PER_LEVEL = 0.45
LASER_MAX_SPEED_MULT = 3.0  # cap so cant skip over small targets: 2.5
LASER_TRAIL_LENGTH = 45  # length of drawn streak in world units
LASER_TRAIL_PER_LEVEL = 15
LASER_FORCE = (0, 100, 100, 100, 150, 175)  # force applied to asteroids when hit by laser
TURRET_LENGTH = 45
TURRET_WIDTH = 6
TURRET_TURN_SPEED = 300

#----------------------- SHOCKWAVE CONSTANTS -----------------------#
SHOCKWAVE_SPLITS = (0, 1, 2, 3, 4, 5)
SHOCKWAVE_COOLDOWN_MULT = 6.0
SHOCKWAVE_DAMAGE = (0, 1, 1, 1, 2, 3)
SHOCKWAVE_FORCE = (0, 400, 450, 500, 550, 600) # force applied to asteroids when hit by shockwave
FORCE_FALLOFF_FLOOR = 0.25 

#------------------------ ABILITIES ------------------------------#
DASH_DISTANCE_PER_LEVEL = 100
DASH_DISTANCE = 160
DASH_TIME = 0.12
DASH_COOLDOWN = 2.0
DASH_MOD_WINDOW = 0.25
GRAV_GRAZE_RANGE = 20
GRAV_CHARGE = (0.5, 1.0, 2.0)  # seconds of refund per tier 
GRAV_DASH_BONUS = [50, 100, 150]
GRAV_DASH_MAX = 350
GRAV_DASH_LAND_BUFFER = 24
DASH_FLASH_TIME = 0.6

#----------------------- BOSS CONSTANTS -----------------------#
PORTAL_MIN_SPAWN_TIME = 210                     # seconds before the first portal can spawn
PORTAL_MIN_UPGRADES = 3                        # min upgrades sum before the first portal can spawn
PORTAL_LIFETIME = 30.0                          # seconds before the portal closes
PORTAL_RADIUS = 100                             # radius of the portal
PORTAL_COOLDOWN = 15.0                         # seconds before the portal is armed again after closing
WORMRAGE_MULT = 2.0                            # velocity mult for bossworm
ALLY_SPEED = 700
ALLY_TELE_DELAY = 1.75
BOSS_WORM_SPEED = 700

#----------------------- DERELICT SHIPS -----------------------#
DERELICT_SHIP_RADIUS = 64
DERELICT_LIFETIME = 15.0