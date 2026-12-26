"""Unit & performance tests for Optimization Checkpoint 3."""

import random
import time

import pytest

from wordle_solver.engine import (
    code_to_pattern,
    compute_feedback,
    compute_feedback_code,
    pattern_from_string,
    pattern_to_code,
)
from wordle_solver.models import TileState, WIN_PATTERN
from wordle_solver.solver import WordleSolver
from wordle_solver.words import load_answers


class TestPatternCodeEncoding:
    """Checkpoint 3.1: Base-3 pattern codes (0..242)."""

    def test_boundaries(self) -> None:
        all_absent = pattern_from_string("bbbbb")
        assert pattern_to_code(all_absent) == 0
        assert pattern_to_code(WIN_PATTERN) == 242
        assert code_to_pattern(0) == all_absent
        assert code_to_pattern(242) == WIN_PATTERN

    def test_round_trip_all_243_patterns(self) -> None:
        seen_codes: set[int] = set()
        for code in range(243):
            pattern = code_to_pattern(code)
            assert len(pattern) == 5
            assert all(isinstance(tile, TileState) for tile in pattern)
            assert pattern_to_code(pattern) == code
            seen_codes.add(code)
        assert len(seen_codes) == 243

    @pytest.mark.parametrize(
        ("guess", "target"),
        [
            ("crane", "crane"),
            ("brick", "fudge"),
            ("speed", "abide"),
            ("speed", "erase"),
            ("speed", "crepe"),
            ("geese", "crepe"),
            ("alley", "llama"),
            ("robot", "floor"),
            ("sassy", "basic"),
            ("mamma", "gamma"),
        ],
    )
    def test_compute_feedback_code_matches_edge_cases(self, guess: str, target: str) -> None:
        expected_pattern = compute_feedback(guess, target)
        code = compute_feedback_code(guess, target)
        assert code == pattern_to_code(expected_pattern)
        assert code_to_pattern(code) == expected_pattern

    def test_compute_feedback_code_matches_random_pairs(self) -> None:
        answers = load_answers()
        rng = random.Random(12345)
        for _ in range(2000):
            guess = rng.choice(answers)
            target = rng.choice(answers)
            expected = compute_feedback(guess, target)
            assert code_to_pattern(compute_feedback_code(guess, target)) == expected


class TestSolverPerformance:
    """Checkpoint 3.2-3.4: Verify real speedup without losing accuracy."""

    def test_ten_word_simulation_is_fast(self) -> None:
        solver = WordleSolver()
        sample = [
            "crane",
            "abbey",
            "jazzy",
            "watch",
            "vivid",
            "boxer",
            "nymph",
            "proxy",
            "mummy",
            "fuzzy",
        ]
        start = time.perf_counter()
        attempts = []
        for word in sample:
            res = solver.simulate_game(word)
            assert res.solved, f"Failed to solve {word!r}"
            attempts.append(res.attempts)
        elapsed = time.perf_counter() - start

        assert sum(attempts) / len(attempts) < 4.2
        # Baseline before optimization was ~59s; target is under 5s!
        assert elapsed < 5.0, f"Expected < 5.0s, took {elapsed:.2f}s"
