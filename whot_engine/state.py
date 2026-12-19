"""state.py - everything we know about the game right now."""

import copy
from collections import Counter

from .deck import DECK_SIZE, SHAPES, WHOT_NUMBER, WHOT_SHAPE, build_deck

# The "How much of the market is used?" menu: (text, share of the market still left)
MARKET_STATUS = [
    ("Untouched - nobody has picked from the market yet", 1.00),
    ("Only one card has been picked", None),
    ("A little picked (about a quarter gone)", 0.75),
    ("About half of the market is gone", 0.50),
    ("Almost all of the market is gone", 0.15),
    ("I know the exact number of cards left", None),
]


def starting_market_size(cards_dealt_each):
    """2 players: 54 cards - both hands - 1 card on the board."""
    return DECK_SIZE - 2 * cards_dealt_each - 1


def estimate_market_size(cards_dealt_each, status, exact=None):
    """Turn the menu answer (an index 0-5) into a number of cards."""
    start = starting_market_size(cards_dealt_each)
    if status == 5:
        return exact
    if status == 1:
        return max(0, start - 1)
    share = MARKET_STATUS[status][1]
    return start if share == 1.0 else max(1, round(start * share))


def fit_to_total(belief, copies, target):
    """
    Scale the chances in 'belief' so that they add up to 'target' cards.

    belief: {card: chance that ONE copy of that card is in the opponents hand}
    copies: {card: how many copies of that card is unseen}
    Too many cards: shrink every chance. Too few: grow the ones below 1
    (a chance can never go above 1, so repeat until the numbers settle). if every card with a chance is already at 1, the clues cannot be all true, so the cards that were ruled out (chance 0) are lifted equally to make up the difference.
    """
    belief = dict(belief)
    for _ in range(100):
        total = sum(copies[c] * v for c, v in belief.items())
        if abs(total - target) < 1e-9:
            break
        if total > target:
            return {c: v * target / total for c, v in belief.items()}
        fixed = sum(copies[c] * v for c, v in belief.items() if v >= 1)
        free = total - fixed
        if free <= 0:
            ruled_out = [c for c, v in belief.items() if v < 1]
            room = sum(copies[c] for c in ruled_out)
            if room > 0:
                share = min(1.0, (target - fixed) / room)
                belief = {
                    c: (share if c in ruled_out else v) for c, v in belief.items()
                }
            break
        scale = (target - fixed) / free
        belief = {c: (v if v >= 1 else min(1.0, v * scale)) for c, v in belief.items()}
    return belief


class GameState:
    def __init__(self, dealt, board, market_size, my_hand, my_played, opp_played):
        self.deck = build_deck()
        self.dealt = dealt
        self.board = board  # card on top of the board
        self.market_size = (
            market_size  # number of cards left in the market (not counting the board)
        )
        self.my_hand = Counter(my_hand)  # cards in my hand now
        self.my_played = Counter(my_played)  # cards I have played
        self.opp_played = Counter(opp_played)  # cards the opponent has played
        self.pile = Counter()  # cards that were covered on the board
        # the shape that must be followed ( a whot card lets its player pick one)
        self.board_shape = None if board[0] == WHOT_SHAPE else board[0]
        self._belief = {}  # what we believed before the last move, see belief()

    def seen(self):
        """Every card we have seen with our own eyes."""
        return (
            self.my_hand
            + self.my_played
            + self.opp_played
            + self.pile
            + Counter([self.board])
        )

    def unseen(self):
        """Cards that are in the market OR in the opponent's hand."""
        return self.deck - self.seen()

    @property
    def unseen_total(self):
        """How many cards are in the market OR in the opponent's hand."""
        return sum(self.unseen().values())

    @property
    def opp_hand_size(self):
        """How many cards are in the opponent's hand."""
        return max(0, self.unseen_total - self.market_size)

    @property
    def market_now(self):
        """Market size that agrees with the opponent's hand: unseen - opponent."""
        return self.unseen_total - self.opp_hand_size

    def unseen_numbers_by_shape(self):
        """For each shape, which numbers are unseen and how many copies."""
        unseen = self.unseen()
        result = {}
        for shape, numbers in SHAPES.items():
            result[shape] = {
                n: unseen[(shape, n)] for n in numbers if unseen[(shape, n)] > 0
            }
        result[WHOT_SHAPE] = {WHOT_NUMBER: unseen[(WHOT_SHAPE, WHOT_NUMBER)]}
        return result

    def belief(self):
        """
        chance that ONE copy of each unseen card is in the opponent's hand.

        with no clues every card gets the same chance: hand size / unseen cards.
        Clues (see opponent_picks) move chances up or down, and we always scale the result so it add up to the opponent's hand size.
        """
        unseen = self.unseen()
        total = sum(unseen.values())
        if total == 0:
            return {}
        hand = self.opp_hand_size
        start = {card: self._belief.get(card, hand / total) for card in unseen}
        return fit_to_total(start, unseen, hand)

    def _remember(self):
        """Keep today's belief for the next move (unless the hand is empty)."""
        if self.opp_hand_size > 0:
            self._belief = self.belief()

    def set_opponent_hand(self, count):
        """The user tells us how many cards the opponent really holds."""
        self._remember()
        count = min(count, self.unseen_total)
        self.market_size = self.unseen_total - count

    def request_shape(self, shape):
        """Someone played a Whot card and asked for this shape."""
        self.board_shape = shape

    def _new_board(self, card):
        """Put a card on the board. The old board card is now covered."""
        self.pile[self.board] += 1
        self.board = card
        self.board_shape = None if card[0] == WHOT_SHAPE else card[0]

    def i_play(self, card):
        """I put card from my hand on the board."""
        self.my_hand[card] -= 1
        self._new_board(card)

    def opponent_plays(self, card):
        """The opponent puts a card on the board."""
        self._remember()
        if self.opp_hand_size == 0:
            # They played a card, so they had one: our market estimate was too big
            self.market_size = max(0, self.market_size - 1)
        self._new_board(card)

    def i_pick(self, cards):
        """I pick cards (a Counter) from the market. I can see them, so they are mine."""
        self._remember()
        self.my_hand += Counter(cards)
        self.market_size = max(0, self.market_size - sum(cards.values()))

    def can_play_on_board(self, card):
        """Could this card be played on the board card? (same shape, same number, or Whot)"""
        shape, number = card
        return (
            shape == WHOT_SHAPE or shape == self.board_shape or number == self.board[1]
        )

    def _without_playable_cards(self, belief):
        """
        Clue: the opponent could not play, so their hand has no playable card.
        Returns the new beliefs, or None if the clue does not make sense.
        """
        unseen = self.unseen()
        hand = self.opp_hand_size
        allowed = [c for c in belief if not self.can_play_on_board(c)]
        allowed_copies = sum(unseen[c] for c in allowed)
        if allowed_copies < hand or allowed_copies == 0:
            return None  # they cannot be holding only unplayable cards
        start = {c: (belief[c] if c in allowed else 0.0) for c in belief}
        if sum(unseen[c] * start[c] for c in allowed) <= 0:
            start = {
                c: (hand / allowed_copies if c in allowed else 0.0) for c in belief
            }
        return fit_to_total(start, unseen, hand)

    def opponent_picks(self, count, could_not_play=False):
        """
        The opponent picks cards from the market. I cannot see them.
        could_not_play=True means they picked because they had nothing to play.
        Returns True if that clue was used.
        """
        belief = self.belief()
        used_clue = False
        if could_not_play and self.board_shape is not None:
            narrowed = self._without_playable_cards(belief)
            if narrowed is not None:
                belief = narrowed
                used_clue = True

        market = self.market_now
        count = min(count, market)
        if count > 0:
            # Every card in the market is equally likely to be one they picked
            belief = {c: v + (1 - v) * count / market for c, v in belief.items()}
        self._belief = belief
        self.market_size = max(0, self.market_size - count)
        return used_clue


def reshuffle(self):
    """
    The market ran out, so the covered cards were reshuffled into a new market.

    Before the reshuffle the market was empty, so the opponent holds EVERY card we had not seen. The covered cards are not in the market.
    """
    unseen = self.unseen()
    covered = self.pile + self.my_played + self.opp_played
    belief = {card: 1.0 for card in unseen}
    for card, count in covered.items():
        old = unseen[card]  # copies already unseen (only Whot can have several)
        belief[card] = old / (old + count)
    self.pile = Counter()
    self.my_played = Counter()
    self.opp_played = Counter()
    self._belief = belief

    self.market_size = sum(covered.values())


def snapshot(self):
    """A copy of the whole game, so a move can be undone later."""
    return copy.deepcopy(self)


def restore(self, snapshot):
    """Go back to a snapshot taken earlier."""
    self.__dict__.update(snapshot.__dict__)
