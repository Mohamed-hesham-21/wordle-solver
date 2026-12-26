"""Information-theory (Shannon entropy) Wordle solver."""

import math

from wordle_solver.engine import compute_feedback, filter_candidates
from wordle_solver.models import GuessFeedback, Pattern, SolveResult, WIN_PATTERN
from wordle_solver.words import load_allowed_guesses, load_answers

# Mathematically optimal opening word for classic Wordle (~3.42 avg guesses)
DEFAULT_OPENING_WORD = "salet"


def score_guess_entropy(guess: str, candidates: list[str]) -> float:
    """Compute expected information gain (Shannon entropy, in bits) for `guess`.

    How it works:
    1. If `candidates` is empty, return 0.0.
    2. For every possible secret `target` in `candidates`, compute the feedback
       pattern `compute_feedback(guess, target)` and count how many targets fall
       into each pattern bucket.
    3. For each bucket with `count` targets out of `total = len(candidates)`:
           p = count / total
           entropy += -p * math.log2(p)
    4. Return `entropy`.

    Intuition:
    - If all candidates give the same pattern, p = 1.0 -> entropy = 0.0 bits (useless guess).
    - If 4 candidates split into 4 distinct patterns, each p = 0.25 -> entropy = 2.0 bits (ideal!).

    TODO (Checkpoint 2): Implement Shannon entropy scoring!
    """
    if len(candidates) == 0:
        return 0.0
    buckets : dict =  {}
    for w in candidates:
        pattern : Pattern = compute_feedback(guess=guess, target=w)
        if pattern not in buckets:
            buckets[pattern] = 0
        buckets[pattern] += 1
    total = len(candidates)
    entropy = 0.0
    for count in buckets.values():
        p = count / total
        entropy += -p * math.log2(p)
    return entropy
    

def choose_next_guess(
    candidates: list[str],
    allowed_guesses: list[str],
    hard_mode: bool = False,
    opening_word: str = DEFAULT_OPENING_WORD,
) -> str:
    """Pick the best next 5-letter guess to minimize remaining uncertainty.

    Recommended strategy:
    1. If `candidates` is empty, raise `ValueError("No candidate words remaining")`.
    2. If `len(candidates) <= 2`, return `candidates[0]` immediately (no non-candidate
       can beat a 50%-100% immediate win!).
    3. Choose the pool of words to evaluate:
       `pool = candidates if hard_mode else allowed_guesses`
    4. Fast-path Turn 1: if `len(candidates) >= 2000` and `opening_word in pool`,
       return `opening_word` directly (avoids scoring 12,972 x 2,315 pairs every game).
    5. Otherwise, score every `word` in `pool` using `score_guess_entropy(word, candidates)`
       and return the word with the highest entropy.
       Tie-breaker: when two words have (nearly) equal entropy (e.g. rounded to 9 decimals),
       prefer a word that is in `candidates` so you can win immediately!

    TODO (Checkpoint 2): Implement optimal guess selection!
    """
    if len(candidates) == 0:
        raise ValueError("No candidate words remaining")
    if len(candidates) <= 2:
        return candidates[0]

    pool = candidates if hard_mode else allowed_guesses
    if len(candidates) >= 2000 and opening_word in pool:
        return opening_word

    candidates_set = set(candidates)
    return max(
        pool,
        key=lambda word: (
            round(score_guess_entropy(word, candidates=candidates), 9),
            1 if word in candidates_set else 0,
        ),
    )


class WordleSolver:
    """Stateful Wordle solver that tracks guesses, narrows candidates, and handles fallback."""

    def __init__(
        self,
        answers: list[str] | None = None,
        allowed_guesses: list[str] | None = None,
        hard_mode: bool = False,
        opening_word: str = DEFAULT_OPENING_WORD,
    ) -> None:
        self.answers: list[str] = list(answers) if answers is not None else load_answers()
        self.allowed_guesses: list[str] = (
            list(allowed_guesses) if allowed_guesses is not None else load_allowed_guesses()
        )
        self.hard_mode = hard_mode
        self.opening_word = opening_word
        self.candidates: list[str] = []
        self.history: list[GuessFeedback] = []
        self.excluded_guesses: set[str] = set()
        self.using_fallback: bool = False
        self.reset()

    def reset(self) -> None:
        """Reset solver state for a brand-new game."""
        self.candidates = list(self.answers)
        self.history = []
        self.excluded_guesses = set()
        self.using_fallback = False

    def exclude_guess(self, word: str) -> None:
        """Mark a word as rejected by the target Wordle site (e.g. 'Not in word list')."""
        self.excluded_guesses.add(word.lower())

    def record_feedback(self, guess: str, pattern: Pattern) -> list[str]:
        """Record a guess + observed pattern and narrow the remaining candidate list.

        If narrowing empties the curated answer list (for example, NYT picked a word
        not in the original 2,315 list), automatically fall back to filtering the full
        `allowed_guesses` dictionary against all recorded history.
        """
        guess = guess.lower()
        self.history.append(GuessFeedback(guess=guess, pattern=pattern))
        self.candidates = filter_candidates(self.candidates, guess, pattern)

        if not self.candidates and not self.using_fallback:
            self.using_fallback = True
            fallback = list(self.allowed_guesses)
            for past in self.history:
                fallback = filter_candidates(fallback, past.guess, past.pattern)
            self.candidates = fallback

        return self.candidates

    def next_guess(self) -> str:
        """Return the recommended next guess given current candidates and exclusions."""
        available_allowed = [
            w for w in self.allowed_guesses if w not in self.excluded_guesses
        ]
        available_candidates = [
            w for w in self.candidates if w not in self.excluded_guesses
        ]
        opening = self.opening_word if self.opening_word not in self.excluded_guesses else ""
        return choose_next_guess(
            candidates=available_candidates,
            allowed_guesses=available_allowed,
            hard_mode=self.hard_mode,
            opening_word=opening,
        )

    def simulate_game(self, target: str, max_attempts: int = 6) -> SolveResult:
        """Play a full simulated game against `target` and return the SolveResult."""
        target = target.lower()
        self.reset()

        for _ in range(max_attempts):
            guess = self.next_guess()
            pattern = compute_feedback(guess, target)
            self.record_feedback(guess, pattern)
            if pattern == WIN_PATTERN:
                return SolveResult(solved=True, guesses=list(self.history), answer=target)

        return SolveResult(solved=False, guesses=list(self.history), answer=target)
