"""Automatic checks for the whot engine. Run them with: python3 -m unittest -v"""

import random
import unittest
from collections import Counter

from whot_engine.deck import DECK_SIZE, SHAPES, build_deck, card_label
from whot_engine.state import GameState, starting_market_size



MY_HAND = {
    ("circle", 5): 1,
    ("triangle", 3): 1,
    ("cross", 1): 1,
    ("square", 7): 1,
    ("star", 2): 1,
}
BOARD = ("triangle", 10)


def new_game():
    """A fresh game: 5 cards each, nothing played, the market untouched."""
    return GameState(5, BOARD, starting_market_size(5), MY_HAND, {}, {})


class DeckTests(unittest.TestCase):
    def test_deck_has_54_cards(self):
        self.assertEqual(sum(build_deck().values()), DECK_SIZE)
        
    def test_deck_cards_per_shape(self):
        sizes = {shape: len(numbers) for shape, numbers in SHAPES.items()}
        self.assertEqual(
            sizes, {"circle": 12, "triangle": 12, "cross": 9, "square": 9, "star": 7}
        )
        
    def test_there_are_five_whot_cards(self):
        self.assertEqual(build_deck()[("whot", 20)], 5)
        
    
    def test_cards_that_do_not_exist(self):
        deck = build_deck()
        self.assertEqual(deck[("cross", 4)], 0)
        self.assertEqual(deck[("triangle", 9)], 0)
        
        
    def test_card_label(self):
        self.assertEqual(card_label(("cross", 14)), "Cross 14")
        self.assertEqual(card_label(("whot", 20)), "Whot 20")
        


class StateTests(unittest. TestCase):
    def test_fresh_game_numbers(self):
        game = new_game()
        self.assertEqual(game.unseen_total, 48)
        self.assertEqual(game.market_now, 43)
        self.assertEqual(game.opp_hand_size, 5)
        
    def test_i_play_only_changes_the_board(self):
        game = new_game()
        game.i_play(("circle", 5))
        self.assertEqual(game.board, ("circle", 5))
        self.assertEqual(game.pile[BOARD], 1)   # the old board card is covered
        self.assertEqual(sum(game.my_hand.values()), 4)
        self.assertEqual(game.unseen_total, 48)
        self.assertEqual(game.opp_hand_size, 5)
        
    def test_opponent_plays_a_card(self):
        game = new_game()
        game.opponent_plays(("circle", 1))
        self.assertEqual(game.unseen_total, 47)
        self.assertEqual(game.opp_hand_size, 4)
        self.assertEqual(game.market_now, 43)
        
    def test_i_pick_a_card(self):
        game = new_game()
        game.i_pick(Counter({("star", 8): 1}))
        self.assertEqual(sum(game.my_hand.values()), 6)
        self.assertEqual(game.unseen_total, 47)
        self.assertEqual(game.market_now, 42)
        self.assertEqual(game.opp_hand_size, 5)
        
    def test_opponent_picks_cards(self):
        game = new_game()
        game.opponent_picks(2)
        self.assertEqual(game.opp_hand_size, 7)
        self.assertEqual(game.market_now, 41)
        
    def test_correcting_the_opponent_hand(self):
        game = new_game()
        game.set_opponent_hand(3)
        self.assertEqual(game.opp_hand_size, 3)
        self.assertEqual(game.market_now, 45)
        
    def test_market_estimate_is_repaired_when_hand_is_empty(self):
        game = new_game()
        game.set_opponent_hand(0)
        game.opponent_plays(("circle", 1))  # they played, so they had a card
        self.assertEqual(game.opp_hand_size, 0)
        self.assertEqual(game.market_now, game.unseen_total)
        
    def test_numbers_always_agree_after_random_moves(self):
        random.seed(1)
        for _ in range(100):
            game = new_game()
            for _ in range(30):
                unseen = list(game.unseen().elements())
                move = random.choice(["play", "opp_play", "pick", "opp_pick"])
                if move == "play" and sum(game.my_hand.values()):
                    game.i_play(random.choice(list(game.my_hand.elements())))
                elif move == "opp_play" and unseen:
                    game.opponent_plays(random.choice(unseen))
                elif move == "pick" and unseen:
                    game.i_pick(Counter([random.choice(unseen)]))
                elif move == "opp_pick":
                    game.opponent_picks(1)
                self.assertGreaterEqual(game.opp_hand_size, 0)
                self.assertEqual(
                    game.opp_hand_size + game.market_now, game.unseen_total
                )
    
if __name__ == "__main__":
    unittest.main()