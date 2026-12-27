from kivy.core.audio import SoundLoader

MUSIC = {
    "menu": "sounds/music_menu.ogg",
    "game": "sounds/music_game.ogg",
}
EFFECTS = {
    "chip": "sounds/chips.mp3",
    "card": "sounds/deal_card.wav",
    "shuffle": "sounds/shuffle_deck.wav",
}


class Audio:
    """Loads each sound once. A missing sound never stops the game."""

    def __init__(self):
        self._sounds = {
            name: SoundLoader.load(path) for name, path in {**MUSIC, **EFFECTS}.items()
        }
        self._music = None

    def play(self, name):
        sound = self._sounds.get(name)
        if sound:
            sound.stop()
            sound.play()

    def play_music(self, name):
        if name == self._music:
            return
        current = self._sounds.get(self._music)
        if current:
            current.stop()
        self._music = name
        sound = self._sounds.get(name)
        if sound:
            sound.loop = True
            sound.play()
