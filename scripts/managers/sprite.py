import pygame
import pytmx
import pathlib
import json

from scripts import common, utils

from scripts.managers.basemanager import BaseManager
from scripts.states.basestate import StateID
from scripts.sprites.sprites import RSprite, RGroup, WorldObject
from scripts.sprites.gui import GUISprite, Text, GUIGroup

_Sprite = RSprite | GUISprite
_Group = RGroup | GUIGroup

_T_Sprite = type[RSprite] | type[GUISprite]
_T_Group = type[RGroup] | type[GUIGroup]

SPRITE_NAME_DICT: dict[str, _T_Sprite] = {RSprite.__name__: RSprite}
for thing in RSprite.__subclasses__() + GUISprite.__subclasses__() + Text.__subclasses__():
    SPRITE_NAME_DICT.update({thing.__name__: thing})

GROUP_NAME_DICT: dict[str, _T_Group] = {RGroup.__name__: RGroup}
for thing in RGroup.__subclasses__() + GUIGroup.__subclasses__():
    GROUP_NAME_DICT.update({thing.__name__: thing})


def parse_sprite(sprite_data: dict) -> _Sprite:
    sprite_type = SPRITE_NAME_DICT.get(str(sprite_data.get('type', "RSprite")), RSprite)
    sprite = sprite_type(
        static_image_path=sprite_data.get('static_image_path'),
        sheet_path=sprite_data.get('sheet_path'),
        size=sprite_data.get('size', (1, 1)),
        pos=sprite_data.get('pos', (0, 0))
    )

    try:
        del sprite_data['type']
        del sprite_data['static_image_path']
        del sprite_data['sheet_path']
        del sprite_data['size']
        del sprite_data['pos']
    except KeyError:
        pass

    for name, val in sprite_data.items():
        sprite.set_data(name, val)

    return sprite


def parse_group(group_data: dict) -> _Group:
    group_type = GROUP_NAME_DICT.get(str(group_data.get('type', "RGroup")), RGroup)
    group = group_type(*[parse_sprite(sprite_data) for sprite_data in group_data.get('sprites', [])])

    return group


def parse_data(data: dict) -> _Group:
    data_type = data.get('type')

    if data_type in GROUP_NAME_DICT.keys():
        return parse_group(data)
    elif data_type in SPRITE_NAME_DICT.keys():
        return RGroup(parse_sprite(data))
    else:
        raise KeyError(f"invalid sprite/group data, received {data_type}")


def parse_tmx_map(tmx: pytmx.TiledMap) -> RGroup[WorldObject]:
    """
    modified ver of https://github.com/bitcraft/pytmx/blob/master/apps/pygame_demo.py.
    turns `TiledTileLayer` & `TiledImageLayer` into non-collideable visible sprites.
    turns `TiledObjectGroup` into collideable invisible sprites.
    """

    group: RGroup[WorldObject] = RGroup()
    pixel_size = tmx.width * tmx.tilewidth, tmx.height * tmx.tileheight

    for layer in tmx.layers:
        if isinstance(layer, pytmx.TiledTileLayer):
            spr = WorldObject(pos=((layer.offsetx, layer.offsety) + group.pos), size=pixel_size)
            spr.set_worldobj(str(layer.name))
            spr.set_data(str(layer.name), True)

            surface = pygame.Surface(spr.size, pygame.SRCALPHA)

            if tmx.orientation == "orthogonal":
                for x, y, image in layer.tiles():
                    image: pygame.Surface
                    surface.blit(image, (x * tmx.tilewidth, ((y+1) * tmx.tileheight) - image.size[1]))

            elif tmx.orientation == "isometric":
                # NOTE: UNTESTED
                ox = pixel_size[0] // 2
                tw2 = tmx.tilewidth // 2
                th2 = tmx.tileheight // 2
                for x, y, image in layer.tiles():
                    sx = x * tw2 - y * tw2
                    sy = x * th2 + y * th2
                    surface.blit(image, (sx + ox, sy))

            spr.set_image_surf(surface)
            spr.callibrate()

            group.add(spr)

        elif isinstance(layer, pytmx.TiledObjectGroup):
            for obj in layer:
                obj: pytmx.TiledObject

                spr = WorldObject(pos=((obj.x, obj.y) + group.pos), size=(obj.width, obj.height))
                spr.set_worldobj(str(layer.name), bool(obj.type == "Interactable"), bool(obj.type == "Collideable"))
                spr.set_data(str(obj.type), True)

                for prop, val in obj.properties.items():
                    spr.set_data(prop, val)

                surface = pygame.Surface(spr.size)

                if obj.image:
                    surface.blit(obj.image)

                spr.visible = 0
                spr.set_image_surf(surface)
                spr.callibrate()

                group.add(spr)

        elif isinstance(layer, pytmx.TiledImageLayer):
            spr = WorldObject(pos=group.pos)
            spr.set_worldobj(str(layer.name))
            spr.set_data(str(layer.name), True)

            if isinstance(layer.image, pygame.Surface):
                img = utils.multiply_image(layer.image, layer.image.size, (pixel_size[0] if bool(getattr(layer, "repeatx")) else common.SCREEN_SIZE[0], pixel_size[1] if (hasattr(layer, "repeaty")) else common.SCREEN_SIZE[1]))
                spr.set_image_surf(img)

            spr.callibrate()

            group.add(spr)
            group.change_layer(spr, -1)

    return group


class SpriteManager(BaseManager):
    """
    manager for automatically creating sprites (based on the sprite's class name) & place them based on parsed json data to be loaded for a state (based on state id)
    """

    def __init__(self):
        self.sprites: dict[StateID, _Group] = {}

    def get_sprites(self, state_id: StateID) -> _Group:
        return self.sprites[state_id]

    def add_sprites(self, state_id: StateID, data: dict):
        self.sprites[state_id] = parse_data(data)

    def add_sprites_map(self, state_id: StateID, map_path: pathlib.Path):
        self.sprites[state_id] = parse_tmx_map(pytmx.load_pygame(str(map_path)))

    def add_sprites_path(self, state_id: StateID, json_path: pygame.typing._PathLike):
        path = utils.newPath(str(json_path))
        data: dict = common.ASSET_DICT.get(path, json.loads(open(path).read())) # type: ignore

        self.add_sprites(state_id, data)

    def remove_sprite(self, state_id: StateID, sprite: _Sprite):
        self.sprites[state_id].remove(sprite)

    def remove_sprites(self, state_id: StateID):
        self.sprites[state_id].empty()

    def quit(self) -> None:
        sprite_list = list(self.sprites.keys())
        for state_id in sprite_list:
            self.sprites[state_id].empty()
            del self.sprites[state_id]
