"""state.py - everything we know about the game right now."""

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
    (a chance can never go above 1, so repeat until the numbers settle).
    """
    belief = dict(belief)
    for _ in range(100):
        total = sum(copies[c] * v for c, v in belief.items())
        if abs(total - target) < 1e-9:
            break
        if total == 0: # everything is zero" start again with equal chances
            every_copy = sum(copies[c] for c in belief)
            return {c: min(1.0, target / every_copy) for c in belief}
        if total > target:
            return {c: v * target / total for c, v in belief.items()}
        fixed = sum(copies[c] * v for c , v in belief.items() if v >=1)
        free = total - fixed
        if free <= 0:
            break
        scale = (target - fixed) / freebelief = {c: (v if v >= 1 else min(1.0, v * scale)) for c, v in belief.items()}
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
        self.belief = {} # what we believed before the last move, see belief()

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
            return{}
        hand = self.opp_hand_size
        start = {card: self._belief.get(card, hand / total) for card in unseen}
        return fit_to_total(start, unseen, hand)
    
    def _remember(self):
        