import pygame

from scripts import common, colors, utils, filehandling
from scripts.managers.input import InputStuff

from scripts.states.basestate import State, StateID, StateSwitch
from scripts.sprites.sprites import *
from scripts.sprites.gui import *


class Scoreboard(State):
    is_gamemode = False
    desc = "Lookin\' at the scoreboard."

    async def prepare_assets(self):
        self.assets_raw = [
            str(common.SAVEFILE_PATH)
        ]

        self.sounds_raw = {
            "wake-up-call": "assets/music/pause.wav"
        }

    async def prepare_sprites(self):
        self.text_input_place: str = ""

        self.text_input = TextInput()

    async def load_sprites(self):
        if bool(self.shared_state_data.get('session_score')):
            self.text_input.set_input_mode(True)
            self.text_input_place = ""
        else:
            await self.show_scores_online()

        self.sprites.add(self.text_input)

    async def prepare_next_states(self):
        self.is_reloadable = True
        self.next_states = [
            StateID.LOBBY
        ]

    async def load_assets(self):
        if common.ONLINE_MODE:
            self.server_path_to_user = common.SERVER_ADDRESS/"new_user"
            self.server_path_to_key = common.SERVER_ADDRESS/"new_key"

            #############

            temp: pathlib.Path = await utils.fetch_get(
                self.server_path_to_user
            ) # type: ignore

            common.ASSET_MANAGER.add_asset(temp, self.server_path_to_user)

            try:
                common.USER_ID
            except AttributeError:
                if (wait_for_it:=common.ASSET_DICT.get(self.server_path_to_user)) == None:
                    common.USER_ID = str(dict(json.loads(await common.ASSET_MANAGER.get_asset(self.server_path_to_user)))['user_id'])
                else:
                    common.USER_ID = str(wait_for_it['user_id'])

            #############

            temp = await utils.fetch_get(
                self.server_path_to_key,
                data={
                    "user_id": common.USER_ID
                }
            ) # type: ignore

            common.ASSET_MANAGER.add_asset(temp, self.server_path_to_key)

            try:
                common.API_KEY
            except AttributeError:
                if (wait_for_it:=common.ASSET_DICT.get(self.server_path_to_user)) == None:
                    common.API_KEY = str(json.loads(await common.ASSET_MANAGER.get_asset(self.server_path_to_user))['user_id'])
                else:
                    common.API_KEY = str(wait_for_it['api_key'])

        common.SOUND_MANAGER.bgm.play("wake-up-call")

    async def logic(self):
        if self.text_input.can_input:
            if common.IS_PYGBAG:
                fufu = platform.window.prompt("insert username for leaderboard") # type: ignore -> blocking io
                if fufu != None:
                    self.text_input_place = str(fufu)
                    self.text_input.confirm()
            else:
                pygame.key.set_text_input_rect((0, 0, common.SCREEN_HEIGHT/2, common.SCREEN_WIDTH))

                for event in common.INPUT_MANAGER.get_event():
                    if event.type == pygame.TEXTINPUT:
                        self.text_input_place += event.text
                    if event.type == pygame.TEXTEDITING:
                        temp = list(self.text_input_place)
                        temp[event.start:(event.start+event.length)] = event.text
                        self.text_input_place = "".join(temp)

                if common.INPUT_MANAGER.get_input_jp(InputStuff.ACTION_CONFIRM) and len(self.text_input_place) > 0:
                    self.text_input.confirm()
                    player_score = int(self.shared_state_data.get('session_score', 0))
                    player_name = self.text_input_place

                    if common.ONLINE_MODE:
                        await utils.fetch_post(f"{common.SERVER_ADDRESS}/update_scores",
                            headers={
                                "x-cc-api-key": common.API_KEY
                            },
                            data={
                                "user_id": common.USER_ID,
                                "name": player_name,
                                "score": player_score
                            }
                        )

                        await self.show_scores_online()
                    else:
                        fafa: list[dict[str, str|int]] = filehandling.get_item_local("scores")

                        for entry in fafa:
                            player_exists = False
                            if str(entry['name']) == player_name:
                                player_exists = True
                                if int(entry['score']) < player_score:
                                    entry['score'] = player_score
                                if not player_exists:
                                    fafa.append({"name": player_name, "score": player_score})

                        filehandling.save_item_local("scores", fafa)

                        await self.show_scores()

        self.text_input.set_text(self.text_input_place, color=colors.WHITE)

        if common.INPUT_MANAGER.get_input_jp(InputStuff.ACTION_CANCEL):
            raise StateSwitch(StateID.LOBBY, self.shared_state_data)

    async def show_scores(self):
        common.SAVEFILE = common.ASSET_DICT.get(common.SAVEFILE_PATH, json.loads(open(common.SAVEFILE_PATH).read()))
        common.ASSET_DICT[common.SAVEFILE_PATH] = common.SAVEFILE # type: ignore -> lmao

        temp = filehandling.get_item_local("scores")
        text = ""

        for i in temp:
            text += f"{(i['name'])}: {i['score']}\n"

        self.text_input_place = text

    async def show_scores_online(self, entries: int = 5):
        temp = common.SERVER_ADDRESS/f"get_scores/{entries}"

        if (wait_for_it:=str(common.ASSET_DICT.get(temp))) == None:
            self.text_input_place = str(await common.ASSET_MANAGER.get_asset(temp))
        else:
            self.text_input_place = wait_for_it
