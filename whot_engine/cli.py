"""Terminal questions (shape first, then number)."""

from collections import Counter

from .deck import (
    SHAPE_MENU,
    SHAPES,
    WHOT_NUMBER,
    WHOT_SHAPE,
    card_label,
)


def ask_menu(options):
    """Show a numbered menu and return the index of the option chosen."""
    for position, text in enumerate(options, start=1):
        print(f" {position}) {text}")
    while True:
        answer = input(">").strip()
        if answer .isdigit() and 1 <= int(answer) <= len(options):
            return int(answer) - 1
        print(" Please type one of the numbers shown.")
        
def numbers_left(shape, available):
    """Numbers of this shape that still have at least one copy available."""
    if shape == WHOT_SHAPE:
        return [WHOT_NUMBER] if available [(WHOT_SHAPE, WHOT_NUMBER)] > 0 else []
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
            if answer .isdigit() and int(answer) in options:
                return (shape, int(answer))
            print(f" {shape.capitalize()} has no {answer} available. Choose from {options}.s")
            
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