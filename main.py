from whot_engine.cli import ask_cards
from whot_engine.deck import build_deck, card_label

available = build_deck()

mine = ask_cards("Your hand", available, count=3)
theirs = ask_cards("Opponent played", available)

print("\n--- Summary ---")
print("Your card:       ", [card_label(card) for card in mine.elements()])
print("Opponent's card: ", [card_label(card) for card in theirs.elements()])
print("Cards unseen:    ", sum(available.values()))