"""Unit tests for the Wordle feedback engine (Milestone 2)."""

import pytest

from wordle_solver.engine import (
    compute_feedback,
    filter_candidates,
    pattern_from_string,
    pattern_to_emoji,
)
from wordle_solver.models import TileState, WIN_PATTERN


class TestPatternHelpers:
    def test_pattern_from_letters(self) -> None:
        assert pattern_from_string("gYbBg") == (
            TileState.CORRECT,
            TileState.PRESENT,
            TileState.ABSENT,
            TileState.ABSENT,
            TileState.CORRECT,
        )

    def test_pattern_to_emoji(self) -> None:
        pat = pattern_from_string("gybbg")
        assert pattern_to_emoji(pat) == "🟩🟨⬛⬛🟩"

    def test_invalid_pattern_length_raises(self) -> None:
        with pytest.raises(ValueError):
            pattern_from_string("gyb")


class TestComputeFeedback:
    def test_exact_match_all_green(self) -> None:
        assert compute_feedback("crane", "crane") == WIN_PATTERN

    def test_no_matching_letters_all_gray(self) -> None:
        assert compute_feedback("brick", "plumb") == pattern_from_string("ybbbb")
        assert compute_feedback("brick", "fudge") == pattern_from_string("bbbbb")

    def test_mixed_green_and_yellow(self) -> None:
        assert compute_feedback("crane", "trace") == pattern_from_string("yggbg")

    @pytest.mark.parametrize(
        ("guess", "target", "expected"),
        [
            # Only one 'e' in target -> first 'e' yellow, second 'e' gray
            ("speed", "abide", "bbyby"),
            # Two 'e's in target, neither aligned -> both 'e's yellow
            ("speed", "erase", "ybyyb"),
            # Two 'e's in target, one green + one yellow
            ("speed", "crepe", "bygyb"),
            # Classic two-pass trap: green 'e's consume all target 'e's, so earlier 'e' is gray!
            ("geese", "crepe", "bbgbg"),
            # Duplicate 'l': one green, one yellow
            ("alley", "llama", "ygybb"),
            # Duplicate 'o': one green at idx 3, one yellow at idx 1
            ("robot", "floor", "yybgb"),
            # Triple 's' vs single green 's': other two 's's MUST be gray
            ("sassy", "basic", "bggbb"),
        ],
    )
    def test_duplicate_letter_rules(self, guess: str, target: str, expected: str) -> None:
        assert compute_feedback(guess, target) == pattern_from_string(expected)


class TestFilterCandidates:
    def test_filters_to_consistent_words_only(self) -> None:
        candidates = ["crane", "crate", "trace", "brace", "slate", "abide"]
        # Guessing "crane" against "crate" gives g g g b g
        pattern = pattern_from_string("gggbg")
        assert filter_candidates(candidates, "crane", pattern) == ["crate"]

    def test_filters_with_duplicate_letter_constraint(self) -> None:
        # If guess="sassy" yields bggbb, target has 'a' at 1, 's' at 2, and NO other 's'
        candidates = ["basic", "oasis", "sassy", "basin", "basks"]
        pattern = pattern_from_string("bggbb")
        assert filter_candidates(candidates, "sassy", pattern) == ["basic", "basin"]
