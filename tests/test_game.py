import pytest

from core.card import Card
from core.deck import Deck
from core.game import Game, Phase, Result
from core.hand import Hand


def cards(text):
    return [Card(rank, "S") for rank in text.split()]


def game_with(order, bet=100):
    """Start a round with known cards. Deal order: you, dealer, you, dealer."""
    deck = Deck()
    deck.cards = cards("2 " * 20) + cards(order)[::-1]
    game = Game(deck)
    for _ in range(bet // 100):
        game.place_bet(100)
    game.deal()
    return game


def play_dealer(game):
    while game.phase is Phase.DEALER:
        game.dealer_step()


@pytest.mark.parametrize(
    "hand, value",
    [("A A", 12), ("A 5 K", 16), ("K 5 A", 16), ("A K", 21), ("A A 9", 21), ("A A A A", 14)],
)
def test_aces(hand, value):
    assert Hand(cards(hand)).value == value


def test_deck_has_52_different_cards():
    assert len({card.name for card in Deck().cards}) == 52


def test_blackjack_pays_3_to_2():
    game = game_with("A 9 K 9")
    assert (game.result, game.balance) == (Result.BLACKJACK, 1150)


def test_both_blackjack_is_a_push():
    game = game_with("A A K K")
    assert (game.result, game.balance) == (Result.PUSH, 1000)


def test_dealer_blackjack_wins_at_once():
    game = game_with("9 A 9 K")
    assert (game.result, game.balance) == (Result.LOSE, 900)


def test_tie_returns_the_bet():
    game = game_with("K K 9 9")
    game.stand()
    play_dealer(game)
    assert (game.result, game.balance) == (Result.PUSH, 1000)


def test_dealer_draws_to_17_even_when_ahead():
    game = game_with("K K 2 6 5")
    game.stand()
    play_dealer(game)
    assert game.dealer.value == 21
    assert game.result is Result.LOSE


def test_dealer_bust_pays_double():
    game = game_with("K K 2 6 K")
    game.stand()
    play_dealer(game)
    assert (game.result, game.balance) == (Result.WIN, 1100)


def test_player_bust_loses():
    game = game_with("K 9 6 9 K")
    game.hit()
    assert (game.result, game.balance) == (Result.BUST, 900)


def test_second_stand_does_not_pay_twice():
    game = game_with("K K K 7")
    assert game.stand()
    assert not game.stand()
    play_dealer(game)
    assert not game.dealer_step()
    assert game.balance == 1100


def test_double_takes_one_card_and_pays_on_the_bigger_bet():
    game = game_with("5 K 6 7 K")
    assert game.double()
    assert (game.bet, len(game.player.cards), game.phase) == (200, 3, Phase.DEALER)
    play_dealer(game)
    assert game.balance == 1200


def test_double_only_on_first_two_cards():
    game = game_with("2 K 2 7 2")
    game.hit()
    assert not game.double()


def test_double_needs_enough_money():
    game = game_with("5 K 6 7")
    game.balance = 99
    assert not game.double()


def test_cannot_deal_without_a_bet():
    game = Game()
    game.balance = 0
    assert not game.place_bet(20)
    assert not game.deal()


def test_bet_limit():
    game = Game()
    assert all(game.place_bet(100) for _ in range(3))
    assert not game.place_bet(20)
    assert (game.bet, game.balance) == (300, 700)


def test_clear_bet():
    game = Game()
    game.place_bet(50)
    game.clear_bet()
    assert (game.bet, game.balance) == (0, 1000)


def test_broke_player_gets_a_new_start():
    game = game_with("K 9 6 9 K")
    game.balance = 0
    game.hit()
    assert game.is_broke
    game.next_round()
    assert (game.balance, game.phase) == (1000, Phase.BETTING)


def test_thousands_of_random_rounds_never_break():
    game = Game()
    for i in range(5000):
        game.place_bet(20) and game.place_bet(100)
        before = game.balance + game.bet
        game.deal()
        while game.phase is Phase.PLAYER:
            if i % 5 == 0 and game.double():
                continue
            game.hit() if game.player.value < 16 else game.stand()
        play_dealer(game)
        assert game.phase is Phase.DONE
        assert game.balance == before - game.bet + game.payout
        assert game.balance >= 0
        game.next_round()
