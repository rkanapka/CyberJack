from kivy.animation import Animation
from kivy.app import App
from kivy.clock import Clock
from kivy.properties import BooleanProperty, NumericProperty, StringProperty
from kivy.uix.screenmanager import Screen

from core.game import Game, Phase, Result
from ui.widgets import CardImage

CARD_WIDTH, CARD_HEIGHT = 178, 249
DEALER_TOP, PLAYER_TOP = 78, 484
TABLE_CENTER, HAND_WIDTH = 800, 600
DECK_BOX = [1700, 60, CARD_WIDTH, CARD_HEIGHT]  # just outside the window

DEAL_DELAY = 0.22
DEALER_DELAY = 0.8


class ActiveGame(Screen):
    CURRENCY = "€$"

    phase = StringProperty(Phase.BETTING.value)
    busy = BooleanProperty(False)  # cards are moving, so buttons are off
    balance = NumericProperty(0)
    bet = NumericProperty(0)
    player_total = StringProperty("")
    dealer_total = StringProperty("")
    message = StringProperty("")
    next_text = StringProperty("Next round")
    can_double = BooleanProperty(False)

    def __init__(self, **kwargs):
        self.game = Game()
        self.player_cards = []
        self.dealer_cards = []
        super().__init__(**kwargs)
        self._refresh()

    # --- buttons ---

    def place_bet(self, amount):
        if self.game.place_bet(amount):
            self._sound("chip")
            self._refresh()

    def clear_bet(self):
        if self.game.clear_bet():
            self._sound("chip")
            self._refresh()

    def deal(self):
        old_deck = self.game.deck
        if self.busy or not self.game.deal():
            return
        if self.game.deck is not old_deck:
            self._sound("shuffle")
        self.busy = True
        self._refresh()
        player, dealer = self.game.player.cards, self.game.dealer.cards
        steps = [
            lambda: self._show_player_card(player[0]),
            lambda: self._show_dealer_card(dealer[0]),
            lambda: self._show_player_card(player[1]),
            lambda: self._show_dealer_card(None),
            self._after_move,
        ]
        for i, step in enumerate(steps):
            Clock.schedule_once(lambda _, step=step: step(), i * DEAL_DELAY)

    def hit(self):
        self._player_move(self.game.hit)

    def double(self):
        self._player_move(self.game.double)

    def stand(self):
        if not self.busy and self.game.stand():
            self._after_move()

    def next_round(self):
        if self.busy or not self.game.next_round():
            return
        for card in self.player_cards + self.dealer_cards:
            Animation.cancel_all(card)
            self.ids.stage.remove_widget(card)
        self.player_cards, self.dealer_cards = [], []
        self.player_total = self.dealer_total = self.message = ""
        self._refresh()

    # --- flow of a round ---

    def _player_move(self, move):
        if self.busy or not move():
            return
        self._show_player_card(self.game.player.cards[-1])
        self._after_move()

    def _after_move(self):
        """Give the turn back to the player, or play the round to its end."""
        self.busy = self.game.phase is not Phase.PLAYER
        self._refresh()
        if self.busy:
            Clock.schedule_once(self._reveal_dealer_card, DEALER_DELAY / 2)

    def _reveal_dealer_card(self, _):
        self._sound("card")
        self.dealer_cards[1].card_name = self.game.dealer.cards[1].name
        self._update_dealer_total()
        Clock.schedule_once(self._dealer_step, DEALER_DELAY)

    def _dealer_step(self, _):
        if self.game.dealer_step():
            self._show_dealer_card(self.game.dealer.cards[-1])
            Clock.schedule_once(self._dealer_step, DEALER_DELAY)
        else:
            self._show_result()

    def _show_result(self):
        game = self.game
        won = f"+{game.payout - game.bet} {self.CURRENCY}"
        lost = f"-{game.bet} {self.CURRENCY}"
        self.message = {
            Result.BLACKJACK: f"Blackjack!  {won}",
            Result.WIN: f"You win  {won}",
            Result.PUSH: "Tie. You get your bet back",
            Result.LOSE: f"You lose  {lost}",
            Result.BUST: f"Over 21  {lost}",
        }[game.result]
        self.next_text = "Next round"
        if game.is_broke:
            self.message = f"Out of money  {lost}"
            self.next_text = "Start again"
        self.busy = False
        self._refresh()

    # --- drawing ---

    def _refresh(self):
        self.phase = self.game.phase.value
        self.bet = self.game.bet
        self.can_double = self.game.can_double
        # The payout is already in game.balance. Hide it until the result shows.
        self.balance = self.game.balance - (self.game.payout if self.busy else 0)

    def _show_player_card(self, card):
        self._add_card(self.player_cards, card.name, PLAYER_TOP)
        shown = self.game.player.cards[: len(self.player_cards)]
        self.player_total = str(type(self.game.player)(shown).value)

    def _show_dealer_card(self, card):
        """Show a dealer card. None means face down."""
        self._add_card(self.dealer_cards, card.name if card else "BACK", DEALER_TOP)
        self._update_dealer_total()

    def _update_dealer_total(self):
        cards = self.game.dealer.cards[: len(self.dealer_cards)]
        if len(self.dealer_cards) > 1 and self.dealer_cards[1].card_name == "BACK":
            cards = cards[:1]
        self.dealer_total = str(type(self.game.dealer)(cards).value)

    def _add_card(self, row, name, top):
        self._sound("card")
        image = CardImage(card_name=name, box=DECK_BOX)
        row.append(image)
        self.ids.stage.add_widget(image)

        step = CARD_WIDTH + 16
        if len(row) > 1:
            step = min(step, (HAND_WIDTH - CARD_WIDTH) / (len(row) - 1))
        left = TABLE_CENTER - (step * (len(row) - 1) + CARD_WIDTH) / 2
        for i, card in enumerate(row):
            Animation.cancel_all(card)
            Animation(
                box=[left + i * step, top, CARD_WIDTH, CARD_HEIGHT],
                duration=0.3,
                transition="out_cubic",
            ).start(card)

    @staticmethod
    def _sound(name):
        App.get_running_app().audio.play(name)
