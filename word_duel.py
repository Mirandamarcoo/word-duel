#!/usr/bin/env python3
"""word-duel — find as many words as you can from 9 letters in 60 seconds."""

import curses
import random
import time
import json
from pathlib import Path
from collections import Counter

GAME_DURATION = 60
SCORES_FILE = Path(__file__).parent / "scores.json"
DICT_FILE = "/usr/share/dict/words"

VOWELS     = list("AAAAAEEEEEEIIIIOOOOOUUU")
CONSONANTS = list("BBCCDDDFFGGGHHJKLLLLMMMNNNNNPPQRRRRSSSSTTTTTVVWWXYZ")

SCORING = {3: 1, 4: 2, 5: 4, 6: 7, 7: 10, 8: 14, 9: 18}

# ── colour pair IDs ──────────────────────────────────────────────────────────
C_LETTERS = 1
C_GOOD    = 2
C_BAD     = 3
C_TIMER   = 4
C_DIM     = 5


def generate_letters():
    vowels     = random.choices(VOWELS, k=4)
    consonants = random.choices(CONSONANTS, k=5)
    letters    = vowels + consonants
    random.shuffle(letters)
    return [l.upper() for l in letters]


def load_valid_words(letters):
    available = Counter(letters)
    valid = set()
    try:
        with open(DICT_FILE) as f:
            for line in f:
                word = line.strip().upper()
                if 3 <= len(word) <= 9 and word.isalpha():
                    wc = Counter(word)
                    if all(wc[c] <= available[c] for c in wc):
                        valid.add(word)
    except FileNotFoundError:
        pass
    return valid


def word_score(word):
    return SCORING.get(len(word), 18)


def load_scores():
    try:
        return json.loads(SCORES_FILE.read_text())
    except (FileNotFoundError, json.JSONDecodeError):
        return []


def save_score(score, found_count):
    scores = load_scores()
    scores.append({"score": score, "words": found_count, "date": time.strftime("%Y-%m-%d")})
    scores.sort(key=lambda x: x["score"], reverse=True)
    scores = scores[:10]
    SCORES_FILE.write_text(json.dumps(scores, indent=2))
    return scores


# ── screens ──────────────────────────────────────────────────────────────────

def splash_screen(stdscr):
    """Show instructions and wait for any key."""
    curses.curs_set(0)
    stdscr.erase()
    h, w = stdscr.getmaxyx()

    lines = [
        "",
        "  ╔══════════════════════════════════╗",
        "  ║          W O R D  D U E L        ║",
        "  ╚══════════════════════════════════╝",
        "",
        "  You get 9 random letters and 60 seconds.",
        "  Type words that use only those letters",
        "  (each letter only as many times as it appears).",
        "",
        "  Scoring per word:",
        "    3 letters → 1 pt     6 letters → 7 pts",
        "    4 letters → 2 pts    7 letters → 10 pts",
        "    5 letters → 4 pts    8 letters → 14 pts",
        "                         9 letters → 18 pts",
        "",
        "  ESC quits early.  Good luck!",
        "",
        "  ─────────────── Press any key ───────────────",
    ]
    for i, line in enumerate(lines):
        if i < h - 1:
            try:
                stdscr.addstr(i, 0, line[:w - 1],
                              curses.color_pair(C_LETTERS) | curses.A_BOLD
                              if "W O R D  D U E L" in line else 0)
            except curses.error:
                pass

    stdscr.nodelay(False)
    stdscr.refresh()
    stdscr.getch()


def loading_screen(stdscr):
    stdscr.erase()
    h, w = stdscr.getmaxyx()
    msg = "  Shuffling letters and loading dictionary…"
    try:
        stdscr.addstr(h // 2, 0, msg[:w - 1])
    except curses.error:
        pass
    stdscr.refresh()


def game_screen(stdscr, letters, valid_words):
    curses.curs_set(1)
    stdscr.nodelay(True)
    stdscr.timeout(80)

    found   = {}
    current = ""
    message = ""
    msg_until = 0
    start   = time.monotonic()
    total_possible = sum(word_score(w) for w in valid_words)

    while True:
        elapsed   = time.monotonic() - start
        remaining = max(0.0, GAME_DURATION - elapsed)

        stdscr.erase()
        h, w = stdscr.getmaxyx()

        # ── header ────────────────────────────────────────────────────────
        title      = " WORD DUEL "
        timer_str  = f" {int(remaining // 60)}:{int(remaining % 60):02d} "
        urgent     = remaining < 10
        timer_attr = curses.color_pair(C_BAD) | curses.A_BOLD if urgent else \
                     curses.color_pair(C_TIMER) | curses.A_BOLD

        try:
            stdscr.addstr(0, max(0, (w - len(title)) // 2), title, curses.A_BOLD)
            stdscr.addstr(0, w - len(timer_str) - 1, timer_str, timer_attr)
            stdscr.addstr(1, 0, "─" * (w - 1))
        except curses.error:
            pass

        # ── letters ───────────────────────────────────────────────────────
        letter_str = "  ".join(letters)
        try:
            stdscr.addstr(3, max(0, (w - len(letter_str)) // 2), letter_str,
                          curses.color_pair(C_LETTERS) | curses.A_BOLD)
            hint = f"({len(valid_words)} words possible, top score {total_possible} pts)"
            stdscr.addstr(4, max(0, (w - len(hint)) // 2), hint,
                          curses.color_pair(C_DIM))
        except curses.error:
            pass

        # ── input line ────────────────────────────────────────────────────
        prompt = f"  > {current}_"
        try:
            stdscr.addstr(6, 0, prompt[:w - 1], curses.A_BOLD)
        except curses.error:
            pass

        # ── message ───────────────────────────────────────────────────────
        if message and time.monotonic() < msg_until:
            is_good = message.startswith("+")
            attr    = curses.color_pair(C_GOOD) | curses.A_BOLD if is_good else \
                      curses.color_pair(C_BAD)  | curses.A_BOLD
            try:
                stdscr.addstr(7, 2, message[:w - 3], attr)
            except curses.error:
                pass

        # ── score bar ─────────────────────────────────────────────────────
        score      = sum(found.values())
        score_line = f"  Found: {len(found)} word{'s' if len(found) != 1 else ''}  •  Score: {score}"
        try:
            stdscr.addstr(9, 0, "─" * (w - 1))
            stdscr.addstr(10, 0, score_line, curses.A_BOLD)
            stdscr.addstr(11, 0, "─" * (w - 1))
        except curses.error:
            pass

        # ── found-words list ─────────────────────────────────────────────
        row  = 12
        line = ""
        for word, pts in sorted(found.items(), key=lambda x: (-x[1], x[0])):
            chunk = f"{word}(+{pts})  "
            if len(line) + len(chunk) >= w - 2:
                if row < h - 2:
                    try:
                        stdscr.addstr(row, 2, line)
                    except curses.error:
                        pass
                    row  += 1
                line = chunk
            else:
                line += chunk
        if line and row < h - 2:
            try:
                stdscr.addstr(row, 2, line)
            except curses.error:
                pass

        # ── footer ────────────────────────────────────────────────────────
        footer = " ESC quit  |  type a word + Enter "
        try:
            stdscr.addstr(h - 1, 0, footer[:w - 1], curses.color_pair(C_DIM))
        except curses.error:
            pass

        # Move cursor to end of input
        try:
            stdscr.move(6, min(len(prompt) - 1, w - 1))
        except curses.error:
            pass

        stdscr.refresh()

        if remaining <= 0:
            break

        # ── keyboard ──────────────────────────────────────────────────────
        try:
            ch = stdscr.getch()
        except curses.error:
            continue

        if ch == curses.KEY_RESIZE:
            continue
        elif ch == 27:  # ESC
            break
        elif ch in (10, 13):  # Enter
            word    = current.strip().upper()
            current = ""
            if not word:
                pass
            elif word in found:
                message   = f"'{word}' already found!"
                msg_until = time.monotonic() + 1.5
            elif word not in valid_words:
                message   = f"'{word}' — not a valid word"
                msg_until = time.monotonic() + 1.5
            else:
                pts          = word_score(word)
                found[word]  = pts
                message      = f"+{pts}  for  {word}!"
                msg_until    = time.monotonic() + 1.2
        elif ch in (127, curses.KEY_BACKSPACE, 8):
            current = current[:-1]
        elif 65 <= ch <= 90 or 97 <= ch <= 122:  # A-Z a-z only
            if len(current) < 9:
                current += chr(ch).upper()

    return found


def results_screen(stdscr, found, valid_words):
    curses.curs_set(0)
    stdscr.nodelay(False)
    stdscr.timeout(-1)

    score      = sum(found.values())
    all_scores = save_score(score, len(found))
    best       = all_scores[0]["score"] if all_scores else score
    missed     = sorted(valid_words - set(found.keys()), key=lambda w: (-word_score(w), w))

    while True:
        stdscr.erase()
        h, w = stdscr.getmaxyx()
        row  = 0

        def put(text, attr=0):
            nonlocal row
            if row < h - 1:
                try:
                    stdscr.addstr(row, 0, text[:w - 1], attr)
                except curses.error:
                    pass
            row += 1

        put("")
        put("  ── TIME'S UP! ──────────────────────────────", curses.A_BOLD)
        put("")
        pb_mark = "  ← NEW BEST!" if score == best and len(all_scores) > 1 else ""
        put(f"  Score: {score} pts   Words found: {len(found)}{pb_mark}", curses.A_BOLD)
        put(f"  Personal best: {best} pts")
        put("")

        if found:
            put("  Your words:", curses.color_pair(C_GOOD) | curses.A_BOLD)
            chunks = "  ".join(f"{wd}(+{pts})" for wd, pts in
                               sorted(found.items(), key=lambda x: (-x[1], x[0])))
            put(f"  {chunks[:w - 4]}")
            put("")

        missed_top = missed[:20]
        if missed_top:
            put(f"  Words you missed ({len(missed)} total):",
                curses.color_pair(C_BAD) | curses.A_BOLD)
            chunks = "  ".join(f"{wd}(+{word_score(wd)})" for wd in missed_top)
            if len(missed) > 20:
                chunks += "  …"
            put(f"  {chunks[:w - 4]}")
            put("")

        put("  ─── Top scores ──────────────────────────────")
        for i, s in enumerate(all_scores[:5]):
            marker = "  ← you" if s["score"] == score and i == 0 else ""
            put(f"  #{i + 1}  {s['score']:>5} pts   {s['words']} words   {s['date']}{marker}")

        try:
            stdscr.addstr(h - 1, 0, " [R] play again   [Q] quit "[:w - 1],
                          curses.color_pair(C_DIM))
        except curses.error:
            pass

        stdscr.refresh()
        ch = stdscr.getch()
        if ch in (ord('q'), ord('Q')):
            return False
        if ch in (ord('r'), ord('R')):
            return True


# ── entry point ──────────────────────────────────────────────────────────────

def main(stdscr):
    curses.start_color()
    curses.use_default_colors()
    curses.init_pair(C_LETTERS, curses.COLOR_YELLOW,  -1)
    curses.init_pair(C_GOOD,    curses.COLOR_GREEN,   -1)
    curses.init_pair(C_BAD,     curses.COLOR_RED,     -1)
    curses.init_pair(C_TIMER,   curses.COLOR_CYAN,    -1)
    curses.init_pair(C_DIM,     curses.COLOR_WHITE,   -1)

    first_run = True
    while True:
        if first_run:
            splash_screen(stdscr)
            first_run = False

        loading_screen(stdscr)
        letters     = generate_letters()
        valid_words = load_valid_words(letters)

        found       = game_screen(stdscr, letters, valid_words)
        play_again  = results_screen(stdscr, found, valid_words)
        if not play_again:
            break


if __name__ == "__main__":
    curses.wrapper(main)
