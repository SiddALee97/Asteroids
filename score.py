import pygame
import json
from datetime import datetime
from pathlib import Path
import uuid

SCORES_FILE = Path("highscores.json")
MAX_SCORES = 10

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

    def draw(self, screen):
        # render score text
        score_surface = self.font.render(f"Score: {self.score}", True, "white")
        # position it on screen (top-left corner with 10px margin)
        screen.blit(score_surface, (10, 10))

        # render high score text
        high_score_surface = self.highscore_font.render(f"HighScore: {self.top_score}", True, "cyan")
        # position it on screen under score
        screen.blit(high_score_surface, (10, 40))
