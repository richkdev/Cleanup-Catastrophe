import pygame
import numpy

from pygame.locals import *  # type: ignore

from scripts import common, colors, utils, filehandling
from scripts.managers.input import InputStuff

from scripts.states.basestate import State, StateID, StateSwitch
from scripts.sprites.sprites import *
from scripts.sprites.gui import *


class Catastrophe(State):
    is_gamemode = True
    desc = "catastrophe"

    def prepare_assets(self):
        self.assets_raw = [
            "assets/img/bg/",
            "assets/img/sprites/",
        ]

        self.sounds_raw = {
            "waiting": "assets/music/waiting.wav",
            "explode": "assets/sfx/explode.wav",
            "ding": "assets/sfx/ding.wav",
            "noTrash": "assets/sfx/noTrash.wav",
            "reelin": "assets/sfx/reelin.wav",
        }

    def prepare_sprites(self):
        self.score = 0

        self.background = RSprite(static_image_path=utils.newPath("assets/img/bg/waters.png"))

        self.rod = Rod(pos=(common.SCREEN_WIDTH/2, common.Y_BORDER))

        self.textDisplay = Statistic(pos=(5, 10))
        self.textDisplay.set_icon(image_path=utils.newPath("assets/img/ui/clock.png"), pos_ip=(0, 0))
        self.textDisplay.set_text(text="0", pos_ip=(20, 0))

        self.progress = ProgressBar(
            pos=(0, common.SCREEN_HEIGHT-8),
            size=(common.SCREEN_WIDTH, 8)
        )

        self.trashSprites: RGroup[Trash] = RGroup()

        trash_id_map = filehandling.make_trashmap((4, 8))
        self.start_pos = (common.SCREEN_WIDTH + common.X_BORDER, common.WATER_HEIGHT)
        self.distance_between_trash = (
            common.SCREEN_WIDTH / 10,
            common.SCREEN_HEIGHT / 10
        )

        min_score = self.shared_state_data.get('min_score', None)
        self.minimum_score = min_score if min_score != None else 10

        for row in range(len(trash_id_map)):
            for col in range(len(trash_id_map[0])):
                if trash_id_map[row][col] != 0:
                    t = Trash(
                        pos=(
                            (row * self.distance_between_trash[0] + self.start_pos[0]),
                            (col * self.distance_between_trash[1] + self.start_pos[1])
                        )
                    )
                    t.set_trash(
                        trash_type=trash_id_map[row][col],
                        trash_id=(row, col),
                        offset=16
                    )
                    self.trashSprites.add(t)

    def load_sprites(self):
        self.seed: float = float(self.shared_state_data.get('seed', common.RNG.uniform()) % 1)
        self.game_start_time = pygame.time.get_ticks()

        self.rod.durability = int(self.shared_state_data.get('rod.durability', self.rod.durability))

        self.sprites.add(
            self.background,
            self.trashSprites,
            self.textDisplay,
            self.progress,
            self.rod
        )

    def prepare_next_states(self):
        self.is_reloadable = True
        self.next_states = [
            StateID.LOBBY,
            StateID.SCOREBOARD,
        ]

    def load_assets(self):
        common.SOUND_MANAGER.bgm.play("waiting", -1)
        self._persistent_sfx_id = 0

    def logic(self):
        self.progress.set_progress(
            progress=(self.score / self.minimum_score * 100)
        )

        self.time = int((pygame.time.get_ticks() - self.game_start_time)/1000)

        self.textDisplay.set_text(f"{self.time}, {self.score}")

        if not any(not t.is_explosive for t in self.trashSprites) or self.score < 0:
            for i in self.trashSprites:
                i.kill()
                del i
            self.shared_state_data.update({'score': self.score})
            raise StateSwitch(StateID.SCOREBOARD, self.shared_state_data)

        for t in self.trashSprites:
            if t.is_explosive:
                t.velocity.x = -3
            else:
                t.velocity.x = -abs(common.RNG.uniform(4, 12) + self.seed)

            t.velocity.y = numpy.cos(pygame.time.get_ticks() / 100) * 5

            if t.rect.right <= 0:
                t.kill()
                del t

        match self.rod.is_fishing:
            case False:
                if common.INPUT_MANAGER.get_input(InputStuff.ACTION_LEFT) and self.rod.rect.left >= common.X_BORDER:
                    self.rod.velocity.x = -50
                elif common.INPUT_MANAGER.get_input(InputStuff.ACTION_RIGHT) and self.rod.rect.right <= common.SCREEN_WIDTH:
                    self.rod.velocity.x = +50
                else:
                    self.rod.velocity.x = 0

                if common.INPUT_MANAGER.get_input(InputStuff.ACTION_DOWN):
                    self.rod.move_to((self.rod.pos.x, self.rod.old_pos.y))
                    print("fishing!")
                    self.rod.is_fishing = True
                    self.rod.durability -= 1
                    self.rod.velocity.y = 50
                    self._persistent_sfx_id = common.SOUND_MANAGER.sfx.play("reelin", loop=-1, max_time=4000)

            case True:
                self.rod.velocity.x = 0

                if not (self.rod.velocity.y <= 0):
                    for collided in pygame.sprite.spritecollide(self.rod, self.trashSprites, False, pygame.sprite.collide_rect):
                        if isinstance(collided, Trash):
                            common.SOUND_MANAGER.sfx.stop_sfx(self._persistent_sfx_id)
                            match collided.is_explosive:
                                case True:
                                    self.score -= round(self.score*0.05, -1)
                                    common.SOUND_MANAGER.sfx.play("explode")
                                case False:
                                    self.score += 1
                                    common.SOUND_MANAGER.sfx.play("ding")
                            print(f"Session score: {self.score}, durability: {self.rod.durability}")
                            collided.kill()
                            del collided
                            self.rod.velocity.y = -self.rod.max_velocity.y

                    if self.rod.pos.y >= common.SCREEN_HEIGHT:
                        self.rod.velocity.y = -self.rod.max_velocity.y
                        common.SOUND_MANAGER.sfx.play("noTrash")

                else:
                    if round(self.rod.pos.y, -1) == round(self.rod.old_pos.y, -1):
                        self.rod.is_fishing = False
                        self.rod.velocity.y = 0
                        self.rod.move_to((self.rod.pos.x, self.rod.old_pos.y))

        pygame.draw.line(
            self.draw_screen, colors.DARKRED,
            (self.rod.rect.centerx, 0),
            (self.rod.rect.centerx, self.rod.pos.y),
            1
        )

        if common.INPUT_MANAGER.get_input_jp(InputStuff.ACTION_CANCEL) or self.time >= 60:
            self.rod.kill()
            raise StateSwitch(StateID.LOBBY, self.shared_state_data)
