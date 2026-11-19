import pygame
import pathlib
import typing
import platform

from json import dump

from scripts import common
from scripts.sprites.trash import TrashType


def download_file_web(path: pathlib.Path):
    if common.IS_PYGBAG:
        platform.window.MM.download(path) # type: ignore


def save_item_web(item: str, value: typing.Any):
    if common.IS_PYGBAG:
        platform.window.localStorage.setItem(item, value) # type: ignore


def get_item_web(item: str) -> typing.Any:
    if common.IS_PYGBAG:
        return platform.window.localStorage.getItem(item) # type: ignore


def remove_item_web(item: str):
    if common.IS_PYGBAG:
        platform.window.localStorage.removeItem(item) # type: ignore


def save_item_local(item: str, value: typing.Any):
    common.SAVEFILE.update({item: value})
    dump(common.SAVEFILE, open(common.SAVEFILE_PATH, "w"), indent=4)


def get_item_local(item: str) -> typing.Any:
    return common.SAVEFILE.get(item)


def make_trashmap(size: pygame.typing.IntPoint = (4, 4)) -> list[list[TrashType]]:
    map = [[TrashType(common.RNG.choice(list(TrashType))) for _ in range(size[0])] for _ in range(size[1])]
    return map
