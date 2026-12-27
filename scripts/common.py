import pygame
import os
import sys
import pathlib
import typing
import numpy
import configparser

from json import loads
from datetime import datetime

from scripts.utils import newPath

IS_RUNNING: bool = True

VERSION_RAW = open(newPath("VERSION"), "r").read()
VERSION: list[str] = VERSION_RAW.split('.')

SOURCE_VERSION_RAW_PATH = "https://raw.githubusercontent.com/richkdev/Cleanup-Catastrophe/refs/heads/main/VERSION"
SOURCE_VERSION_PATH = newPath(SOURCE_VERSION_RAW_PATH)
SOURCE_VERSION_RAW = "NOT FETCHED YET"
SOURCE_VERSION: list[str] = []

SETTINGS_PATH = newPath("settings.ini")
SETTINGS = configparser.ConfigParser()
SETTINGS.read(SETTINGS_PATH)

for key in SETTINGS['ENVIRON']:
    try:
        os.environ[key]
    except Exception:
        os.environ[key] = SETTINGS['ENVIRON'][key]

IS_WEB: bool = sys.platform in ('emscripten', 'wasi')  # detect if wasm/emscripten context
IS_PYGBAG: bool = bool(int(os.environ.get('PYGBAG', default=0)))
IS_DISCORD_ALLOWED = not IS_WEB and not IS_PYGBAG

SCREEN_WIDTH = 320
SCREEN_HEIGHT = 224
SCREEN_SIZE = (SCREEN_WIDTH, SCREEN_HEIGHT)
SCREEN_MIDDLE = (SCREEN_WIDTH/2, SCREEN_HEIGHT/2)
SCREEN_RECT = pygame.FRect(0, 0, *SCREEN_SIZE)
FINAL_SCREEN_SIZE: tuple[int, int] = SCREEN_SIZE

INITIAL_WINDOW_SIZE: tuple[int, int] = SCREEN_SIZE
WINDOW_SIZE: tuple[int, int] = SCREEN_SIZE

X_BORDER = 8
Y_BORDER = 8

FLAG_OPENGL: bool = SETTINGS.getboolean('GAME', 'opengl') and not IS_WEB
FLAG_DEBUG: bool = SETTINGS.getboolean('GAME', 'debug')

FPS: float = SETTINGS.getfloat('GAME', 'maxFPS')
MIN_DT: float = (1/FPS)/1000
MAX_DT: float = 1

VOLUME: float = SETTINGS.getint('GAME', 'volume') / 100

RETRO_MODE: bool = SETTINGS.getboolean('GAME', 'retroMode')
FRAG_SHADER_PATH  = newPath(f"assets/shaders/fragment_shaders/{'crt' if RETRO_MODE else 'normal'}.glsl")
VERT_SHADER_PATH = newPath(f"assets/shaders/vertex_shaders/{'crt' if RETRO_MODE else 'normal'}.glsl")

TEMPLATE_SAVEFILE_PATH = newPath("assets/savefile_template.json")
SAVEFILE_PATH = newPath(SETTINGS.get('GAME', 'savefile'))

TEMPLATE_INPUT_MAP_PATH = newPath("assets/input_map_template.json")
INPUT_MAP_PATH = newPath(SETTINGS.get('GAME', 'input_map'))

START_GAME_TIME = str(datetime.now().replace(microsecond=0)).replace(":", "-")
LOG_DIRECTORY = newPath(SETTINGS.get('GAME', 'logs'))

CLOCK = pygame.time.Clock()

if not pygame.font.get_init():
    pygame.font.init()


BIG_FONT_PATH = newPath("assets/fonts/genesis.ttf")
SMALL_FONT_PATH = newPath("assets/fonts/UnifontExMono.ttf")

BIG_FONT = pygame.Font(BIG_FONT_PATH, 16)
SMALL_FONT = pygame.Font(SMALL_FONT_PATH, 16)

GRAVITY: float = 2.5
FRICTION: float = 1.5

GROUND_HEIGHT: float = SCREEN_HEIGHT*0.65
WATER_HEIGHT: float = SCREEN_HEIGHT*0.35

##########################

TEMPLATE_IMAGE_PATH = newPath("icon.ico")
TEMPLATE_IMAGE_SURF = pygame.image.load(TEMPLATE_IMAGE_PATH)

TEMPLATE_JSON_PATH = newPath("assets/img/sprites/template.json")

TEMPLATE_SAVEFILE: dict[str, typing.Any] = dict(loads(open(TEMPLATE_SAVEFILE_PATH).read()))
TEMPLATE_INPUT_MAP: dict[str, list[str]] = dict(loads(open(TEMPLATE_INPUT_MAP_PATH).read()))

SAVEFILE: dict[str, typing.Any]

if not SAVEFILE_PATH.exists():
    os.makedirs(SAVEFILE_PATH.parent, exist_ok=True)
    with open(SAVEFILE_PATH, "w") as f:
        f.write(str(TEMPLATE_SAVEFILE).replace('\'', '\"'))
        f.close()

SAVEFILE = loads(open(SAVEFILE_PATH).read())

ONLINE_MODE: bool = SETTINGS.getboolean('GAME', 'onlineMode')

SERVER_ADDRESS: pathlib.Path

if (balls:=os.environ.get("SERVER_ADDRESS")) != None:
    SERVER_ADDRESS = newPath(balls)
else:
    SERVER_ADDRESS = newPath("http://127.0.0.1:80") # TODO set default server addr

USER_ID: str

API_KEY: str

TEMP_DIR = newPath("temp_CC/")

os.makedirs(TEMP_DIR, exist_ok=True)

##########################

RNG: numpy.random.Generator = numpy.random.default_rng(SAVEFILE.get('seed'))

from scripts.managers.asset import AssetManager, Asset
ASSET_MANAGER: AssetManager
ASSET_DICT: dict[str | pathlib.Path, Asset] = {
    TEMPLATE_IMAGE_PATH: TEMPLATE_IMAGE_SURF,
    TEMPLATE_INPUT_MAP_PATH: TEMPLATE_INPUT_MAP,
    BIG_FONT_PATH: BIG_FONT,
    SMALL_FONT_PATH: SMALL_FONT,
}

from scripts.managers.sound import SoundManager
SOUND_MANAGER: SoundManager

from scripts.managers.sprite import SpriteManager
SPRITE_MANAGER: SpriteManager

from scripts.managers.input import InputManager
INPUT_MANAGER: InputManager

if IS_DISCORD_ALLOWED:
    from scripts.managers.discord import DiscordRPCManager
    DISCORD_MANAGER: DiscordRPCManager
