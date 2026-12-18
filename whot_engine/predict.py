"""predict.py - turns the game state into probabilities (numbers only, no printing)."""

from .deck import SHAPES, WHOT_NUMBER, WHOT_SHAPE

# Special cards. House rules differ, so edit this table to match your group.
SPECIAL_CARDS = {
    1: "Hold On",
    2: "Pick Two",
    5: "Pick Three",
    8: "Suspension",
    14: "General Market",
    WHOT_NUMBER: "Whot (ask for a shape)",
}


def chance_at_least_one(copies, unseen_total, hand):
    """
    Chance the opponent holds AT LEAST ONE of 'copies' identical unseen cards.

    The chance of holding NONE of them is (U-H)/U * (U-H-1)/(U-1) *... (k terms), where U = unseen cards, H = hand size, k = copies. For a whole number H this is the hypergeometric formula; 'hand' may also be fractional when clues have pushed the chances away from equal.
    """
    if copies <= 0 or hand <= 0 or unseen_total <= 0:
        return 0.0
    none = 1.0
    for i in range(copies):
        none *= max(0.0, unseen_total - hand - i) / (unseen_total - i)
    return 1.0 - none


def predict(state):
    """Return a dictionary of predictions for the current game state."""
    unseen = state.unseen()
    belief = state.belief()
    total = state.unseen_total
    hand = state.opp_hand_size
    market = total - hand

    def next_market(cards):
        """Chance the next card picked from the market is one of these cards."""
        if market <= 0:
            return 0.0
        return sum(unseen[c] * (1 - belief[c]) for c in cards) / market

    shapes = []
    for shape in list(SHAPES) + [WHOT_SHAPE]:
        cards = [c for c in unseen if c[0] == shape]
        shapes.append(
            {
                "shape": shape,
                "unseen": sum(unseen[c] for c in cards),
                "expected_with_opponent": sum(unseen[c] * belief[c] for c in cards),
                "next_market_card": next_market(cards),
            }
        )

    specials = []
    for number, meaning in SPECIAL_CARDS.items():
        cards = [c for c in unseen if c[1] == number]
        copies = sum(unseen[c] for c in cards)
        average = sum(unseen[c] * belief[c] for c in cards) / copies if copies else 0
        specials.append(
            {
                "number": number,
                "meaning": meaning,
                "unseen": copies,
                "opponent_has_one": chance_at_least_one(copies, total, average * total),
                "next_market_card": next_market(cards),
            }
        )

    single_card = hand / total if total > 0 else 0.0
    return {"single_card": single_card, "shapes": shapes, "specials": specials}
