import pygame
import numpy

from scripts import common, utils
from scripts.sprites.basesprite import *
from scripts.sprites.sheet import *
from scripts.filehandling import *

from scripts.sprites.trash import Trash


class WorldObject(RSprite):
    """
    Sprite class for interactable and/or collideable objects
    """

    def set_worldobj(self, desc: str = "lipsum", interactable: bool = False, collideable: bool = False):
        self.interactable = interactable
        self.collideable = collideable
        self.desc = desc


class Player(RSprite):
    def __init__(
        self,
        static_image_path: pygame.typing._PathLike | None = common.TEMPLATE_IMAGE_PATH,
        sheet_path: pygame.typing._PathLike | None = None,
        size: pygame.typing.IntPoint = (24, 44),
        pos: pygame.typing.Point = (0, 0),
        *groups
    ):
        super().__init__(None, utils.newPath("assets/img/sprites/paul.json"), (24, 44), pos, *groups)

        self.jump_strength = common.GRAVITY*30
        self.acceleration.x, self.acceleration.y = 2.5, common.GRAVITY
        self.max_velocity.x = 300

        self.is_colliding: bool = False
        self.is_grounded: bool = False
        self.is_side_colliding: bool = False

    def set_collideables(self, collideables: RGroup[WorldObject]):
        self.collideables = collideables

    def animate(self):
        self.image = self.sheet.draw(flip_x=bool(self.velocity.x < 0), flip_y=False)
        self.sheet.update(self.dt*5 if self.is_grounded else self.velocity.x/1000)

        if self.velocity.x != 0:
            self.sheet.set_animation("run")
        else:
            self.sheet.set_animation("idle")

    def jump(self):
        if self.is_grounded:
            self.is_grounded = False
            self.velocity.y = -self.jump_strength

    def collision(self) -> bool:
        # slightly modded ver of https://github.com/sloukit/pydew-valley-uzh/blob/main/src/sprites/entities/entity.py#L170

        colliding_rect = None

        for obj in self.collideables:
            if isinstance(obj, WorldObject) and obj.collideable and obj.rect.colliderect(self.rect) and self != obj:
                colliding_rect = obj.rect
                distances_rect = obj.rect

                distances = (
                    abs(self.rect.right - distances_rect.left),
                    abs(self.rect.left - distances_rect.right),
                    abs(self.rect.bottom - distances_rect.top),
                    abs(self.rect.top - distances_rect.bottom),
                )

                shortest_distance = min(distances)
                if shortest_distance == distances[0]:
                    self.rect.right = colliding_rect.left
                    self.is_side_colliding = True

                if shortest_distance == distances[1]:
                    self.rect.left = colliding_rect.right
                    self.is_side_colliding = True

                if shortest_distance == distances[2]:
                    self.rect.bottom = colliding_rect.top
                    self.is_grounded = True

                if shortest_distance == distances[3]:
                    self.rect.top = colliding_rect.bottom

                self.pos.x, self.pos.y = self.rect.x, self.rect.y

        return bool(colliding_rect)

    def move(self):
        self.is_side_colliding = False
        self.is_colliding = self.collision()
        self.velocity.y += self.acceleration.y if not self.is_grounded else -self.velocity.y


class Rod(RSprite):
    def __init__(
        self,
        static_image_path: pygame.typing._PathLike | None = common.TEMPLATE_IMAGE_PATH,
        sheet_path: pygame.typing._PathLike | None = None,
        size: pygame.typing.IntPoint = (1, 1),
        pos: pygame.typing.Point = (0, 0),
        *groups
    ):
        super().__init__(None, utils.newPath("assets/img/sprites/fishrod.json"), (11, 14), pos, *groups)

        self.is_fishing: bool = False
        self.set_rod()

    def set_rod(self, durability: int = 20, vel: pygame.typing.Point = (50, 80)):
        self.durability: int = durability
        self.max_velocity.x, self.max_velocity.y = vel


class MenuLogo(RSprite):
    def __init__(
        self,
        static_image_path: pygame.typing._PathLike | None = common.TEMPLATE_IMAGE_PATH,
        sheet_path: pygame.typing._PathLike | None = None,
        size: pygame.typing.IntPoint = (234, 73),
        pos: pygame.typing.Point = (0, 0),
        *groups
    ):
        super().__init__(utils.newPath("assets/img/ui/logo.png"), None, (234, 73), pos, *groups)

        self.image = pygame.transform.smoothscale_by(self.image, 0.3)

        self.callibrate()

    def move(self):
        super().move()

        self.velocity.y = numpy.cos(pygame.time.get_ticks() / 100) * 25
