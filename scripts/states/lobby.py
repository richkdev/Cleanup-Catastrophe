import pygame

from scripts import common, utils
from scripts.managers.input import InputStuff

from scripts.states.basestate import State, StateID, StateSwitch
from scripts.sprites.sprites import *
from scripts.sprites.gui import *


class Lobby(State):
    is_gamemode = False
    desc = "At the lobby..."

    async def prepare_assets(self):
        self.assets_raw = [
            "assets/img/bg/",
            "assets/img/sprites/",
        ]

        self.sounds_raw = {
            "supadood": "assets/music/supadood.wav",
            "explode": "assets/sfx/explode.wav",
            "getTrash": "assets/sfx/getTrash.wav",
            "noTrash": "assets/sfx/noTrash.wav",
        }

    async def prepare_next_states(self):
        self.is_reloadable = False
        self.next_states = [
            StateID.SHOP,
            StateID.OCEANMAP,
            StateID.SCOREBOARD,
        ]

    async def prepare_sprites(self):
        self.stat_trash = Statistic(pos=(5, 10))
        self.stat_trash.set_icon(utils.newPath("assets/img/ui/trash_icon.png"))
        self.stat_trash.set_text(pos_ip=(20, 0))

        self.stat_money = Statistic(pos=(5, 35))
        self.stat_money.set_icon(utils.newPath("assets/img/ui/coin.png"))
        self.stat_money.set_text(pos_ip=(20, 0))

        common.SPRITE_MANAGER.add_sprites_map(StateID.LOBBY, utils.newPath("assets/layouts/lobby.tmx"))
        self.map_group: RGroup[WorldObject] = common.SPRITE_MANAGER.get_sprites(StateID.LOBBY)
        self.collideables: RGroup[WorldObject] = RGroup()
        self.interactables: RGroup[WorldObject] = RGroup()
        self.clouds_group: RGroup[WorldObject] = RGroup()
        self.start_pos: pygame.Vector2
        self.background_wo: WorldObject

        for spr in self.map_group:
            if spr.collideable:
                self.collideables.add(spr)
            if spr.interactable:
                self.interactables.add(spr)
            if spr.data.get("Player"):
                self.start_pos = spr.pos
            if spr.data.get("Cloud"):
                self.clouds_group.add(spr)
            if spr.data.get("BackgroundLayer"):
                self.background_wo = spr
                self.map_group.remove(self.background_wo)

        self.player = Player(pos=common.SCREEN_MIDDLE)
        self.player.set_collideables(self.collideables)

        self.background_wo.move_to((0, 0))
        self.map_group.move_ip(common.SCREEN_MIDDLE-self.start_pos)

        self.map_vel = pygame.Vector2()

    async def load_sprites(self):
        self.stat_trash.set_text(str(self.shared_state_data.get('trash_collected', 0)))

        self.money = int(self.shared_state_data.get('money', 0))
        self.stat_money.set_text(str(self.money))
        self.shared_state_data.update({'money': self.money})

        prev_score = int(self.shared_state_data.get('trash_collected', 0))
        session_score = int(self.shared_state_data.get('session_score', 0))
        new_score = prev_score + session_score
        self.stat_trash.set_text(str(new_score))
        self.shared_state_data.update({'trash_collected': new_score})

        if self.shared_state_data.get('session_score'):
            del self.shared_state_data["session_score"]

        self.sprites.add(
            self.background_wo,
            self.map_group,
            self.player,
            self.stat_trash,
            self.stat_money,
        )

    async def load_assets(self):
        common.SOUND_MANAGER.bgm.play("supadood", -1)

    async def logic(self):
        for cloud in self.clouds_group:
            if cloud.pos.x >= common.SCREEN_WIDTH*1.5:
                cloud.move_to((-common.SCREEN_WIDTH/2, cloud.pos.y))
            cloud.velocity.x = common.RNG.uniform(0, 10)

        if common.INPUT_MANAGER.get_input(InputStuff.ACTION_LEFT):
            self.map_vel.x -= self.player.acceleration.x if abs(self.map_vel.x) < self.player.max_velocity.x else 0
        elif common.INPUT_MANAGER.get_input(InputStuff.ACTION_RIGHT):
            self.map_vel.x += self.player.acceleration.x if abs(self.map_vel.x) < self.player.max_velocity.x else 0
        else:
            if self.player.is_grounded and self.map_vel.x != 0:
                dir_x = int(self.map_vel.x/abs(self.map_vel.x))
                self.map_vel.x -= dir_x * common.FRICTION

        if common.INPUT_MANAGER.get_input(InputStuff.ACTION_UP):
            self.player.jump()

        # crude cam implementation, will change later
        self.map_vel.y = pygame.math.lerp(self.map_vel.y, self.player.velocity.y, 0.5)

        self.map_group.move_parallax(-self.map_vel*self.dt)

        if self.player.collision():
            if self.player.is_side_colliding:
                # NOTE: remove x vel when colliding with wall
                self.map_vel.x = 0

            self.player.move_ip((self.player.old_pos.x - self.player.pos.x, 0))
            self.map_group.move_parallax(self.map_vel*self.dt)

        collided_sprite = pygame.sprite.spritecollideany(self.player, self.interactables, None)

        if isinstance(collided_sprite, WorldObject) and collided_sprite.interactable and common.INPUT_MANAGER.get_input_jp(InputStuff.ACTION_CONFIRM):
            print("interacted with an interactable worldobject")

            # in each of these checks we could do something special like play a sound effect.
            # it's kinda hardcoded rn but i'll change it later

            common.SOUND_MANAGER.sfx.play(collided_sprite.data["play_sound"])

            raise StateSwitch(StateID(str(collided_sprite.data["state_id"]).lower()), self.shared_state_data)
