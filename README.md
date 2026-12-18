# Whot Cheat

![Tests](https://github.com/0xmachinee/whot-cheat/actions/workflows/tests.yml/badge.svg)

A terminal assistant for **Nigerian Whot**. Tell it what you can see (your cards, the
card on the board, what has been played) and it works out how many cards your opponent
is holding, which cards are likely to be in their hand or in the market, and how
dangerous the special cards are (Pick Two, Pick Three, General Market, Whot).

It is plain Python with **no dependencies**. All the maths lives in its own package
(`whot_engine`), so the same code can later power a Django web app.

## What it does

- Asks how many cards were shared, what is on the board and how much of the market
  has been used, then shows predictions straight away.
- Lets you log every move: you play, the opponent plays, you pick, the opponent picks.
  The numbers update after each move.
- Uses **clues**: if the opponent had to pick from the market because they could not
  play, they probably hold no card of the board's shape, no card with the board's
  number and no Whot. The odds change to match.
- Shows the chance the opponent holds at least one Hold On, Pick Two, Pick Three,
  Suspension, General Market or Whot.
- Understands Whot cards: it asks which shape was requested and follows it.

## Quick start

```bash
git clone https://github.com/0xmachinee/whot-cheat.git
cd whot-cheat
python3 main.py
```

Needs Python 3.10 or newer. Nothing to install.

## How to use it

Cards are entered in two steps: choose the **shape**, then type the **number**. Only
cards that still exist are offered, so you cannot enter a Cross 4 or the same card twice.

After the setup questions you get a menu:

```
 WHAT JUST HAPPENED?
 1) I played a card
 2) The opponent played a card
 3) I picked cards from the market
 4) The opponent picked cards from the market
 5) Correct the opponent's hand size
 6) Show full predictions
 7) Quit
```

When the opponent picks cards, the tool asks whether they picked because they had
nothing to play. Answer `n` if the pick was forced (Pick Two, Pick Three, General
Market), because a forced pick says nothing about their hand.

## Example

A new game: 5 cards each, Triangle 10 on the board, market untouched.

```
 Board card                 :Triangle 10
 Cards you cannot see       :48
 Market (pile)              :about 43 cards
 Opponent's hand            :5 cards

 Unseen cards by shape and number
  Circle   (11) 1, 2, 3, 4, 7, 8, 10, 11, 12, 13, 14
  Triangle (10) 1, 2, 4, 5, 7, 8, 11, 12, 13, 14
  Cross    ( 8) 2, 3, 5, 7, 10, 11, 13, 14
  Square   ( 8) 1, 2, 3, 5, 10, 11, 13, 14
  Star     ( 6) 1, 3, 4, 5, 7, 8
  Whot     ( 5) 20x5
```

Now the opponent picks 2 cards from the market. The same move gives different odds
depending on whether it was a clue:

|                                    | Forced pick | Could not play |
| ---------------------------------- | ----------- | -------------- |
| Triangles in their hand (expected) | 1.5         | **0.5**        |
| Chance they hold a Whot            | 56.2%       | **22.0%**      |
| Chance they hold a Hold On (1)     | 48.0%       | 52.8%          |

## How the predictions work

1. Cards you have not seen = the full deck, minus your hand, minus the cards played,
   minus the board card.
2. Every unseen card is either in the market or in the opponent's hand, so
   **opponent's hand = unseen cards - market**.
3. With no clues, every unseen card has the same chance of being in their hand:
   `hand size / unseen cards`. The chance they hold at least one of `k` copies is
   `1 - (U-H)/U * (U-H-1)/(U-1) * ...` (`k` terms), where `U` is the number of
   unseen cards and `H` the size of their hand.
4. A clue sets the chance of every playable card to zero in their old hand, scales
   the rest up so the total still equals their hand size, then adds the cards they
   picked from the market.

The clue maths was checked against a simulation of 60,000 games and agrees to within
about one percentage point. A stress test of 120,000 random moves found no broken rules.

## Project structure

```
whot-cheat/
├── main.py              starts the game
├── whot_engine/         the brain (no printing except cli.py)
│   ├── deck.py          the 54 cards
│   ├── state.py         what we know about the game, and the clue logic
│   ├── predict.py       the probability maths
│   └── cli.py           the questions and tables in the terminal
└── tests/               automatic tests
```

## Running the tests

```bash
python3 -m unittest -v
```

## Limits

- It assumes the opponent plays whenever they can. A clever player may hold back a
  Whot or a Pick Two on purpose, so treat the percentages as odds, not certainties.
- Two players only.
- With several clues in a row the numbers are a close approximation, not exact.
- When the market runs out, real Whot reshuffles the played cards. This is not handled yet.
- House rules differ. Edit `SPECIAL_CARDS` in `whot_engine/predict.py` to match yours.

## Roadmap

- [x] Terminal version
- [ ] Django web version, deployed on Render
- [ ] Frontend on Vercel
- [ ] Mobile app
