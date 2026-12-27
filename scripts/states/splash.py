import pygame

from scripts import common, colors
from scripts.managers.input import InputStuff

from scripts.states.basestate import State, StateID, StateSwitch
from scripts.sprites.sprites import *
from scripts.sprites.gui import *


class Splash(State):
    is_gamemode = False
    desc = "At the splash screen..."

    async def prepare_assets(self):
        self.assets_raw = [
            "assets/img/ui/logo.png",
            common.SOURCE_VERSION_RAW_PATH
        ]

        self.sounds_raw = {
            "cleanup-time": "assets/music/cleanup-time.wav",
        }

    async def prepare_sprites(self):
        self.introText = Text()
        self.introText.set_text(
            text=f"press [ENTER] to begin",
            color=colors.WHITE,
            font=common.BIG_FONT,
            antialiased=False,
            align=pygame.FONT_CENTER
        )
        self.introText.move_to(((common.SCREEN_WIDTH-self.introText.size[0])/2, common.SCREEN_HEIGHT/1.25))

        self.logo = MenuLogo()
        self.logo.move_to(((common.SCREEN_WIDTH-self.logo.size[0])/2, (common.SCREEN_HEIGHT-self.logo.size[1])/2))

    async def load_sprites(self):
        self.sprites.add(
            self.logo,
            self.introText
        )

    async def prepare_next_states(self):
        self.is_reloadable = True
        self.next_states = [
            StateID.LOBBY
        ]

    async def load_assets(self):
        if (wait_for_it:=common.ASSET_DICT.get(common.SOURCE_VERSION_PATH)) == None:
            common.SOURCE_VERSION_RAW = str(await common.ASSET_MANAGER.get_asset(common.SOURCE_VERSION_PATH))
        else:
            common.SOURCE_VERSION_RAW = str(wait_for_it)

        common.SOURCE_VERSION = common.SOURCE_VERSION_RAW.split('.')

        print("SRC VER", common.SOURCE_VERSION_RAW)

        common.SOUND_MANAGER.bgm.play("cleanup-time", -1)

    async def logic(self):
        if common.INPUT_MANAGER.get_input_jp(InputStuff.ACTION_CONFIRM):
            raise StateSwitch(StateID.LOBBY)
