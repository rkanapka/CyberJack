class Hand:
    def __init__(self, cards=()):
        self.cards = list(cards)

    def add_card(self, card):
        self.cards.append(card)

    @property
    def value(self):
        total = sum(card.value for card in self.cards)
        aces = sum(card.rank == "A" for card in self.cards)
        while total > 21 and aces:
            total -= 10
            aces -= 1
        return total

    @property
    def is_blackjack(self):
        return len(self.cards) == 2 and self.value == 21

    @property
    def is_busted(self):
        return self.value > 21
