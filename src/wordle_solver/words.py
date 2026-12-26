"""Word list loading utilities for Wordle answers and allowed guesses."""

from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[2]
DATA_DIR = PROJECT_ROOT / "data"


def load_word_list(path: Path) -> list[str]:
    """Load lowercase 5-letter alphabetic words from a newline-delimited file."""
    words: list[str] = []
    seen: set[str] = set()
    for raw_line in path.read_text(encoding="utf-8").splitlines():
        word = raw_line.strip().lower()
        if len(word) == 5 and word.isalpha() and word not in seen:
            seen.add(word)
            words.append(word)
    return words


def load_answers(data_dir: Path = DATA_DIR) -> list[str]:
    """Load the curated Wordle answer list (~2,309 common 5-letter words)."""
    return load_word_list(data_dir / "answers.txt")


def load_allowed_guesses(data_dir: Path = DATA_DIR) -> list[str]:
    """Load the full list of valid 5-letter Wordle guesses (superset of answers)."""
    answers = load_answers(data_dir)
    allowed_path = data_dir / "allowed.txt"
    extra = load_word_list(allowed_path) if allowed_path.exists() else []
    # Guarantee every answer is also in allowed guesses, preserving deduplication
    combined = list(dict.fromkeys([*answers, *extra]))
    return combined
