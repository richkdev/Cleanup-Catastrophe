import pygame
import asyncio
import typing
import os
import platform

from scripts import common, colors, utils
from scripts.sprites.basesprite import RGroup
from scripts.states import *
from scripts.managers.asset import AssetManager
from scripts.managers.sound import SoundManager
from scripts.managers.sprite import SpriteManager
from scripts.managers.input import InputManager

if common.IS_DISCORD_ALLOWED:
    from scripts.managers.discord import DiscordRPCManager

class Game:
    def __init__(self) -> None:
        if os.getenv('XDG_SESSION_TYPE') == 'wayland':
            os.environ['SDL_VIDEODRIVER'] = 'wayland'

        pygame.init()

        pygame.display.gl_set_attribute(pygame.GL_CONTEXT_MAJOR_VERSION, 3)
        pygame.display.gl_set_attribute(pygame.GL_CONTEXT_MINOR_VERSION, 0)
        pygame.display.gl_set_attribute(pygame.GL_CONTEXT_PROFILE_MASK, pygame.GL_CONTEXT_PROFILE_ES)
        pygame.display.gl_set_attribute(pygame.GL_ACCELERATED_VISUAL, 1)

        if not pygame.font.get_init():
            pygame.font.init()

        if not pygame.mixer.get_init():
            pygame.mixer.pre_init(frequency=44100, size=16, channels=2, buffer=512)
            pygame.mixer.init()
            pygame.mixer.set_num_channels(64)

        if not pygame.joystick.get_init():
            pygame.joystick.init()

        if common.IS_PYGBAG:
            pygame.mixer.SoundPatch()  # type: ignore -> for web
            platform.window.canvas.style.imageRendering = "pixelated" # type: ignore -> no more blurriness yay

        try:
            self.loop = asyncio.get_event_loop()
        except:
            self.loop = asyncio.new_event_loop()
        asyncio.set_event_loop(self.loop)

        common.ASSET_MANAGER = AssetManager(self.loop)
        common.INPUT_MANAGER = InputManager()
        common.SOUND_MANAGER = SoundManager()
        common.SPRITE_MANAGER = SpriteManager()

    def run(self) -> None:
        self.window_flags = pygame.SCALED | pygame.RESIZABLE
        self.window_flags |= (pygame.OPENGL | pygame.DOUBLEBUF) if common.FLAG_OPENGL else 0
        self.screen = pygame.display.set_mode(common.SCREEN_SIZE, self.window_flags, vsync=1)
        self.draw_screen = pygame.Surface(self.screen.size, pygame.SRCALPHA)

        if common.FLAG_OPENGL:
            # TODO: turn renderer into a manager
            from scripts.renderer import ctx, pipeline, screen_texture
            self.ctx = ctx
            self.pipeline = pipeline
            self.screen_texture = screen_texture

        common.INITIAL_WINDOW_SIZE = pygame.display.get_window_size()
        common.FPS = max(common.FPS, *pygame.display.get_desktop_refresh_rates())

        if common.FLAG_DEBUG:
            print(utils.get_game_data(), pygame.display.Info(), common.INITIAL_WINDOW_SIZE, common.SCREEN_SIZE)

        pygame.display.set_caption(f"Cleanup Catastrophe! ({common.VERSION_RAW})")
        pygame.display.set_icon(common.TEMPLATE_IMAGE_SURF)

        pygame.mouse.set_pos((0, 0))
        pygame.mouse.set_relative_mode(True)

        common.INPUT_MANAGER.load_input_map(common.INPUT_MAP_PATH)

        self.sprites = RGroup()

        self.states: dict[StateID, State] = {
            StateID.SPLASH: Splash(),
            StateID.LOBBY: Lobby(),
            StateID.CATASTROPHE: Catastrophe(),
            StateID.SHOP: Shop(),
            StateID.SCOREBOARD: Scoreboard(),
            StateID.OCEANMAP: OceanMap(),
        }
        self.current_state: State
        self.states_accessed: list[StateID] = []

        try:
            if common.IS_DISCORD_ALLOWED:
                    self.loop.run_until_complete(
                        asyncio.wait(
                            [self.loop.create_task(x) for x in [self.game(), self.discord_stuff()]],
                            return_when=asyncio.ALL_COMPLETED,
                        )
                    )
            else:
                asyncio.run(self.game())
        finally:
            common.ASSET_MANAGER.quit()
            common.INPUT_MANAGER.quit()
            common.SOUND_MANAGER.quit()
            common.SPRITE_MANAGER.quit()

            self.loop.stop()
            self.loop.close()

            for temp in common.TEMP_DIR.iterdir():
                os.remove(temp)

            common.TEMP_DIR.rmdir()

        raise SystemExit

    async def switch_state(self, state_id: StateID, shared_state_data: dict[str, typing.Any]) -> None:
        if len(self.states_accessed) != 0:
            self.current_state.unload()

        self.current_state = self.states[state_id]

        await self.current_state.prepare()

        self.states_accessed.append(state_id)

        await self.current_state.load(self.screen, self.draw_screen, self.sprites, shared_state_data)

        print(f"Switched to {type(self.current_state).__name__} state")

        # temporarily disabled until i figure out how to make it run alongside the main game and non-blocking
        # for state in self.current_state.next_states:
        #     await self.states[state].prepare()

    async def game(self) -> None:
        await self.switch_state(StateID.SPLASH, {})

        while common.IS_RUNNING:
            try:
                await common.ASSET_MANAGER.update()
                common.INPUT_MANAGER.update()
                await self.current_state.update()
                self.render()
            except StateSwitch as e:
                await self.switch_state(e.state_id, e.shared_state_data)

            await asyncio.sleep(0)

        pygame.quit()

    async def discord_stuff(self) -> None:
        common.DISCORD_MANAGER = DiscordRPCManager(self.loop)

        while common.IS_RUNNING:
            if not common.DISCORD_MANAGER.connected:
                await common.DISCORD_MANAGER.prepare()
            else:
                await common.DISCORD_MANAGER.update(self.current_state.desc)

            await asyncio.sleep(5)

        try:
            await common.DISCORD_MANAGER.quit()
        except RuntimeError:
            pass

    def render(self) -> None:
        common.WINDOW_SIZE = pygame.display.get_window_size()

        common.FINAL_SCREEN_SIZE = utils.aspectScale(*common.SCREEN_SIZE, *common.WINDOW_SIZE)

        if common.FLAG_OPENGL:
            self.pipeline.viewport = (
                (common.WINDOW_SIZE[0]-common.FINAL_SCREEN_SIZE[0])//2,
                (common.WINDOW_SIZE[1]-common.FINAL_SCREEN_SIZE[1])//2,
                *common.FINAL_SCREEN_SIZE
            )

            self.ctx.new_frame()

            self.screen_texture.clear()
            self.screen_texture.write(data=pygame.image.tobytes(self.screen, 'RGBA', flipped=(not common.RETRO_MODE)), size=common.SCREEN_SIZE)

            self.pipeline.render()

            pygame.display.flip()
            self.ctx.end_frame()
        else:
            pygame.display.update()

        self.screen.fill(colors.BLACK)
        self.draw_screen.fill(colors.TRANSPARENT)
