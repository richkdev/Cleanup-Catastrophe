import pygame

import enum
import typing
import pathlib

from scripts import common, utils
from scripts.sprites.basesprite import RGroup

@enum.unique
class StateID(enum.StrEnum):
    """
    State identifier.
    """
    SPLASH = enum.auto()
    LOBBY = enum.auto()
    CATASTROPHE = enum.auto()
    SHOP = enum.auto()
    SCOREBOARD = enum.auto()
    RADIO = enum.auto()
    OCEANMAP = enum.auto()


class StateSwitch(BaseException):
    def __init__(self, state_id: StateID, shared_state_data: dict[str, typing.Any] = {}) -> None:
        super().__init__()
        self.state_id = state_id
        self.shared_state_data = shared_state_data


class State:
    """
    Base class for game states to use.
    """

    dt: float = 0.0

    is_gamemode: bool = False
    desc: str = "lipsum"

    def __init__(self) -> None:
        self.screen: pygame.Surface
        self.draw_screen: pygame.Surface

        self.parent_sprites: RGroup
        self.sprites = RGroup()

        self.assets_raw: list[str] = []
        self.sounds_raw: dict[str, str] = {}

        self.assets: list[pathlib.Path] = []

        self.shared_state_data: dict[str, typing.Any] = {}
        self.next_states: list[StateID] = []

        self.is_prepared: bool = False
        self.is_loaded: bool = False
        self.is_reloadable: bool = False

        self.desc: str = f"In a heck of a {self.desc.upper()}" if self.is_gamemode else self.desc

    async def prepare(self) -> None:
        if (not self.is_prepared) or self.is_reloadable:
            await self.prepare_assets()

            for asset_raw in self.assets_raw:
                asset = utils.newPath(asset_raw)
                await self.prepare_asset(asset)

            for path in self.sounds_raw.values():
                asset = utils.newPath(path)

                if "sfx" in path:
                    await self.prepare_asset(asset)

            for path in self.assets:
                common.ASSET_DICT.update(
                    {path: await common.ASSET_MANAGER.get_asset(path)}
                )

            await self.prepare_sprites()
            await self.prepare_next_states()
            self.is_prepared = True

            print(f"Prepared {type(self).__name__} state")

    async def prepare_asset(self, path: pathlib.Path):
        if utils.is_url(path):
            temp_path = await utils.fetch_get(path)
            common.ASSET_MANAGER.add_asset(temp_path, path)
        elif path.is_file():
            common.ASSET_MANAGER.add_asset(path)
        elif path.is_dir():
            files = path.iterdir()
            for file in files:
                self.assets.append(file)
                await self.prepare_asset(file)
        else:
            raise FileNotFoundError(path)

    async def prepare_assets(self) -> None:
        raise NotImplementedError

    async def prepare_sprites(self) -> None:
        raise NotImplementedError

    async def prepare_next_states(self) -> None:
        ...

    async def load(
        self,
        screen: pygame.Surface,
        draw_screen: pygame.Surface,
        sprites: RGroup,
        shared_state_data: dict[str, typing.Any]
    ) -> None:
        self.screen = screen
        self.draw_screen = draw_screen

        self.shared_state_data.update(shared_state_data)

        for name, path in self.sounds_raw.items():
            if "music" in path:
                common.SOUND_MANAGER.bgm.add_music(name, utils.newPath(path))
            else:
                common.SOUND_MANAGER.sfx.add_sfx(name, utils.newPath(path))

        await self.load_assets()
        await self.load_sprites()

        self.parent_sprites = sprites
        self.parent_sprites.add(self.sprites)

        print(f"Loaded {type(self).__name__} state")

    async def load_sprites(self) -> None:
        ...

    async def load_assets(self) -> None:
        ...

    async def update(self) -> None:
        for event in common.INPUT_MANAGER.get_event():
            if event.type == pygame.QUIT:
                common.IS_RUNNING = False

        self.dt = max(common.MIN_DT, min(common.CLOCK.tick(common.FPS if not common.IS_WEB else 0)/1000, common.MAX_DT))

        await self.logic()

        self.parent_sprites.update(self.dt)
        self.parent_sprites.draw(self.screen)

        self.screen.blit(self.draw_screen)

        common.SOUND_MANAGER.sfx.update()

    async def logic(self) -> None:
        ...

    def unload(self) -> None:
        self.parent_sprites.remove(self.sprites)
        common.SOUND_MANAGER.bgm.stop()
        common.SOUND_MANAGER.bgm.unload()
        common.SOUND_MANAGER.sfx.stop_all()
