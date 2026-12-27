from dataclasses import dataclass

RANKS = ("2", "3", "4", "5", "6", "7", "8", "9", "10", "J", "Q", "K", "A")
SUITS = ("S", "H", "C", "D")  # Spades, Hearts, Clubs, Diamonds


@dataclass(frozen=True)
class Card:
    rank: str
    suit: str

    @property
    def name(self):
        return self.rank + self.suit

    @property
    def value(self):
        """An ace counts as 11 here. Hand lowers it to 1 when needed."""
        if self.rank == "A":
            return 11
        if self.rank in ("J", "Q", "K"):
            return 10
        return int(self.rank)
