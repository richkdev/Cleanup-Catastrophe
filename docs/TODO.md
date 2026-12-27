# todo list

## code

- [x] custom sizes for the spritesheet splitter, but same hitbox rect & diff image rects, with subsurface frame pos & size stored in json
- [x] seperate state manager from discord presence manager, for cleaner codebase
- [ ] make dialogue engine, with dialogue stored in json
- [x] turn lobby state data into tiled map
- [x] refactor so that each sprite takes the same params and make a custom group for supporting drawing sprites with an offset
- [x] fix default frag & vert shader
- [x] port crt shader for `moderngl` to `zengl` with pygbag compat in mind
- [x] overhaul state management so that it doesnt inherit `Game` since it'll cause memory issues later and set all states as enums & as items on a dictionary
- [ ] detect cmdline args when run thru cmd line, using `argparse` (e.g. `--debug` to log everything into the file), when using pygbag: [reference](https://discord.com/channels/772505616680878080/971360806287577098/1292327416957636671)
- [x] turn discord presence into async
- [x] make loading screen and async loading functions (loads state, assets, etc) **(WIP)**
- [x] use gh ci cd for building the game
- [x] make `BGMManager` (for background music, use pygame.mixer.music) and `SFXManager` (for realtime sound playback, use pygame.mixer.Sound) since they handle songs n stuff differently and use less memory [reference](https://discord.com/channels/772505616680878080/971360806287577098/1488538747094958261)
- [x] make `AssetManager` for handling loading of all assets (sounds, surfaces, etc.)
- [x] make `InputManager` for handling input from multiple sources (keyboard, mouse, gamepad, etc.)
- [x] implement our own gui elements n stuff
- [ ] add normal maps stuff for dynamic lighting, based on this [explanation](https://www.youtube.com/watch?v=z11ftPwSLyI&t=14s) & [example](https://api.arcade.academy/en/stable/example_code/normal_mapping.html)

## art

- [ ] recolor all sprites using sega genesis palette (might not do cuz im lazy, ill prolly make a generator for that lol)
- [ ] make intro cutscene
- [x] make new sprites **(WIP)**

## gameplay

- [x] remake story **(WIP)**
- [x] add bombs which you cant pick up, decreases your fishing rod durability **(WIP)**
- [x] make a hub world for menu select
- [ ] make it so that we have an inventory system, so that we can manage fishing rod and upgrade stuff
- [ ] make levels to teach new players how to play
- [ ] add a shop system to purchase new rods using trash (e.g. premium fishing rod with 250 durability for 500 trash?)
- [x] fix catastrophe gamemode so that the trash actually moves into the screen like how animal restaurant does it, with more trash floating in as you wait more, might want to use binomial distribution for that
- [ ] MAKE BARTERING STATE, ACCESSIBLE EITHER FROM LOBBY OR SHOP
