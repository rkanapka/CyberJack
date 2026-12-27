from random import shuffle

from core.card import RANKS, SUITS, Card


class Deck:
    def __init__(self):
        self.cards = [Card(rank, suit) for suit in SUITS for rank in RANKS]
        shuffle(self.cards)

    def __len__(self):
        return len(self.cards)

    def draw_card(self):
        return self.cards.pop()
