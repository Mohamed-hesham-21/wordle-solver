"""Unit tests for the Shannon-entropy solver (Milestone 3)."""

import math
import pytest

from wordle_solver.solver import (
    WordleSolver,
    choose_next_guess,
    score_guess_entropy,
)


class TestScoreGuessEntropy:
    def test_empty_candidates_returns_zero(self) -> None:
        assert score_guess_entropy("crane", []) == 0.0

    def test_single_candidate_returns_zero(self) -> None:
        assert score_guess_entropy("crane", ["crane"]) == 0.0

    def test_perfect_two_way_split_is_one_bit(self) -> None:
        # "crane" against ["crane", "plumb"] produces 2 distinct patterns (ggggg vs bbbbb)
        assert math.isclose(score_guess_entropy("crane", ["crane", "plumb"]), 1.0, rel_tol=1e-9)

    def test_perfect_four_way_split_is_two_bits(self) -> None:
        # Each target differs at a unique position relative to "aahed" or simple words
        # "abcde" against words producing 4 distinct patterns:
        # "slate" vs ["slate", "crane", "plumb", "vigor"] -> all 4 patterns distinct
        entropy = score_guess_entropy("slate", ["slate", "crane", "plumb", "vigor"])
        assert math.isclose(entropy, 2.0, rel_tol=1e-9)

    def test_more_informative_guess_scores_higher(self) -> None:
        # Classic Wordle trap: _atch words (batch, catch, hatch, match, patch, watch)
        # Guessing "batch" only distinguishes "batch" from the other 5 (low entropy).
        # Guessing "chomp" distinguishes c, h, m, p all at once (much higher entropy!).
        trap = ["batch", "catch", "hatch", "match", "patch", "watch"]
        assert score_guess_entropy("chomp", trap) > score_guess_entropy("batch", trap)


class TestChooseNextGuess:
    def test_raises_when_no_candidates(self) -> None:
        with pytest.raises(ValueError):
            choose_next_guess([], ["crane", "slate"])

    def test_returns_only_candidate_immediately(self) -> None:
        assert choose_next_guess(["crane"], ["slate", "salet", "crane"]) == "crane"

    def test_picks_from_candidates_when_two_remain(self) -> None:
        guess = choose_next_guess(["crane", "crate"], ["slate", "salet", "crane", "crate"])
        assert guess in {"crane", "crate"}

    def test_breaks_entropy_trap_in_normal_mode(self) -> None:
        trap = ["batch", "catch", "hatch", "match", "patch", "watch"]
        allowed = [*trap, "chomp", "whump"]
        # In normal mode, an info-gathering word like "chomp" beats any single _atch word
        guess = choose_next_guess(trap, allowed, hard_mode=False)
        assert guess in {"chomp", "whump"}

    def test_respects_hard_mode(self) -> None:
        trap = ["batch", "catch", "hatch", "match", "patch", "watch"]
        allowed = [*trap, "chomp"]
        guess = choose_next_guess(trap, allowed, hard_mode=True)
        assert guess in trap

    def test_tie_breaker_prefers_candidate_word(self) -> None:
        # All 3 candidates give 3 distinct patterns for BOTH "slate" (candidate) and "fudge" (non-candidate)
        # Wait: let's guarantee exact equal max entropy log2(3) for both a candidate and non-candidate:
        candidates = ["crane", "plumb", "vigor"]
        # Both "crane" (candidate) and "cxxxx" (non-candidate, wait use real words: "crypt")
        # Let's verify:
        # "crane" vs crane=ggggg, plumb=bbbbb, vigor=bybbb -> 3 distinct patterns -> log2(3)
        # "track" vs crane=byybb, plumb=bbbbb, vigor=bbbyb -> 3 distinct patterns -> log2(3)
        guess = choose_next_guess(candidates, ["track", "crane", "plumb", "vigor"])
        assert guess in candidates


class TestWordleSolverSimulation:
    def test_solves_sample_words_efficiently(self) -> None:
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
        attempts = []
        for word in sample:
            res = solver.simulate_game(word)
            assert res.solved, f"Failed to solve {word!r}: {res.guesses}"
            attempts.append(res.attempts)
        assert sum(attempts) / len(attempts) < 4.2

    def test_fallback_when_target_outside_curated_answers(self) -> None:
        # "tares" is a valid allowed guess in Wordle, NOT in the curated answers list
        solver = WordleSolver()
        assert "tares" not in solver.answers
        assert "tares" in solver.allowed_guesses

        res = solver.simulate_game("tares")
        assert res.solved
        assert solver.using_fallback
