# word-duel

Find as many words as you can from 9 random letters in **60 seconds**.

## Run

```bash
python3 word_duel.py
```

Requires Python 3.9+ and a terminal at least 80×24.

## Scoring

| Length | Points |
|--------|--------|
| 3      | 1      |
| 4      | 2      |
| 5      | 4      |
| 6      | 7      |
| 7      | 10     |
| 8      | 14     |
| 9      | 18     |

High scores are saved to `scores.json`.

## Controls

| Key | Action |
|-----|--------|
| Letters | Type your word |
| Enter | Submit word |
| Backspace | Delete last letter |
| ESC | Quit game early |

After the game ends: **R** to play again, **Q** to quit.
