"""Automatic checks for the whot engine. Run them with: python3 -m unittest -v"""

import random
import unittest
from collections import Counter

from whot_engine.deck import DECK_SIZE, SHAPES, build_deck, card_label
from whot_engine.predict import chance_at_least_one, predict
from whot_engine.state import GameState, fit_to_total, starting_market_size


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


class StateTests(unittest.TestCase):
    def test_fresh_game_numbers(self):
        game = new_game()
        self.assertEqual(game.unseen_total, 48)
        self.assertEqual(game.market_now, 43)
        self.assertEqual(game.opp_hand_size, 5)

    def test_i_play_only_changes_the_board(self):
        game = new_game()
        game.i_play(("circle", 5))
        self.assertEqual(game.board, ("circle", 5))
        self.assertEqual(game.pile[BOARD], 1)  # the old board card is covered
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
                
    def test_snapshot_and_restore(self):
        game = new_game()
        snapshot = game.snapshot()
        game.opponent_picks(2)
        self.assertEqual(game.opp_hand_size, 7)
        game.restore(snapshot)
        self.assertEqual(game.opp_hand_size, 5)
        self.assertEqual(game.market_now, 43)


class FitTests(unittest.TestCase):
    def test_scales_up_to_the_target(self):
        result = fit_to_total({"a": 0.1, "b": 0.1}, {"a": 1, "b": 1}, 1)
        self.assertAlmostEqual(result["a"], 0.5)
        self.assertAlmostEqual(result["b"], 0.5)

    def test_scales_down_to_the_target(self):
        result = fit_to_total({"a": 1.0, "b": 1.0}, {"a": 1, "b": 1}, 1)
        self.assertAlmostEqual(result["a"], 0.5)

    def test_a_chance_never_goes_above_one(self):
        result = fit_to_total({"a": 0.9, "b": 0.1}, {"a": 1, "b": 1}, 1.5)
        self.assertAlmostEqual(result["a"], 1.0)
        self.assertAlmostEqual(result["b"], 0.5)


class PredictTests(unittest.TestCase):
    def special(self, result, number):
        return next(row for row in result["specials"] if row["number"] == number)

    def shape(self, result, name):
        return next(row for row in result["shapes"] if row["shape"] == name)

    def test_known_values(self):
        self.assertAlmostEqual(chance_at_least_one(5, 48, 5), 0.438, places=3)
        self.assertAlmostEqual(chance_at_least_one(4, 48, 5), 0.366, places=3)
        self.assertAlmostEqual(
            chance_at_least_one(
                0,
                48,
                5,
            ),
            0.0,
        )

    def test_predictions_without_clues(self):
        result = predict(new_game())
        self.assertAlmostEqual(result["single_card"], 5 / 48)
        self.assertAlmostEqual(self.special(result, 20)["opponent_has_one"], 0.438, 3)
        self.assertAlmostEqual(self.special(result, 1)["opponent_has_one"], 0.366, 3)
        self.assertAlmostEqual(self.special(result, 8)["opponent_has_one"], 0.286, 3)

    def test_the_clue_lowers_the_chance_of_playable_cards(self):
        game = new_game()
        used = game.opponent_picks(2, could_not_play=True)
        result = predict(game)
        self.assertTrue(used)
        self.assertAlmostEqual(self.special(result, 20)["opponent_has_one"], 0.22, 2)
        self.assertLess(self.shape(result, "triangle")["expected_with_opponent"], 0.6)

    def test_a_forced_pick_is_not_a_clue(self):
        game = new_game()
        used = game.opponent_picks(2, could_not_play=False)
        result = predict(game)
        self.assertFalse(used)
        self.assertAlmostEqual(self.special(result, 20)["opponent_has_one"], 0.562, 3)
        self.assertGreater(
            self.shape(result, "triangle")["expected_with_opponent"], 1.4
        )

    def test_clue_is_skipped_when_the_whot_shape_is_unknown(self):
        game = GameState(5, ("whot", 20), starting_market_size(5), MY_HAND, (), ())
        self.assertFalse(game.opponent_picks(1, could_not_play=True))
        game.request_shape("star")
        self.assertTrue(game.opponent_picks(1, could_not_play=True))

    def test_beliefs_add_up_to_the_opponent_hand(self):
        game = new_game()
        game.opponent_picks(2, could_not_play=True)
        unseen = game.unseen()
        total = sum(unseen[card] * chance for card, chance in game.belief().items())
        self.assertAlmostEqual(total, game.opp_hand_size)

    def test_every_probability_stays_between_0_and_1(self):
        game = new_game()
        game.opponent_picks(3, could_not_play=True)
        result = predict(game)
        values = [row["opponent_has_one"] for row in result["specials"]]
        values += [row["next_market_card"] for row in result["specials"]]
        values += [row["next_market_card"] for row in result["shapes"]]
        for value in values:
            self.assertGreaterEqual(value, 0.0)
            self.assertLessEqual(value, 1.0)


if __name__ == "__main__":
    unittest.main()
