from hit import HitKind, HitResult, HitOutcome
from camera import camera
from world import world
from shockwave import Shockwave
from constants import (
    PLAYER_INVULNERABILITY_TIME, PLAYER_SPEED, PLAYER_START_HULL,
    PLAYER_TURN_SPEED, PLAYER_SHOOT_COOLDOWN_SECONDS, PLAYER_SHOOT_SPEED,
    PLAYER_RADIUS, SHOCKWAVE_COOLDOWN_MULT, SHOCKWAVE_FORCE, SHOCKWAVE_SPLITS, 
    SHOCKWAVE_DAMAGE, LASER_FORCE, LASER_GENERATIONS, LASER_BASE_DAMAGE, 
    LASER_DAMAGE_PER_LEVEL, LASER_SPEED_PER_LEVEL, LASER_MAX_SPEED_MULT, 
    LASER_TRAIL_LENGTH, LASER_TRAIL_PER_LEVEL, LASER_COOLDOWN_MULT, 
    TURRET_LENGTH, TURRET_TURN_SPEED, SHIP_SPRITE_SCALE, 
    PLAYER_HITBOX_SCALE, PLAYER_HITBOX_WIDTH, THRUSTER_FRAME_TIME, THRUSTER_OFFSET, 
    ASTEROID_MAX_SPEED, SHIELD_BOUNCE, PLAYER_REVERSE_MULT, SPEED_BONUS, HULL_BONUS,
    CANNON_COOL_RATE, CANNON_HEAT_PER_SHOT, CANNON_RESUME_HEAT, CANNON_COOL_DELAY, CANNON_OVERHEAT_COOL_RATE,
    DASH_DISTANCE, DASH_TIME, DASH_COOLDOWN, DASH_MOD_WINDOW, GRAV_GRAZE_RANGE, GRAV_CHARGE,
    DASH_DISTANCE_PER_LEVEL, GRAV_DASH_BONUS, DASH_FLASH_TIME, GRAV_DASH_MAX, GRAV_DASH_LAND_BUFFER,
    PLAYER_START_ROTATION,
)

from shot import Shot
from circleshape import CircleShape
import pygame
import math
import viewport
from enum import Enum, auto
from ships import BARRY_SLOTS, HARRY_SLOTS
from hud import mouse_over_panel
import audio

class Thruster(Enum):
    OFF = auto()
    STARTUP = auto()
    RUNNING = auto()
    SHUTDOWN = auto()

THRUSTER_NEXT = {
    Thruster.STARTUP: Thruster.RUNNING,
    Thruster.RUNNING: Thruster.RUNNING,
    Thruster.SHUTDOWN: Thruster.OFF,
}

class DashState(Enum):
    READY = auto()
    DASHING = auto()
    COOLDOWN = auto()

def point_segment_distance(p, a, b): 
    ab = b - a
    lenghth_squared = ab.length_squared()
    if lenghth_squared == 0:
        return p.distance_to(a)
    t = max(0.0, min(1.0, (p - a).dot(ab) / lenghth_squared))
    return p.distance_to(a + ab * t)


class Player(CircleShape):
    def __init__(self, x: float, y: float, radius: float, run_state):
        super().__init__(x, y, radius)
        self.rotation = PLAYER_START_ROTATION
        self.cdt = 0


        self.turret_image = pygame.image.load("assets/sprites/laser_turret1.png").convert_alpha()
        self.image = pygame.image.load("assets/sprites/ship2.png").convert_alpha()

        self.run_state = run_state

        self.turn_speed = PLAYER_TURN_SPEED
        self.shoot_cooldown = PLAYER_SHOOT_COOLDOWN_SECONDS
        self.shoot_speed = PLAYER_SHOOT_SPEED
        self.radius = PLAYER_RADIUS
        self.weapon_cooldowns = {"SHOCKWAVE": 0.0, "LASER": 0.0}

        # adding base velocity and friction coefficient for momentum calcs
        self.velocity = pygame.Vector2(0, 0)
        self.friction = 0.98 # loses 2% speed per second

        # adding mouse tracker for aiming
        self.aim = pygame.Vector2(0, 1)

        # sprite for thrusters
        self.thruster_state = Thruster.OFF
        self.thruster_frame = 0
        self.thruster_timer = 0.0
        self.w_was_down = False

        # adding hull and invulnerability timer
        self.hull = PLAYER_START_HULL

        self.invulnerability_timer = 0.0

        # adding cannon heat mechanic
        self.heat = 0.0
        self.overheated = False
        self.since_shot = 0.0

        # adding "wallet" for new upgrade system
        self.scrap = 0
        self.salvage = 0

        # future proofing for different ships
        self.levels = {}
        for slot in BARRY_SLOTS + HARRY_SLOTS:
            self.levels[slot.key] = 0

        # testing 
        #self.levels["ABILITY"] = 1

        # player dash state
        self.dash_state = DashState.READY 
        self.game_time = 0.0                        # advances by dt in update, so pause freezes it
        self.mod_time = -999.0                      # when modifier was last tapped
        self.dash_timer = 0.0                       # how far through the current dash
        self.dash_start = pygame.Vector2(0, 0)
        self.dash_end = pygame.Vector2(0, 0)
        self.dash_gravitron = False                 # was this dash the modifier-timed kind?
        self.dash_cooldown = 0.0                    # seconds left before READY
        self.dash_charge = 0.0                      # refund earned this dash
        self.dash_hit = set()                       # rocks already counted this dash
        self.dash_preview = None                    # signal for grav dash end point
        self.dash_preview_cooldown = 0.0            # cool down for mod dash preview 
        self.dash_direction = pygame.Vector2(0, 1)
        self.dash_lands_inside = False

        self.last_position = self.position.copy()

        self.input_locked = False


    def try_interact(self, interactables, sequence):
        targets = [obj for obj in interactables if obj.player_in_range]
        if not targets:
            return None
        nearest = min(targets, key=lambda obj: obj.get_interact_anchor().distance_to(self.position))
        return nearest.interact(sequence, self)               
        
    def press_mod(self):
        self.mod_time = self.game_time

    def dash_graze(self, asteroids):
        if self.dash_state is not DashState.DASHING or not self.dash_gravitron:
            return
        for rock in asteroids:
            if rock in self.dash_hit:
                continue
            d = point_segment_distance(rock.position, self.last_position, self.position)
            if d <= rock.radius + GRAV_GRAZE_RANGE:
                self.dash_hit.add(rock)
                self.dash_charge += GRAV_CHARGE[rock.tier]

    def plan_dash(self, direction, asteroids):
        start = self.position
        base = self.dash_distance
        base_end = start + direction * base

        # one pass over the base segment only, so rocks can't chain forever
        bonus = 0.0
        for rock in asteroids:
            if point_segment_distance(rock.position, start, base_end) <= rock.radius:
                bonus += GRAV_DASH_BONUS[rock.tier]

        dist = min(base + bonus, GRAV_DASH_MAX)
        end = start + direction * dist
        end.x = max(0, min(world.width, end.x))
        end.y = max(0, min(world.height, end.y))

        inside = any(end.distance_to(r.position) <= r.radius + GRAV_DASH_LAND_BUFFER
                    for r in asteroids)
        return end, inside

    def try_dash(self):
        if self.levels["ABILITY"] < 1 or self.dash_state != DashState.READY:
            return
        self.dash_gravitron = (self.game_time - self.mod_time) <= DASH_MOD_WINDOW
        self.mod_time = -999.0
        self.dash_hit.clear()
        self.dash_charge = 0.0

        if self.dash_gravitron:
            target = camera.screen_to_world(viewport.mouse_pos())
            direction = target - self.position
            if direction.length_squared() == 0:
                direction = pygame.Vector2(0, 1).rotate(self.rotation)
            direction = direction.normalize()
            self.rotation = pygame.Vector2(0, 1).angle_to(direction)
            current_velocity = self.velocity.length()
            self.velocity = direction * current_velocity

        else:
            direction = pygame.Vector2(0, 1).rotate(self.rotation)

        self.dash_start = self.position.copy()
        if self.dash_preview is not None:
            self.dash_end = self.dash_preview.copy()
        else:
            self.dash_end = self.position + direction * self.dash_distance
        self.dash_end.x = max(0, min(world.width, self.dash_end.x))
        self.dash_end.y = max(0, min(world.height, self.dash_end.y))
        self.dash_timer = 0.0
        self.dash_state = DashState.DASHING
        self.invulnerability_timer = max(self.invulnerability_timer, DASH_TIME)
        

    # handle upgrades
    @property
    def dash_distance(self):
        return DASH_DISTANCE + DASH_DISTANCE_PER_LEVEL * self.levels["ABILITY"]

    @property
    def speed(self):
        return PLAYER_SPEED + SPEED_BONUS[self.levels["SPEED"]]

    @property
    def max_hull(self):
        return PLAYER_START_HULL + HULL_BONUS[self.levels["MAX_HULL"]]


    def triangle(self) -> list[pygame.Vector2]:
        forward = pygame.Vector2(0, 1).rotate(self.rotation)
        right = pygame.Vector2(0, 1).rotate(self.rotation + 90) * self.radius * PLAYER_HITBOX_WIDTH 
        a = self.position + forward * self.radius * PLAYER_HITBOX_SCALE
        b = self.position - forward * self.radius * PLAYER_HITBOX_SCALE - right
        c = self.position - forward * self.radius * PLAYER_HITBOX_SCALE + right
        return [a, b, c]

    def draw_turret(self, screen):
        if self.levels["LASER"] <= 0:
            return

        pos = camera.world_to_screen(self.position)

        # scale the pixel art
        size_w = int(max(self.turret_image.get_width() * SHIP_SPRITE_SCALE * camera.zoom, 1))
        size_h = int(max(self.turret_image.get_height() * SHIP_SPRITE_SCALE * camera.zoom, 1))
        scaled = pygame.transform.scale(self.turret_image, (size_w, size_h))

        # calculate rotation angle from self.aim vector
        aim_angle = math.degrees(math.atan2(self.aim.x, self.aim.y))
        rotated = pygame.transform.rotate(scaled, aim_angle)

        # center the rotated image on ship position
        rect = rotated.get_rect(center = pos)
        screen.blit(rotated, rect)


    def draw_thruster(self, screen):

        if self.thruster_state is Thruster.STARTUP:
                frame = Player.thruster_frames["start"][self.thruster_frame]
        elif self.thruster_state is Thruster.RUNNING:
                frame = Player.thruster_frames["run"][self.thruster_frame]
        elif self.thruster_state is Thruster.SHUTDOWN:
                frame = Player.thruster_frames["stop"][self.thruster_frame]

        pos = camera.world_to_screen(self.position)
        trail_size_w = int(max(frame.get_width() * SHIP_SPRITE_SCALE * camera.zoom, 1))
        trail_size_h = int(max(frame.get_height() * SHIP_SPRITE_SCALE * camera.zoom, 1))
        trail_scaled = pygame.transform.scale(frame, (trail_size_w, trail_size_h))
        trail_rotated = pygame.transform.rotate(trail_scaled, -self.rotation + 180)
        # positioning the trail
        forward = pygame.Vector2(0, 1).rotate(self.rotation)
        tail = self.position - forward * THRUSTER_OFFSET
        trail_rect = trail_rotated.get_rect(center = camera.world_to_screen(tail))


        screen.blit(trail_rotated, trail_rect)

    def draw(self, screen: pygame.Surface) -> None:
        # triangle will stay in world space because collides with () uses it
        # convert to screen space at last moment before drawing

        pts = [camera.world_to_screen(p) for p in self.triangle()]
        
        # testing sprite 

        pos = camera.world_to_screen(self.position)
        size_w = int(max(self.image.get_width() * SHIP_SPRITE_SCALE * camera.zoom, 1))
        size_h = int(max(self.image.get_height() * SHIP_SPRITE_SCALE * camera.zoom, 1))
        scaled = pygame.transform.scale(self.image, (size_w, size_h))
        rotated = pygame.transform.rotate(scaled, - self.rotation + 180)
        rect = rotated.get_rect(center=pos)

        # trail sprites 
        if self.thruster_state is not Thruster.OFF:
            self.draw_thruster(screen)

        if self.dash_preview is not None:
            ghost = rotated.copy()
            ghost.set_alpha(110)
            dash_rect = ghost.get_rect(center = camera.world_to_screen(self.dash_preview))
            screen.blit(ghost, dash_rect)

        screen.blit(rotated, rect)
        self.draw_turret(screen)

    def rotate(self, dt: float):
        self.rotation += self.turn_speed * dt

    # thruster sprite
    def update_thruster(self, dt):
        if self.thruster_state is Thruster.OFF:
            return
        self.thruster_timer += dt
        while self.thruster_timer >= THRUSTER_FRAME_TIME:
            self.thruster_timer -= THRUSTER_FRAME_TIME
            self.thruster_frame += 1

            if self.thruster_frame >= 5:
                self.thruster_frame = 0
                self.thruster_state = THRUSTER_NEXT[self.thruster_state]
                if self.thruster_state is Thruster.OFF:
                    return

    def update_aim(self, dt):
        # mouse aiming code
        offset = camera.screen_to_world(viewport.mouse_pos()) - self.position
        if offset.length_squared() == 0:
            return self.aim
        target = offset.normalize()
        angle = self.aim.angle_to(target)      # signed angle, can be -360..360
        angle = (angle + 180) % 360 - 180      # wrap into -180..180
        step = max(-TURRET_TURN_SPEED * dt, min(TURRET_TURN_SPEED * dt, angle))
        self.aim = self.aim.rotate(step)
        return 

    def update_dash_preview(self, asteroids):
        armed = (self.game_time - self.mod_time) <= DASH_MOD_WINDOW
        if not armed or self.dash_state is not DashState.READY or self.levels["ABILITY"] < 1:
            self.dash_preview = None
            return
        target = camera.screen_to_world(viewport.mouse_pos())
        direction = target - self.position
        if direction.length_squared() == 0:
            direction = pygame.Vector2(0, 1).rotate(self.rotation)
        direction = direction.normalize()
        self.dash_dir = direction
        self.dash_preview, self.dash_lands_inside = self.plan_dash(direction, asteroids)

    def update(self, dt: float) -> None:
            #------------- Timers & Cooldowns (always run) ----------------------
        # tick every cd here so main.py() doesn't need player.cdt -= dt
        self.cdt -= dt
        self.last_position = self.position.copy()
        # invulnerability timer
        self.invulnerability_timer = max(0.0, self.invulnerability_timer - dt)
        # game time for dash logic
        self.game_time += dt


        if self.dash_state is DashState.DASHING:
            self.dash_timer += dt
            t = min(1.0, self.dash_timer / DASH_TIME)
            self.position = self.dash_start.lerp(self.dash_end, t) # lerp to find distance between two points and t is how far along

            if t >= 1.0:
                self.dash_state = DashState.COOLDOWN
                self.dash_cooldown = max(0.0, DASH_COOLDOWN - self.dash_charge)
        elif self.dash_state is DashState.COOLDOWN:
            self.dash_cooldown -= dt
            if self.dash_cooldown <= 0:
                self.dash_state = DashState.READY

        # update weapon cooldowns
        for name in self.weapon_cooldowns:
            self.weapon_cooldowns[name] = max(0.0, self.weapon_cooldowns[name] - dt)

        # check cannon heat
        self.since_shot += dt
        if self.overheated:
            self.heat = max(0.0, self.heat - CANNON_OVERHEAT_COOL_RATE * dt)
            if self.heat <= CANNON_RESUME_HEAT:
                self.overheated = False
        elif self.since_shot >= CANNON_COOL_DELAY:
            self.heat = max(0.0, self.heat - CANNON_COOL_RATE * dt)


        # on lock
        if self.input_locked:
            self.w_was_down = False
            if self.thruster_state is not Thruster.OFF:
                self.thruster_state = Thruster.SHUTDOWN


        if not self.input_locked:
            #------------------ PLAYER Controls (when input is not locked) ---------------
            keys = pygame.key.get_pressed()
            # handle input for movement and shooting
            if keys[pygame.K_a]:
                self.rotate(-dt)
            if keys[pygame.K_d]:
                self.rotate(dt)

            w_down = keys[pygame.K_w] and not self.input_locked
            if w_down and not self.w_was_down:
                self.thruster_state = Thruster.STARTUP
                self.thruster_frame = 0
                self.thruster_timer = 0.0
            elif not w_down and self.w_was_down:
                self.thruster_state = Thruster.SHUTDOWN
                self.thruster_frame = 0
                self.thruster_timer = 0.0
            self.w_was_down = w_down
            
            if keys[pygame.K_w]:
                self.move(dt)

            if keys[pygame.K_s]:
                self.move_backward(-dt) 


            # 3. update aim based on mouse position
            self.update_aim(dt)

            if keys[pygame.K_SPACE] and self.cdt <= 0:
                    if self.heat >= 1.0:
                        self.overheated = True
                    if not self.overheated:    
                        self.cdt = max(0.08, self.shoot_cooldown)
                        self.fire_parallel(self.levels["MULTISHOT"] + 1)
                        self.heat = min(1.0, self.heat + CANNON_HEAT_PER_SHOT)
                        self.since_shot = 0.0

            # time to add some more weapon buttons!
            if keys[pygame.K_q]:
                self.try_fire("SHOCKWAVE", self.fire_shockwave, SHOCKWAVE_COOLDOWN_MULT)
            if keys[pygame.K_e] or pygame.mouse.get_pressed()[0] and not mouse_over_panel(viewport.mouse_pos()):  # left mouse button (a held commence click could fire on frame 1 if the laser is unlocked)
                self.try_fire("LASER", self.fire_laser, LASER_COOLDOWN_MULT)


        # always update
        self.update_thruster(dt)           


        if self.dash_state is not DashState.DASHING:
            # new momentum code
            # 1. apply friction over time (import math to use math.pow (ensures friction scales evenly regardless of frame rate))
            self.velocity *= math.pow(self.friction, dt * 60) # instead of just multiplying by friction we use math.pow to tie the reduction to the frame rate so it is independent of computer speed

            # 2. update your position based on new velocity
            self.position += self.velocity * dt

                    # no more screen wrapping! time for soft border!
            world.pull_inside(self, dt, margin=60, strength=15)

    def grav_dash(self, dt):
        direction = pygame.Vector2(0, 1).rotate(self.rotation)


    def move(self, dt: float):
        # instead of moving position, we add "thrust" to velocity
        unit_vector = pygame.Vector2(0, 1)
        rotated_vector = unit_vector.rotate(self.rotation)

        # accelerate
        self.velocity += rotated_vector * self.speed * dt

    def move_backward(self, dt: float):
        # instead of moving position, we add "thrust" to velocity but backwards
        unit_vector = pygame.Vector2(0, 1)
        rotated_vector = unit_vector.rotate(self.rotation)

        # slower
        self.velocity += rotated_vector * self.speed * PLAYER_REVERSE_MULT * dt

    def try_fire(self, name, fire_func, cooldown_mult):
        # lvl 0 or still cooling down do nothing
        if self.levels[name] <= 0 or self.weapon_cooldowns[name] > 0:
            return
        self.weapon_cooldowns[name] = max(0.08, self.shoot_cooldown * cooldown_mult)
        fire_func()

        # refactoring logic for shockwave
    def fire_shockwave(self):
        level = self.levels["SHOCKWAVE"]
        max_radius = 200 + 50 * (level - 1)
        force = SHOCKWAVE_FORCE[level]
        breakage = SHOCKWAVE_SPLITS[level]
        damage = SHOCKWAVE_DAMAGE[level] * self.run_state.damage_mult
        Shockwave(self.position.x, self.position.y, max_radius, damage = damage, breakage = breakage, force = force)
        audio.play("shockwave")

        # adding laser logic
    def fire_laser(self):
        kind = HitKind.LASER
        level = self.levels["LASER"]
        force = LASER_FORCE[level]
        breakage = LASER_GENERATIONS[level]
        damage = LASER_BASE_DAMAGE + LASER_DAMAGE_PER_LEVEL * (level - 1)
        speed_mult = min(1 + LASER_SPEED_PER_LEVEL * (level - 1), LASER_MAX_SPEED_MULT)
        direction = self.aim

        # shoot from the tip instead
        trail = LASER_TRAIL_LENGTH + LASER_TRAIL_PER_LEVEL * (level - 1)
        nose = self.position + self.aim * TURRET_LENGTH * 0.75
        shot = Shot(
            nose.x,
            nose.y,
            damage = damage,
            damage_mult = self.run_state.damage_mult,
            pierce = True,
            kind = kind,
            breakage = breakage,
            trail_length = trail,
            force = force,
            )
        audio.play("laser")
        shot.velocity = direction * self.shoot_speed * speed_mult

        # adding logic for multishot
    def fire_parallel(self, count: int, spacing: float = 12):
        direction = pygame.Vector2(0, 1).rotate(self.rotation)
        side = direction.rotate(90) # makes bullets line up with width of player
        nose = self.position + direction * self.radius * PLAYER_HITBOX_SCALE

        for i in range(count):
            offset = (i - (count - 1) /2) * spacing # spaces shots evenly and centers the group on player
            # use nose instead so it fires from tip
            pos = nose + side * offset
            shot = Shot(pos.x, pos.y, damage_mult = self.run_state.damage_mult)
            shot.velocity = direction * self.shoot_speed
        audio.play("shot")

            #Overrides CircleShape to check Traingle 

    # helper for inside check
    def contains_point(self, point):
        vertices = self.triangle()
        n = len(vertices)        
        for i in range(n):
            p1 = vertices[i]
            p2 = vertices[(i + 1) % n]
            edge = p2 - p1
            to_point = point - p1
            cross = edge.x * to_point.y - edge.y * to_point.x
            if cross < 0:
                return False # outside this edge
        return True          # inside all edges so inside the polygon


    def collides_with(self, other: CircleShape) -> bool:

        if self.contains_point(other.position):
            return True

        closest = self.closest_point_on_triangle(other.position)

        return closest.distance_to(other.position) <= other.radius

    def closest_point_on_triangle(self, point):
        vertices = self.triangle()
        n = len(vertices)
        best = None
        best_dist = float("inf")

        
        for i in range(n):
            p1 = vertices[i]
            p2 = vertices[(i + 1) % n]
            edge = p2 - p1

            # dot projection for calculating closest point along a line segment that is infinte

            edge_length_sq = edge.length_squared()

            # to avoide crashing
            if edge_length_sq == 0:
                continue

            # t is the percentage along the line segment (must be between 0.0 and 1.0)
            t = max(0.0, min(1.0, (point - p1).dot(edge) / edge_length_sq))
            candidate = p1 + edge * t
            d = candidate.distance_to(point)
            if d < best_dist:
                best, best_dist = candidate, d
        return best

    # stopping the ghosting
    def separate(self, rock, shield = 1.0):
        if self.contains_point(rock.position):
            offset = rock.position - self.position
            if offset.length_squared() == 0:
                normal = pygame.Vector2(1, 0)
            else:
                normal = offset.normalize()
            rock.position += normal * (rock.radius + self.radius)  # pushes a self radius so maybe weird shenanigans with telporting asteroids
            return True

        closest = self.closest_point_on_triangle(rock.position)
        offset = rock.position - closest
        dist = offset.length()

        if dist >= rock.radius:
            return False
        if dist == 0:
            normal = pygame.Vector2(1, 0)       # this is a fallback to never divide by zero
        else:
            normal = offset / dist
        push = rock.radius - dist 
        rock.position += normal * push
        approach = (rock.velocity - self.velocity).dot(normal)
        if approach < 0:
            rock.velocity -= normal * approach * (1 + SHIELD_BOUNCE * shield)
        rock.velocity = rock.velocity.clamp_magnitude(0, ASTEROID_MAX_SPEED)
        return True

        

    def take_hit(self, hit):
        if self.invulnerability_timer > 0:
            return HitResult(HitOutcome.NOTHING)
        self.hull -= hit.damage
        self.invulnerability_timer = PLAYER_INVULNERABILITY_TIME
        if self.hull > 0:
            return HitResult(HitOutcome.CHIPPED)
        else:
            return HitResult(HitOutcome.DESTROYED)


























































