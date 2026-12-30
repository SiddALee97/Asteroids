import pygame
import json
from datetime import datetime
from pathlib import Path
import uuid
from button import Button
import viewport

SCORES_FILE = Path("highscores.json")
MAX_SCORES = 10

def format_runtime(seconds: float) -> str:
    total = int(seconds)
    mins, secs = divmod(total, 60)
    hours, mins = divmod(mins, 60)
    if hours > 0:
        return f"{hours}:{mins:02d}:{secs:02d}"
    return f"{mins:02d}:{secs:02d}"



class ScoreKeeper(pygame.sprite.Sprite):
    def __init__(self):
        # read containers in main.py and set automatically
        if hasattr(self.__class__, "containers"):
            super().__init__(self.__class__.containers)
        else:
            super().__init__()

        self.score = 0
        self.font = pygame.font.Font(None, 36)
        self.highscore_font = pygame.font.Font(None, 22)
        self.high_scores = self.load_scores()
        self.last_run_id: str | None = None

    @property
    def top_score(self):
        # used for displaying highscore on screen
        if not self.high_scores:
            return self.score
        return max(self.score, self.high_scores[0]["score"])

    @property
    def is_new_record(self):
        # true if current run is higher then highest score
        if self.score <= 0:
            return False
        if not self.high_scores:
            return True
        return self.score >= self.high_scores[0]["score"]

    @property
    def is_top_10(self):
        # true if top 10 score and player should get the name prompt
        if self.score <= 0:
            return False
        if not self.high_scores:
            return True
        if len(self.high_scores) < MAX_SCORES:
            return True
        return self.score > self.high_scores[-1]["score"]


    def reset(self):
        self.score = 0

    def load_scores(self) -> list[dict]:
        if not SCORES_FILE.exists():
            return []
        try:
            with SCORES_FILE.open("r", encoding = "utf-8") as f:
                data = json.load(f)
                return data if isinstance(data, list) else []
        except (json.JSONDecodeError, OSError):
            return []
        
    def save_run(self, initials: str, run_state = None) -> dict:
        run_id = str(uuid.uuid4())
        clean_name = (initials.strip() or "AAA").upper()[:3]

        entry = {
            "id": run_id,
            "date": datetime.now().strftime("%Y-%m-%d %H:%M"),
            "name": clean_name,
            "score": int(self.score),
            "stats": run_state.to_dict() if run_state is not None else {},
        }

        self.high_scores.append(entry)
        self.high_scores.sort(key=lambda item: item["score"], reverse=True)
        self.high_scores = self.high_scores[:MAX_SCORES]
        self.last_run_id = run_id

        with SCORES_FILE.open("w", encoding = "utf-8") as f:
            json.dump(self.high_scores, f, indent = 2)

        return entry

    def add_points(self, points):
        self.score += points

    def update(self, dt):
        # we dont move score but pygame groups need an update method
        pass

    def draw(self, screen, run_state = None):
        # render score text
        score_surface = self.font.render(f"Score: {self.score}", True, "white")
        # position it on screen (top-left corner with 10px margin)
        screen.blit(score_surface, (10, 10))

        # render high score text
        color = "yellow" if self.score == self.top_score else "cyan"
        high_score_surface = self.highscore_font.render(f"HighScore: {self.top_score}", True, color)
        # position it on screen under score
        screen.blit(high_score_surface, (10, 40))

        # render runtime
        if run_state is not None:
            time_str = format_runtime(run_state.runtime)
            time_surf = self.highscore_font.render(time_str, True, "lightgray")
            # offset left from the edge to avoid debuf fps counter
            time_rect = time_surf.get_rect(topright = (screen.get_width() - 75, 10))
            screen.blit(time_surf, time_rect)

ALPHABET = "ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789-"

class InitialsPrompt:
    def __init__(self, is_new_record: bool):
        self.is_new_record = is_new_record
        self.indices = [0, 18, 18]                # starts at these indexes for each letter
        self.cursor = 0
        self.blink_timer = 0.0
        self.title_font = pygame.font.Font(None, 48)
        self.letter_font = pygame.font.Font(None, 64)
        self.hint_font = pygame.font.Font(None, 24)

    @property
    def initials(self):
        return "".join(ALPHABET[i] for i in self.indices)

    def handle_event(self, event):
        # returns the 3 letter string when confirmed otherwise none
        if event.type != pygame.KEYDOWN:
            return None

        # move cursor looping through the 3 slots
        if event.key in (pygame.K_LEFT, pygame.K_a):
            self.cursor = (self.cursor - 1) % 3 
        elif event.key in (pygame.K_RIGHT, pygame.K_d):            
            self.cursor = (self.cursor + 1) % 3

        # loop through the alphabet to select character    
        elif event.key in (pygame.K_UP, pygame.K_w):
            self.indices[self.cursor] = (self.indices[self.cursor] - 1) % len(ALPHABET)
        elif event.key in (pygame.K_DOWN, pygame.K_s):
            self.indices[self.cursor] = (self.indices[self.cursor] + 1) % len(ALPHABET)

        # confirm
        elif event.key in (pygame.K_RETURN,):
            return self.initials

        return None

    def update(self, dt):
        self.blink_timer = (self.blink_timer + dt) % 1.0

    def draw(self, screen):
        cx = screen.get_width() // 2
        cy = screen.get_height() // 2
        
        # banner (New Record or Top Ten)
        banner_text = "NEW RECORD!" if self.is_new_record else "Top 10!"
        banner_color = "yellow" if self.is_new_record else "cyan"
        banner_surf = self.title_font.render(banner_text, True, banner_color)
        banner_rect = banner_surf.get_rect(center = (cx, cy - 110))
        screen.blit(banner_surf, banner_rect)

        # character slots
        spacing = 55
        for slot in range(3):
            x = cx + (slot - 1) * spacing
            y = cy - 40
            is_selected = (slot == self.cursor)

            score_color = "yellow" if self.is_new_record else "cyan"
            color = score_color if is_selected else "white"

            char_surf = self.letter_font.render(ALPHABET[self.indices[slot]], True, color)
            char_rect = char_surf.get_rect(center = (x, y))
            screen.blit(char_surf, char_rect)

            # blinking underline under active letter
            if is_selected and self.blink_timer < 0.6:
                pygame.draw.line(screen, "cyan", (x - 16, y + 26), (x + 16, y + 26), 3)

        # controls hint
        hint_surf = self.hint_font.render("ARROWS / WASD to pick    &   ENTER to save", True, "lightgray")
        hint_rect = hint_surf.get_rect(center = (cx, cy + 15))
        screen.blit(hint_surf, hint_rect)

class ScoreRowButton(Button):
    def __init__(self, x, y, width, height, rank: int, entry: dict, font, base_color="gray", hover_color="white", text_color="black"):
        # Pass empty text to parent since we render 3 separate columns
        super().__init__(x, y, width, height, "", font, base_color, hover_color, text_color)
        self.entry = entry

        # Pre-render the 3 columns once 
        self.rank_surf = self.font.render(f"#{rank}", True, self.text_color)
        self.name_surf = self.font.render(entry["name"], True, self.text_color)
        self.score_surf = self.font.render(f"{entry['score']:,}", True, self.text_color)

        # Anchor each column to exact x-coordinates relative to self.rect
        self.rank_rect = self.rank_surf.get_rect(midleft=(self.rect.left + 20, self.rect.centery))
        self.name_rect = self.name_surf.get_rect(midleft=(self.rect.left + 95, self.rect.centery))
        self.score_rect = self.score_surf.get_rect(midright=(self.rect.right - 20, self.rect.centery))

    def draw(self, screen):
        mouse_pos = viewport.mouse_pos()
        color = self.hover_color if self.rect.collidepoint(mouse_pos) else self.base_color

        pygame.draw.rect(screen, color, self.rect, border_radius=5)
        screen.blit(self.rank_surf, self.rank_rect)
        screen.blit(self.name_surf, self.name_rect)
        screen.blit(self.score_surf, self.score_rect)

BOSS_NAMES = {
    "worm": "Baby Worm",
}

OUTCOME_STYLES = {
    "saved": ("SPARED", "cyan"),
    "executed": ("EXECUTED", "tomato"),
    "collateral": ("COLLATERAL", "orange"),
    "failed": ("UNRESOLVED", "red"),
}


class RunDetailCard:
    def __init__(self, width=560, height=380):
        self.rect = pygame.Rect(0, 0, width, height)
        self.title_font = pygame.font.Font(None, 44)
        self.header_font = pygame.font.Font(None, 30)
        self.body_font = pygame.font.Font(None, 26)
        self.hint_font = pygame.font.Font(None, 22)


    def draw(self, screen, entry: dict):
        # Center panel dynamically on screen
        self.rect.center = (screen.get_width() // 2, screen.get_height() // 2)

        # Panel background and border 
        pygame.draw.rect(screen, (18, 22, 30), self.rect, border_radius=8)
        pygame.draw.rect(screen, "cyan", self.rect, width=2, border_radius=8)

        x_left = self.rect.left + 28
        x_right = self.rect.right - 28
        y = self.rect.top + 24

        # 1. Header: Name & Score (top left) + Cause of Death (top right)
        header_surf = self.title_font.render(f"{entry['name']}  —  {entry['score']:,}", True, "yellow")
        screen.blit(header_surf, (x_left, y))

        
        stats = entry.get("stats", {})
        death = stats.get("death_cause", "Unknown")

        death_label_surf = self.hint_font.render(f"Cause of Death", True, "gray")
        death_label_rect = death_label_surf.get_rect(topright = (x_right, y + 46))
        screen.blit(death_label_surf, death_label_rect)

        death_cause_surf = self.body_font.render(death, True, "salmon")
        death_cause_rect = death_cause_surf.get_rect(topright = (x_right, y + 62))
        screen.blit(death_cause_surf, death_cause_rect)
        y += 46

        # 1.b Sub Header: Date 
        date_str = entry.get("date", "Unknown Date")
        sub_surf = self.body_font.render(f"Date: {date_str}", True, "lightgray")
        screen.blit(sub_surf, (x_left, y))

        # 1.c Sub Header: Runtime
        runtime_str = format_runtime(stats.get("runtime", 0.0))
        runtime_surf = self.hint_font.render(f"Runtime: {runtime_str}", True, "lightgray")
        screen.blit(runtime_surf, (x_left, y + 20))
        y += 38

        # Divider line
        pygame.draw.line(screen, (60, 70, 90), (x_left, y), (x_right, y), 2)
        y += 20

        # 3. Run Stats Section (2-column row)
        stats_header = self.header_font.render("RUN STATS", True, "white")
        screen.blit(stats_header, (x_left, y))
        y += 32

        dmg = stats.get("damage_mult", 1.0)
        destroyed = stats.get("asteroids_destroyed", 0)

        dmg_surf = self.body_font.render(f"Damage Mult: {dmg:.1f}x", True, "lightgray")
        destroyed_surf = self.body_font.render(f"Asteroids Destroyed: {destroyed:,}", True, "lightgray")

        screen.blit(dmg_surf, (x_left + 12, y))
        screen.blit(destroyed_surf, (x_left + 240, y))
        y += 38

        scrap = stats.get("scrap_collected", 0)
        salvage = stats.get("salvage_collected", 0)

        scrap_surf = self.body_font.render(f"Scrap Collected: {scrap}", True, "lightgray")
        salvage_surf = self.body_font.render(f"Salvage Collected: {salvage}", True, "lightgray")

        screen.blit(scrap_surf, (x_left + 12, y))
        screen.blit(salvage_surf, (x_left + 240, y))
        y += 38

        # 4. Boss Encounter Breakdown
        boss_header = self.header_font.render("BOSS ENCOUNTERS", True, "white")
        screen.blit(boss_header, (x_left, y))
        y += 32

        boss_results = stats.get("boss_results", {})
        if not boss_results:
            empty_surf = self.body_font.render("No boss encounters recorded.", True, "gray")
            screen.blit(empty_surf, (x_left + 12, y))
        else:
            for boss_id, outcome in boss_results.items():
                boss_label = BOSS_NAMES.get(boss_id, boss_id.title())
                status_text, status_color = OUTCOME_STYLES.get(outcome, (outcome.upper(), "white"))

                name_surf = self.body_font.render(f"• {boss_label}:", True, "white")
                status_surf = self.body_font.render(status_text, True, status_color)

                screen.blit(name_surf, (x_left + 12, y))
                screen.blit(status_surf, (x_left + 240, y))
                y += 30

        # 4. Close Hint at Bottom
        hint_surf = self.hint_font.render("Click outside or press ESC to close", True, "gray")
        hint_rect = hint_surf.get_rect(center=(self.rect.centerx, self.rect.bottom - 22))
        screen.blit(hint_surf, hint_rect)