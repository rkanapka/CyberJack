from pathlib import Path

from kivy.config import Config

Config.set("graphics", "width", "1280")
Config.set("graphics", "height", "720")
Config.set("graphics", "minimum_width", "800")
Config.set("graphics", "minimum_height", "450")
Config.set("input", "mouse", "mouse,disable_multitouch")

# Kivy reads Config on import, so the imports below must come after it
from kivy.app import App
from kivy.lang import Builder
from kivy.resources import resource_add_path
from kivy.uix.screenmanager import FadeTransition, ScreenManager

import ui.widgets  # noqa: F401  (used in main.kv)
from screens.active_game import ActiveGame
from screens.main_menu import MainMenu
from ui.audio import Audio

resource_add_path(str(Path(__file__).parent))


class CyberJack(App):
    title = "CyberJack"
    icon = "images/chip.ico"

    def build(self):
        self.audio = Audio()
        Builder.load_file("main.kv")
        manager = ScreenManager(transition=FadeTransition(duration=0.4))
        manager.add_widget(MainMenu(name="menu"))
        manager.add_widget(ActiveGame(name="game"))
        return manager

    def on_start(self):
        self.audio.play_music("menu")

    def open_screen(self, name):
        self.root.current = name
        self.audio.play_music(name)


if __name__ == "__main__":
    CyberJack().run()
