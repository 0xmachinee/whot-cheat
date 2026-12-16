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

    def seen(self):
        """Every card we have seen with our own eyes."""
        return self.my_hand + self.my_played + self.opp_played + self.pile + Counter([self.board])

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
    
    
    def set_opponent_hand(self, count):
        """The user tells us how many cards the opponent really holds."""
        count = min(count, self.unseen_total)
        self.market_size = self.unseen_total - count
             
        
    def i_play(self, card):
        """I put a card from my hand on the board."""
        self.my_hand[card] -= 1
        self.pile[self.board] += 1  # the old board card is now covered
        self.board = card
        
        
    def opponent_plays(self, card):
        """The opponent puts a card on the board."""
        if self.opp_hand_size == 0:
            # They played a card, so they had one: our market estimate was too big.
            self.market_size = max(0, self.market_size - 1)
        self.pile[self.board] += 1  
        self.board = card
        
        
    def i_pick(self, cards):
        """I pick cards (a Counter) from the market. I can see them, so they are mine."""
        self.my_hand += Counter(cards)
        self.market_size = max(0, self.market_size - sum(cards.values()))
        
    
    def opponent_picks(self, count):
        """The opponent picks cards from the market. I cannot see them."""
        self.market_size = max(0, self.market_size - count)