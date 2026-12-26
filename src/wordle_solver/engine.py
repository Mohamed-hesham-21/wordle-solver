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

_CODE_TO_PATTERN: tuple[Pattern, ...] = tuple(
    (
        TileState(code % 3),
        TileState((code // 3) % 3),
        TileState((code // 3 ** 2) % 3),
        TileState((code // 3 ** 3) % 3),
        TileState(code // 3 ** 4),
    )
    for code in range(243)
)

# Per-word bit-packed encoding:
# (s0..s4, b0..b4, m0..m4, counts) where s_i = (ord(ch) - 97) * 3,
# b_i = 1 << s_i, m_i = 7 << s_i, and counts packs all 26 letter counts (3 bits each).
EncodedWord = tuple[
    int, int, int, int, int,
    int, int, int, int, int,
    int, int, int, int, int,
    int,
]
_ENCODED_CACHE: dict[str, EncodedWord] = {}


def encode_word(word: str) -> EncodedWord:
    """Encode a 5-letter lowercase word into 3-bit-per-letter packed integers."""
    encoded = _ENCODED_CACHE.get(word)
    if encoded is not None:
        return encoded
    s0 = (ord(word[0]) - 97) * 3
    s1 = (ord(word[1]) - 97) * 3
    s2 = (ord(word[2]) - 97) * 3
    s3 = (ord(word[3]) - 97) * 3
    s4 = (ord(word[4]) - 97) * 3
    b0 = 1 << s0
    b1 = 1 << s1
    b2 = 1 << s2
    b3 = 1 << s3
    b4 = 1 << s4
    encoded = (
        s0, s1, s2, s3, s4,
        b0, b1, b2, b3, b4,
        7 << s0, 7 << s1, 7 << s2, 7 << s3, 7 << s4,
        b0 + b1 + b2 + b3 + b4,
    )
    _ENCODED_CACHE[word] = encoded
    return encoded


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


def pattern_to_code(pattern: Pattern) -> int:
    """Encode a 5-tile Pattern into a compact base-3 integer in 0..242.

    Formula:
        p[0] + 3*p[1] + 9*p[2] + 27*p[3] + 81*p[4]
    where ABSENT=0, PRESENT=1, CORRECT=2 (so bbbbb=0 and ggggg=242).

    TODO (Checkpoint 3.1): Implement base-3 pattern encoding!
    """

    return pattern[0] * 3**0 + pattern[1] * 3**1 + pattern[2] * 3**2 + pattern[3] * 3**3 + pattern[4] * 3**4

    
def code_to_pattern(code: int) -> Pattern:
    """Decode a base-3 pattern code (0..242) back into a 5-tile Pattern."""
    return _CODE_TO_PATTERN[code]

def compute_feedback_code(guess: str, target: str) -> int:
    """Compute the base-3 feedback code (0..242) for `guess` against `target`."""
    g0, g1, g2, g3, g4, b0, b1, b2, b3, b4, m0, m1, m2, m3, m4, _ = encode_word(guess)
    t0, t1, t2, t3, t4, _, _, _, _, _, _, _, _, _, _, rem = encode_word(target)

    code = 0
    # Pass 1 (Greens): exact matches consume their letter from `rem`
    if g0 == t0:
        code += 2
        rem -= b0
    if g1 == t1:
        code += 6
        rem -= b1
    if g2 == t2:
        code += 18
        rem -= b2
    if g3 == t3:
        code += 54
        rem -= b3
    if g4 == t4:
        code += 162
        rem -= b4

    # Pass 2 (Yellows): non-green positions check 3-bit remaining counts in `rem`
    if g0 != t0 and (rem & m0):
        code += 1
        rem -= b0
    if g1 != t1 and (rem & m1):
        code += 3
        rem -= b1
    if g2 != t2 and (rem & m2):
        code += 9
        rem -= b2
    if g3 != t3 and (rem & m3):
        code += 27
        rem -= b3
    if g4 != t4 and (rem & m4):
        code += 81
        rem -= b4

    return code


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
    """Return all words in `candidates` that would produce `pattern` for `guess`."""
    target_code = pattern_to_code(pattern)
    return [w for w in candidates if compute_feedback_code(guess, w) == target_code]
