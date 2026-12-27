import pygame
import asyncio
import pathlib
import json
import dataclasses
import heapq

from scripts.managers.basemanager import LoopManager
from scripts import utils


async def lazyload_image(path: pathlib.Path) -> pygame.Surface:
    return pygame.image.load(path).convert_alpha()

async def lazyload_sfx(path: pathlib.Path) -> pygame.Sound:
    return pygame.mixer.Sound(path)

async def lazyload_font(path: pathlib.Path) -> pygame.Font:
    return pygame.font.Font(path, 16)

async def lazyload_json(path: pathlib.Path) -> list | dict:
    with open(path) as f:
        content = f.read()
        f.close()
    return json.loads(content)

async def lazyload_text(path: pathlib.Path) -> str:
    with open(path) as f:
        content = f.read()
        f.close()
    return content


Asset = pygame.typing.FileLike | pygame.Surface | pygame.Sound | pygame.Font | list | dict

IMAGE_EXTENSIONS = ('bmp', 'gif', 'jpeg', 'jpg', 'lbm', 'png', 'pcx', 'pnm', 'pbm', 'pgm', 'ppm', 'qoi', 'tga', 'tiff', 'webp', 'xpm', 'xcf')
SOUND_EXTENSIONS = ('wav', 'mp3', 'ogg', 'flac', 'opus', 'wv', 'mod', 'midi')
FONT_EXTENSIONS = ('ttf')
JSON_EXTENSIONS = ('json')

@dataclasses.dataclass(repr=True, eq=True, order=True)
class LazyAsset:
    loop: asyncio.AbstractEventLoop
    path: pathlib.Path
    name: pathlib.Path

    def __post_init__(self):
        if self.path.exists() and self.path.is_file():
            if any(ex in self.path.suffix for ex in IMAGE_EXTENSIONS):
                func = lazyload_image
            elif any(ex in self.path.suffix for ex in SOUND_EXTENSIONS):
                func = lazyload_sfx
            elif any(ex in self.path.suffix for ex in FONT_EXTENSIONS):
                func = lazyload_font
            elif any(ex in self.path.suffix for ex in JSON_EXTENSIONS):
                func = lazyload_json
            else:
                func = lazyload_text

            self.task = self.loop.create_task(coro=func(self.path), eager_start=True)
        else:
            raise FileNotFoundError(self.path)

    async def get_data(self) -> Asset:
        try:
            self.data
        except AttributeError:
            self.data = await self.task

        return self.data


class AssetManager(LoopManager):
    """
    manager for lazily loading assets (images, sfx, fonts, json, txt) on the event loop
    """

    def __init__(self, loop: asyncio.AbstractEventLoop):
        super().__init__(loop)

        self.asset_queue: list[LazyAsset] = []
        self.asset_results: dict[pathlib.Path, Asset] = {}

    def add_asset(self, path: pathlib.Path, name: pathlib.Path | None = None):
        heapq.heappush(self.asset_queue, LazyAsset(self.loop, path, path if name == None else name))

    async def get_asset(self, path: pathlib.Path) -> Asset:
        while (self.asset_results.get(path, None) == None) and (path not in self.asset_results.keys()):
            await self.update()

        return self.asset_results[path]

    def remove_asset(self, path: pathlib.Path):
        for asset in self.asset_queue:
            if asset.path == path:
                self.asset_queue.remove(asset)

    def reload_asset(self, path: pathlib.Path, name: pathlib.Path | None = None):
        self.remove_asset(path)
        self.add_asset(path, name)

    async def update(self):
        while self.asset_queue and len(self.asset_queue) != 0:
            item = heapq.heappop(self.asset_queue)

            self.asset_results.update(
                {item.name: await item.get_data()}
            )

    def quit(self):
        self.asset_queue.clear()
        self.asset_results.clear()
