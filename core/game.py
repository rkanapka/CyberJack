"""Blackjack rules. Nothing here knows about Kivy."""
from enum import Enum

from core.deck import Deck
from core.hand import Hand

START_BALANCE = 1000
ROUND_BET_LIMIT = 300
MIN_BET = 20
DEALER_STANDS_AT = 17
RESHUFFLE_BELOW = 15


class Phase(Enum):
    BETTING = "betting"
    PLAYER = "player"
    DEALER = "dealer"
    DONE = "done"


class Result(Enum):
    BLACKJACK = "blackjack"
    WIN = "win"
    PUSH = "push"
    LOSE = "lose"
    BUST = "bust"


class Game:
    def __init__(self, deck=None):
        self.deck = deck or Deck()
        self.balance = START_BALANCE
        self._start_betting()

    def _start_betting(self):
        self.bet = 0
        self.payout = 0
        self.result = None
        self.player = Hand()
        self.dealer = Hand()
        self.phase = Phase.BETTING

    # --- what is allowed right now ---

    def can_bet(self, amount):
        return (
            self.phase is Phase.BETTING
            and amount <= self.balance
            and self.bet + amount <= ROUND_BET_LIMIT
        )

    @property
    def can_deal(self):
        return self.phase is Phase.BETTING and self.bet > 0

    @property
    def can_double(self):
        return (
            self.phase is Phase.PLAYER
            and len(self.player.cards) == 2
            and self.balance >= self.bet
        )

    @property
    def is_broke(self):
        return self.phase is Phase.DONE and self.balance < MIN_BET

    # --- actions: each returns False and changes nothing if not allowed ---

    def place_bet(self, amount):
        if not self.can_bet(amount):
            return False
        self.balance -= amount
        self.bet += amount
        return True

    def clear_bet(self):
        if self.phase is not Phase.BETTING or not self.bet:
            return False
        self.balance += self.bet
        self.bet = 0
        return True

    def deal(self):
        if not self.can_deal:
            return False
        if len(self.deck) < RESHUFFLE_BELOW:
            self.deck = Deck()
        for _ in range(2):
            self.player.add_card(self.deck.draw_card())
            self.dealer.add_card(self.deck.draw_card())
        self.phase = Phase.PLAYER
        if self.player.is_blackjack or self.dealer.is_blackjack:
            self._finish()
        return True

    def hit(self):
        if self.phase is not Phase.PLAYER:
            return False
        self.player.add_card(self.deck.draw_card())
        if self.player.is_busted:
            self._finish()
        elif self.player.value == 21:
            self.phase = Phase.DEALER
        return True

    def stand(self):
        if self.phase is not Phase.PLAYER:
            return False
        self.phase = Phase.DEALER
        return True

    def double(self):
        if not self.can_double:
            return False
        self.balance -= self.bet
        self.bet *= 2
        self.player.add_card(self.deck.draw_card())
        if self.player.is_busted:
            self._finish()
        else:
            self.phase = Phase.DEALER
        return True

    def dealer_step(self):
        """Dealer draws one card, or the round ends. True if a card was drawn."""
        if self.phase is not Phase.DEALER:
            return False
        if self.dealer.value < DEALER_STANDS_AT:
            self.dealer.add_card(self.deck.draw_card())
            return True
        self._finish()
        return False

    def next_round(self):
        if self.phase is not Phase.DONE:
            return False
        if self.is_broke:
            self.balance = START_BALANCE
        self._start_betting()
        return True

    # --- result ---

    def _finish(self):
        self.result = self._get_result()
        self.payout = {
            Result.BLACKJACK: self.bet + self.bet * 3 // 2,
            Result.WIN: self.bet * 2,
            Result.PUSH: self.bet,
        }.get(self.result, 0)
        self.balance += self.payout
        self.phase = Phase.DONE

    def _get_result(self):
        if self.player.is_busted:
            return Result.BUST
        if self.player.is_blackjack != self.dealer.is_blackjack:
            return Result.BLACKJACK if self.player.is_blackjack else Result.LOSE
        if self.dealer.is_busted or self.player.value > self.dealer.value:
            return Result.WIN
        if self.player.value == self.dealer.value:
            return Result.PUSH
        return Result.LOSE
