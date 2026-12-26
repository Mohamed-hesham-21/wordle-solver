"""Core data models for Wordle feedback, patterns, and solve runs."""

from dataclasses import dataclass, field
from enum import IntEnum


class TileState(IntEnum):
    """Feedback state for a single letter tile in Wordle."""

    ABSENT = 0   # Gray / Black — letter is not in the remaining target positions
    PRESENT = 1  # Yellow — letter is in the target, but in a different position
    CORRECT = 2  # Green — letter is in the exact right position


# A 5-tile feedback pattern, e.g. (TileState.ABSENT, TileState.PRESENT, ...)
Pattern = tuple[TileState, TileState, TileState, TileState, TileState]

WIN_PATTERN: Pattern = (
    TileState.CORRECT,
    TileState.CORRECT,
    TileState.CORRECT,
    TileState.CORRECT,
    TileState.CORRECT,
)


@dataclass(frozen=True)
class GuessFeedback:
    """Pairs a 5-letter guess with its resulting 5-tile pattern."""

    guess: str
    pattern: Pattern


@dataclass
class SolveResult:
    """Outcome of a single Wordle game (simulated or live)."""

    solved: bool
    guesses: list[GuessFeedback] = field(default_factory=list)
    answer: str | None = None

    @property
    def attempts(self) -> int:
        return len(self.guesses)
