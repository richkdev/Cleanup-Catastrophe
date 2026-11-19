import pygame
import os
import pathlib
import enum
import json

from scripts import common, utils
from scripts.managers.basemanager import BaseManager

@enum.unique
class InputStuff(enum.StrEnum):
    ACTION_CONFIRM = enum.auto()
    ACTION_CANCEL = enum.auto()

    ACTION_LEFT = enum.auto()
    ACTION_RIGHT = enum.auto()
    ACTION_UP = enum.auto()
    ACTION_DOWN = enum.auto()


def is_joystick_axis(name: str) -> bool:
    if "JOYSTICK_AXIS_" in name:
        return True
    elif "JOYSTICK_BUTTON_" in name:
        return False
    else:
        raise ValueError(name)


def parse_joy_axis(name: str) -> int:
    return int(name.removeprefix("JOYSTICK_AXIS_"))


def parse_joy_button(name: str) -> int:
    return int(name.removeprefix("JOYSTICK_BUTTON_"))


class InputManager(BaseManager):
    """
    manager for simplifying mapping input. converts scancode wrapper to a
    """

    def __init__(self):
        self.input_map: dict[InputStuff, list[int]] = {}

        self.events: list[pygame.Event] = []
        self.key: pygame.key.ScancodeWrapper
        self.key_jp: pygame.key.ScancodeWrapper
        self.mouse: pygame.Vector2 = pygame.Vector2()
        self.mouse_rel: pygame.Vector2 = pygame.Vector2()

        self.joystick: pygame.joystick.JoystickType
        # self.joystick_axis_map: dict[InputStuff, list[str]] = {}
        self.joystick_button_map: dict[InputStuff, list[str]] = {}
        self.joysticks: dict[int, pygame.joystick.JoystickType] = {}

    def load_input_map(self, json_path: pathlib.Path):
        path = utils.newPath(str(json_path))
        data: dict[str, list[str]]

        if not path.exists():
            path = common.TEMPLATE_INPUT_MAP_PATH

        data = common.ASSET_DICT.get(path, json.loads(open(path).read())) # type: ignore

        for input_name, raw_codes in data.items():
            self.set_mapping(InputStuff(input_name.lower()), raw_codes)

    def set_mapping(self, input_name: InputStuff, raw_codes: list[str]):
        for code in raw_codes:
            try:
                new_code = pygame.key.key_code(code)
            except ValueError:
                if "JOYSTICK_BUTTON_" in code:
                    try:
                        self.joystick_button_map[input_name]
                    except KeyError:
                        self.joystick_button_map[input_name] = []
                    self.joystick_button_map[input_name].append(code)

                # elif "JOYSTICK_AXIS_" in code:
                #     try:
                #         self.joystick_axis_map[input_name]
                #     except KeyError:
                #         self.joystick_axis_map[input_name] = []
                #     self.joystick_axis_map[input_name].append(code)
            else:
                try:
                    self.input_map[input_name]
                except KeyError:
                    self.input_map[input_name] = []
                self.input_map[input_name].append(new_code)

    def update(self):
        # NOTE: exclusive to pygbag, getting events must be done after getting key presses. see https://discord.com/channels/772505616680878080/971360806287577098/1349524976922918923

        self.key = pygame.key.get_pressed()
        self.key_jp = pygame.key.get_just_pressed()
        self.mouse.x, self.mouse.y = pygame.mouse.get_pos(False)
        self.mouse_rel.x, self.mouse_rel.y = pygame.mouse.get_rel()
        self.events = pygame.event.get()

        for event in self.events:
            if event.type == pygame.JOYDEVICEADDED:
                joy = pygame.joystick.Joystick(event.device_index)
                joy_id = joy.get_instance_id()
                self.joysticks[joy_id] = joy
                print(f"Joystick {joy_id} connected, with GUID {joy.get_guid()}")

                if len(self.joysticks) == 1:
                    self.set_joystick_default(joy_id) # NOTE: first joystick will be set as default

            if event.type == pygame.JOYDEVICEREMOVED:
                if event.instance_id in self.joysticks:
                    self.disconnect_joystick(event.instance_id)

    def get_input_map(self) -> dict[InputStuff, list[int]]:
        return self.input_map

    def get_joystick_button_map(self) -> dict[InputStuff, list[str]]:
        return self.joystick_button_map

    def get_event(self) -> list[pygame.Event]:
        return self.events

    def get_input(self, input_name: InputStuff) -> bool:
        return self.get_key(input_name) or any(self.get_joystick_button(parse_joy_button(b)) for b in self.joystick_button_map.get(input_name, []))

    def get_input_jp(self, input_name: InputStuff) -> bool:
        return self.get_key_jp(input_name) or any(self.get_joystick_button(parse_joy_button(b)) for b in self.joystick_button_map.get(input_name, []))

    def get_key(self, input_name: InputStuff) -> bool:
        return any(self.key[key] for key in self.input_map.get(input_name, []))

    def get_key_jp(self, input_name: InputStuff) -> bool:
        return any(self.key_jp[key] for key in self.input_map.get(input_name, []))

    def get_mouse(self) -> pygame.Vector2:
        return self.mouse

    def get_mouse_rel(self) -> pygame.Vector2:
        return self.mouse_rel

    def set_joystick_default(self, joystick_id: int):
        self.joystick = self.joysticks[joystick_id]
        print(f"Joystick {joystick_id} set as default")

    def get_joystick_axis(self, axis_id: int) -> float:
        return self.joystick.get_axis(axis_id) if len(self.joysticks) != 0 else False

    def get_joystick_button(self, button_id: int) -> bool:
        return self.joystick.get_button(button_id) if len(self.joysticks) != 0 else False

    def set_joystick_rumble(self, low: float, high: float, duration: int) -> bool:
        return self.joystick.rumble(low, high, duration)

    def disconnect_joystick(self, joystick_id: int):
        del self.joysticks[joystick_id]
        print(f"Joystick {joystick_id} disconnected")

    def quit(self):
        joy_id_list = list(self.joysticks.keys())
        for joy_id in joy_id_list:
            self.disconnect_joystick(joy_id)
