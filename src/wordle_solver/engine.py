"""Core Wordle rules: feedback calculation and candidate word filtering."""

from collections import Counter

from wordle_solver.models import Pattern, TileState

_CHAR_TO_STATE: dict[str, TileState] = {
    "b": TileState.ABSENT,
    "0": TileState.ABSENT,
    ".": TileState.ABSENT,
    "⬛": TileState.ABSENT,
    "⬜": TileState.ABSENT,
    "y": TileState.PRESENT,
    "1": TileState.PRESENT,
    "🟨": TileState.PRESENT,
    "g": TileState.CORRECT,
    "2": TileState.CORRECT,
    "🟩": TileState.CORRECT,
}

_STATE_TO_EMOJI: dict[TileState, str] = {
    TileState.ABSENT: "⬛",
    TileState.PRESENT: "🟨",
    TileState.CORRECT: "🟩",
}


def pattern_from_string(raw: str) -> Pattern:
    """Parse a 5-character feedback string (e.g. 'bybbg' or '⬛🟨⬛⬛🟩') into a Pattern."""
    cleaned = raw.strip().lower()
    if len(cleaned) != 5:
        raise ValueError(f"Expected 5 feedback characters, got {len(cleaned)!r}: {raw!r}")
    states: list[TileState] = []
    for ch in cleaned:
        if ch not in _CHAR_TO_STATE:
            raise ValueError(f"Invalid feedback character {ch!r}. Use g/y/b (or 2/1/0).")
        states.append(_CHAR_TO_STATE[ch])
    return (states[0], states[1], states[2], states[3], states[4])


def pattern_to_emoji(pattern: Pattern) -> str:
    """Format a Pattern as a 5-emoji string like '⬛🟨🟩⬛⬛'."""
    return "".join(_STATE_TO_EMOJI[state] for state in pattern)


def compute_feedback(guess: str, target: str) -> Pattern:
    """Compute the official Wordle feedback pattern for `guess` against `target`.

    Rules for duplicate letters (the tricky part of Wordle!):
    1. First pass (Greens): Any position where `guess[i] == target[i]` gets
       `TileState.CORRECT` and consumes that letter from `target`.
    2. Second pass (Yellows / Grays): For every remaining non-green position `i`,
       if `guess[i]` still has count > 0 in the remaining `target` letters, mark it
       `TileState.PRESENT` and decrement the remaining count; otherwise `TileState.ABSENT`.

    Example:
        guess="geese", target="crepe" -> (ABSENT, ABSENT, CORRECT, ABSENT, CORRECT)
        Because the two 'e's at indices 2 and 4 are green, the 'e' at index 1 is gray!

    TODO (Checkpoint 1): Implement this two-pass algorithm!
    Hint: `remaining = Counter(target)` works great for tracking unused target letters.
    """ 
    remaining = Counter(target)
    pattern: list[TileState] = [TileState.ABSENT] * 5
    for i in range(len(target)):
        if target[i] == guess[i]:
            pattern[i] = TileState.CORRECT
            remaining[guess[i]] -= 1
    for i in range(len(target)):
        if target[i] == guess[i]:
            continue

        if remaining[guess[i]] > 0 :
            pattern[i] = TileState.PRESENT
            remaining[guess[i]] -= 1
        else: pattern[i] =  TileState.ABSENT

    return (pattern[0], pattern[1], pattern[2], pattern[3], pattern[4])


def filter_candidates(
        
    candidates: list[str],
    guess: str,
    pattern: Pattern,
) -> list[str]:
    """Return all words in `candidates` that would produce `pattern` for `guess`.

    Think about why this one-liner works:
    A word `w` is still a valid secret answer if and only if
    `compute_feedback(guess, w) == pattern`.

    TODO (Checkpoint 1): Implement candidate filtering!
    """
    filtered_Candidates = []
    for w in candidates:
        if compute_feedback(guess=guess, target=w) == pattern:
            filtered_Candidates.append(w)
    return filtered_Candidates
