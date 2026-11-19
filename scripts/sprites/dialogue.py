import pygame

from scripts import common, colors, utils, filehandling
from scripts.sprites.gui import GUIGroup, GUISprite, Text


EXAMPLE_DIALOGUE_SCENE = {
    "path": "paul.json",
    "animation": "normal",
    "name": "Paul Fischer",
    "text": "Hi there!"
}


class DialogueGroup(GUIGroup[GUISprite | Text]):
    """
    Sprite group for displaying dialogue with a character's potrait, consists of a `GUISprite` & `Text`.
    """

    def __init__(self, *sprites, pos: pygame.typing.Point | None = None):
        self.char_sprite = GUISprite()
        self.name_sprite = Text()
        self.text_sprite = Text()

        super().__init__(self.char_sprite, self.name_sprite, self.text_sprite, pos=pos)

    def set_dialogue(self, scene: dict[str, str] = EXAMPLE_DIALOGUE_SCENE, text_color: pygame.typing.ColorLike = colors.WHITE, bg_color: pygame.typing.ColorLike = colors.BLACK):
        self.char_sprite.set_spritesheet(utils.newPath("assets/img/dialogue/"+scene['path']))
        self.char_sprite.sheet.set_animation(scene['animation'])
        self.char_sprite.callibrate()
        self.char_sprite.size = self.char_sprite.image.size

        self.name_sprite.set_text(scene['name'], font=common.BIG_FONT, color=text_color, bg_color=bg_color)
        self.text_sprite.set_text(scene['text'], font=common.SMALL_FONT, color=text_color, bg_color=bg_color)

        self.char_sprite.move_to(self.pos)
        self.name_sprite.move_to((self.pos.x, self.pos.y+130))
        self.text_sprite.move_to((self.pos.x, self.pos.y+150))
