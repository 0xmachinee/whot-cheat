"""predict.py - turns the game state into probabilities (numbers only, no printing)."""

from math import comb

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


def chance_at_least_one(copies, unseen_total, opp_hand):
    """
    Chance the opponent holds AT LEAST ONE of 'copies' identical unseen cards. the opponent's hand is a random sample of the unseen cards, so we use the hypergeometric formula: 1 - C(U - k, H) / C(U, H), where U is the number of unseen cards, k is the number of copies of the card, and H is the opponent's hand size.
    """
    if copies <= 0 or opp_hand <= 0 or unseen_total <= 0:
        return 0.0
    if unseen_total - copies < opp_hand:
        return 1.0
    return 1.0 - comb(unseen_total - copies, opp_hand) / comb(unseen_total, opp_hand)


def predict(state):
    """Return a dictionary of predictions for the current game state."""
    unseen = state.unseen()
    total = state.unseen_total
    hand = state.opp_hand_size

    # One single unseen card: chance it is in the opponent's hand
    single_card = hand / total if total > 0 else 0.0

    shapes = []
    for shape in list(SHAPES) + [WHOT_SHAPE]:
        count = sum(n for (s, _), n in unseen.items() if s == shape)
        shapes.append(
            {
                "shape": shape,
                "unseen": count,
                "expected_with_opponent": count * hand / total if total > 0 else 0.0,
                "next_market_card": count / total if total > 0 else 0.0,
            }
        )

    specials = []
    for number, meaning in SPECIAL_CARDS.items():
        copies = sum(n for (_, num), n in unseen.items() if num == number)
        specials.append(
            {
                "number": number,
                "meaning": meaning,
                "unseen": copies,
                "opponent_has_one": chance_at_least_one(copies, total, hand),
                "next_market_card": copies / total if total > 0 else 0.0,
            }
        )

    return {"single_card": single_card, "shapes": shapes, "specials": specials}
