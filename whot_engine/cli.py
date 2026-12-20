"""Terminal questions (shape first, then number)."""

from collections import Counter
from typing import Any

from .deck import (
    SHAPE_MENU,
    SHAPES,
    WHOT_NUMBER,
    WHOT_SHAPE,
    build_deck,
    card_label,
)
from .predict import predict
from .state import MARKET_STATUS, GameState, estimate_market_size


def ask_menu(options):
    """Show a numbered menu and return the index of the option chosen."""
    for position, text in enumerate(options, start=1):
        print(f" {position}) {text}")
    while True:
        answer = input("> ").strip()
        if answer.isdigit() and 1 <= int(answer) <= len(options):
            return int(answer) - 1
        print(" Please type one of the numbers shown.")


def numbers_left(shape, available):
    """Numbers of this shape that still have at least one copy available."""
    if shape == WHOT_SHAPE:
        return [WHOT_NUMBER] if available[(WHOT_SHAPE, WHOT_NUMBER)] > 0 else []
    return [number for number in SHAPES[shape] if available[(shape, number)] > 0]


def ask_card(available):
    """Ask for ONE card: pick the shape, then the number. Returns a tuple of (shape, number)."""
    while True:
        # Only offer shapes that still have cards left
        shapes = [shape for shape in SHAPE_MENU if numbers_left(shape, available)]
        if not shapes:
            print(" No more cards available.")
            return None

        print("\nChoose a shape:")
        shape = shapes[ask_menu([shape.capitalize() for shape in shapes])]

        # The whot card only has one number, so no need to ask for it
        if shape == WHOT_SHAPE:
            return (WHOT_SHAPE, WHOT_NUMBER)

        options = numbers_left(shape, available)
        print(f"Choose a number: {options} (b = go back)")
        while True:
            answer = input("> ").strip().lower()
            if answer == "b":
                break
            if answer.isdigit() and int(answer) in options:
                return (shape, int(answer))
            print(
                f" {shape.capitalize()} has no {answer} available. Choose from {options}."
            )


def ask_cards(title, available, count=None):
    """Collect several cards. Returns a counter of the cards chosen.
    - count given: ask for exactly that many cards.
    - count None: keep asking 'add a card? (y/n)' until you say n.
    Chosen cards are removed from 'available', so they cannot be picked twice."""

    chosen = Counter()
    while count is None or sum(chosen.values()) < count:
        if count is None:
            if input(f"\n{title}: add a card? (y/n): ").strip().lower() != "y":
                break
        else:
            print(f"\n{title} - card {sum(chosen.values()) + 1} of {count}")

        card = ask_card(available)
        if card is None:
            break
        available[card] -= 1
        chosen[card] += 1
        print(f" Got it: {card_label(card)}")
    return chosen


def ask_int(prompt, low, high):
    """Ask for a whole number between low and high."""
    while True:
        answer = input(prompt).strip()
        if answer.isdigit() and low <= int(answer) <= high:
            return int(answer)
        print(f" Please type a whole number between {low} and {high}.")


def setup_game():
    """Ask the starting questions and return a GameState."""
    available = build_deck()
    print("=" * 50)
    print(" WHOT CHEAT - game setup")
    print("=" * 50)

    dealt = ask_int("\n1) How many cards were shared to each player? ", 1, 10)

    print("\n2) What card is on the board?")
    board = ask_card(available)
    assert board is not None  # the deck is full at the start, so a card is always found
    available[board] -= 1
    print(f" Board: {card_label(board)}")

    print("\n3) How much of the market (the pile) has been used?")
    status = ask_menu([text for text, _ in MARKET_STATUS])
    exact = None
    if status == 5:
        exact = ask_int(" How many cards are left in the market? ", 0, 54)
    market_size = estimate_market_size(dealt, status, exact)

    hand_size = ask_int("\n4) How many cards are in your hand now? ", 0, 30)
    my_hand = ask_cards("Your hand", available, count=hand_size)
    my_played = ask_cards("Cards YOU have played", available)
    opp_played = ask_cards("Cards the OPPONENT has played", available)

    state = GameState(dealt, board, market_size, my_hand, my_played, opp_played)
    if board[0] == WHOT_SHAPE:
        ask_shape_request(state)

    # Let the user correct our estimate of the opponent's hand
    answer = input(
        f"\nI estimate your opponent holds {state.opp_hand_size} cards.\n Press Enter to accept, or type the real number: "
    ).strip()
    if answer.isdigit():
        state.set_opponent_hand(int(answer))
    return state


def show_state(state):
    """Print what we know so far."""
    print("\n" + "=" * 50)
    print(" WHAT WE KNOW")
    print("=" * 50)
    print(f" Board card                 :{card_label(state.board)}")
    print(f" Cards you cannot see       :{state.unseen_total}")
    print(f" Market (pile)              :about {state.market_now} cards")
    print(f" Opponent's hand            :{state.opp_hand_size} cards")
    print("\n Unseen cards by shape and number")
    for shape, numbers in state.unseen_numbers_by_shape().items():
        total = sum(numbers.values())
        # Show 20x5 when there are several copies of the same card
        text = ", ".join(f"{n}x{c}" if c > 1 else str(n) for n, c in numbers.items())
        print(f"  {shape.capitalize():<9}({total:>2}) {text}")
    print("=" * 50)


def pct(x):
    """0.1042 -> ' 10.4%'"""
    return f"{x * 100:5.1f}%"


def show_prediction(state):
    """Print the predictions."""
    result: dict[str, Any] = predict(state)
    print("\n" + "=" * 62)
    print(" PREDICTIONS")
    print("=" * 62)
    print(
        f" An average unseen card: {pct(result['single_card'])} chance the opponent holds it"
    )

    print("\n By shape")
    print(f" {'Shape':<10}{'Unseen':<9}{'Opponent holds about':23}{'Next market card'}")
    print(" " + "-" * 58)
    for row in result["shapes"]:
        print(
            f" {row['shape'].capitalize():<10}{row['unseen']:<9}"
            f"{row['expected_with_opponent']:<23.1f}{pct(row['next_market_card'])}"
        )

    print("\n Danger cards (chance the opponent holds at least one)")
    print(f" {'Card':<6}{'Meaning':<26}{'Unseen':<8}{'Opponent':<10}{'Next market'}")
    print(" " + "-" * 58)
    for row in result["specials"]:
        print(
            f" {row['number']:<6}{row['meaning']:<26}{row['unseen']:<8}"
            f"{pct(row['opponent_has_one']):<10}{pct(row['next_market_card'])}"
        )
    print("=" * 62)


def ask_shape_request(state):
    """Someone played a Whot card, so ask which shape they asked for."""
    print("\nWhich shape was asked for?")
    shapes = list(SHAPES)
    shape = shapes[ask_menu([name.capitalize() for name in shapes])]
    state.request_shape(shape)


def show_summary(state):
    """One short line printed after every move."""
    print(
        f"\n >> Opponent holds {state.opp_hand_size} cards | "
        f"market {state.market_now} | unseen {state.unseen_total} | "
        f"board {card_label(state.board)}"
    )
    if state.market_now == 0 and state.unseen_total > 0:
        print(" The market is empty: every card you have not seen is in their hand.")


def play_my_card(state):
    """I played a card. It must be one of the cards in my hand."""
    if sum(state.my_hand.values()) == 0:
        print(" You have no cards in your hand.")
        return
    print("\nWhich card did you play? (choose from your hand)")
    card = ask_card(Counter(state.my_hand))
    if card is not None:
        state.i_play(card)
        if card[0] == WHOT_SHAPE:
            ask_shape_request(state)


def play_opponent_card(state):
    """The opponent played a card. It must be a card I have not seen yet."""
    print("\nWhich card did the opponent play?")
    card = ask_card(state.unseen())
    if card is not None:
        state.opponent_plays(card)
        if card[0] == WHOT_SHAPE:
            ask_shape_request(state)


def pick_my_cards(state):
    """I picked cards from the market, and I can see which ones."""
    count = ask_int("\nHow many cards did you pick? ", 1, 10)
    cards = ask_cards("card you picked", state.unseen(), count=count)
    state.i_pick(cards)


def pick_opponent_cards(state):
    """The opponent picked cards from the market. I only know how many."""
    count = ask_int("\nHow many cards did the opponent pick? ", 1, 10)
    print(" Pick 'n' if they were forced (Pick Two, Pick Three, General Market).")
    answer = input(" Did they pick because they had nothing to play? (y/n): ")
    could_not_play = answer.strip().lower() == "y"
    used_clue = state.opponent_picks(count, could_not_play)
    if used_clue:
        text = f"no {state.board_shape} cards, no Whot"
        if state.board[0] != WHOT_SHAPE:
            text += f", no {state.board[1]}s"
        print(f" Clue used: before picking, their hand probably had {text}")
    elif could_not_play:
        print(" I do not know which shape to follow, so I could not use that clue.")


def market_reshuffled(state):
    """The market ran out, so the covered cards were shuffled into a new market."""
    covered = sum((state.pile + state.my_played + state.opp_played).values())
    if covered == 0:
        print(" There are no covered cards to reshuffle yet.")
        return
    state.reshuffle()
    print(f" {covered} covered cards are back in the market.")
    print(f" The opponent holds all {state.opp_hand_size} cards you had not seen.")


def correct_opponent_hand(state):
    """The user can count the opponent's cards and fix our estimate."""
    count = ask_int("\nHow many cards does the opponent really hold? ", 0, 30)
    state.set_opponent_hand(count)


def game_loop(state):
    """Keep asking what happened, and update the numbers after every move."""
    history = []  # a snapshot before every move, so the last move can be undone

    def undo(state):
        if not history:
            print(" Nothing to undo.")
            return
        state.restore(history.pop())
        print(" Last move undone.")

    # (menu text, what to run, does it change the game?)
    actions = [
        ("I played a card", play_my_card, True),
        ("The opponent played a card", play_opponent_card, True),
        ("I picked cards from the market", pick_my_cards, True),
        ("The opponent picked cards from the market", pick_opponent_cards, True),
        ("The market ran out and was reshuffled", market_reshuffled, True),
        ("Correct the opponent's hand size", correct_opponent_hand, True),
        ("Show full predictions", show_prediction, False),
        ("Undo the last move", undo, False),
        ("quit", None, False),
    ]
    while True:
        print("\n" + "-" * 50)
        print(" WHAT JUST HAPPENED?")
        choice = ask_menu([text for text, _, _ in actions])
        _, action, changes_game = actions[choice]
        if action is None:
            print("\nGood game!")
            return
        if changes_game:
            history.append(state.snapshot())
        action(state)
        show_summary(state)
