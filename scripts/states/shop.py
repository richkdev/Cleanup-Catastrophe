import pygame

from scripts import common, colors, utils, filehandling
from scripts.managers.input import InputStuff

from scripts.states.basestate import State, StateID, StateSwitch
from scripts.sprites.sprites import *
from scripts.sprites.gui import *


class Shop(State):
    is_gamemode = False
    desc = "Lookin\' for things to buy... or not."

    async def prepare_assets(self):
        self.assets_raw = []

        self.sounds_raw = {
            "straight-fundamentals": "assets/music/straight-fundamentals.wav"
        }

    async def prepare_sprites(self):
        common.SPRITE_MANAGER.add_sprites_path(StateID.SHOP, "assets/layouts/shop.json")
        self.buttons: ButtonGroup

        self.text_title = Text()
        self.text_title.set_text("press enter once to check the item desc\npress enter twice to buy the item", color=colors.WHITE)

        self.modal = TextModal(pos=(0, 0))

    def show_shop_item_desc(self, name: str, desc: str):
        self.modal.move_to((common.SCREEN_WIDTH/2, 8))
        self.modal.heading_text.set_text(name, bg_color=colors.WHITE)
        self.modal.desc_text.move_ip((0, 16))
        self.modal.desc_text.set_text(desc, bg_color=colors.WHITE)

    def buy_shop_item(self, price: int, item_id: str, item_quantity: int):
        self.money -= price
        inventory_temp = dict(self.shared_state_data.get('inventory', {}))
        new_item_quantity = item_quantity + int(inventory_temp.get(item_id, 0))
        inventory_temp.update({item_id: new_item_quantity})

        self.shared_state_data.update({
            'money': self.money,
            'inventory': inventory_temp
        })

        print(f"money now at {self.money}, quantity of {item_id} at {new_item_quantity}")

    async def load_sprites(self):
        self.money = int(self.shared_state_data.get('money', -1))

        self.buttons = common.SPRITE_MANAGER.get_sprites(StateID.SHOP)
        for b in self.buttons:
            b.set_clicks(0)
            b.set_button(
                lambda
                    clicks=b.total_clicks,
                    data=b.data['shop_data'],
                    show_desc=self.show_shop_item_desc,
                    buy_item=self.buy_shop_item:
                        show_desc(data['name'], data['desc']) if clicks % 2 == 0
                        else buy_item(data['price'], data['id'], data['quantity'])
                        # TODO: make it so that it doesnt replace the current item's stats n stuff
            )

        self.show_shop_item_desc("", "")

        self.sprites.add(self.text_title, self.buttons, self.modal)

    async def load_assets(self):
        common.SOUND_MANAGER.bgm.play("straight-fundamentals", loop=-1)

    async def prepare_next_states(self):
        self.is_reloadable = True
        self.next_states = [
            StateID.LOBBY
        ]

    async def logic(self):
        self.buttons.move_cursor_ip(common.INPUT_MANAGER.get_input_jp(InputStuff.ACTION_RIGHT) - common.INPUT_MANAGER.get_input_jp(InputStuff.ACTION_LEFT))
        self.buttons.move_cursor_ip(5 * (common.INPUT_MANAGER.get_input_jp(InputStuff.ACTION_DOWN) - common.INPUT_MANAGER.get_input_jp(InputStuff.ACTION_UP)))

        for sprite in self.buttons:
            sprite.is_hovered = self.buttons.get_button_at_cursor() == sprite

            if not sprite.is_hovered and sprite.total_clicks != 0:
                sprite.set_clicks(0)

        if common.INPUT_MANAGER.get_input_jp(InputStuff.ACTION_CONFIRM):
            self.buttons.click_button_at_cursor()

        if common.INPUT_MANAGER.get_input_jp(InputStuff.ACTION_CANCEL):
            raise StateSwitch(StateID.LOBBY, self.shared_state_data)
