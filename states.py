from enum import Enum, auto


class GameState(Enum):
    TITLE = auto()
    MENU = auto()
    PLAYING = auto()
    PAUSED = auto()
    CONFIRM_QUIT = auto()
    GAME_OVER = auto()
    HIGHSCORES = auto()
    SETTINGS = auto()
    TUTORIAL = auto()
    BOSS_CHOICE = auto()
    BOSS_PREP = auto()
    BOSS = auto()
    DERELICT_CHOICE = auto()
    DEFEND = auto()



