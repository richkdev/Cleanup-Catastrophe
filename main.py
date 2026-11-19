# /// script
# dependencies = [
#  "pygame-ce",
#  "zengl",
#  "numpy",
#  "pytmx",
#  "requests"
# ]
# ///

from os import chdir, path
chdir(path.dirname(path.abspath(__file__)))


if __name__ == "__main__":
    from scripts.game import Game
    game = Game()
    game.run()
