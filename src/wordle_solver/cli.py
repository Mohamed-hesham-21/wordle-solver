"""Command-line interface for wordle-solver."""

import argparse
from collections import Counter
import random
import sys
import time

from rich.console import Console
from rich.progress import track
from rich.table import Table

from wordle_solver.interactive import print_simulation_table, run_interactive_session
from wordle_solver.solver import WordleSolver
from wordle_solver.words import load_answers

console = Console()


def cmd_solve(args: argparse.Namespace) -> int:
    run_interactive_session(hard_mode=args.hard_mode)
    return 0


def cmd_simulate(args: argparse.Namespace) -> int:
    target = args.word.strip().lower()
    if len(target) != 5 or not target.isalpha():
        console.print(f"[red]Target must be a 5-letter word, got {args.word!r}.[/red]")
        return 1
    solver = WordleSolver(hard_mode=args.hard_mode)
    print_simulation_table(target, solver)
    return 0


def cmd_benchmark(args: argparse.Namespace) -> int:
    answers = load_answers()
    if args.limit is not None and args.limit < len(answers):
        rng = random.Random(args.seed)
        sample = rng.sample(answers, args.limit)
    else:
        sample = answers

    solver = WordleSolver(hard_mode=args.hard_mode)
    distribution: Counter[int] = Counter()
    failures: list[str] = []
    start = time.perf_counter()

    for target in track(sample, description=f"Benchmarking {len(sample)} words..."):
        result = solver.simulate_game(target)
        if result.solved:
            distribution[result.attempts] += 1
        else:
            failures.append(target)

    elapsed = time.perf_counter() - start
    wins = len(sample) - len(failures)
    win_rate = (wins / len(sample)) * 100 if sample else 0.0
    total_guesses = sum(k * v for k, v in distribution.items()) + (len(failures) * 7)
    avg_guesses = total_guesses / len(sample) if sample else 0.0

    table = Table(title=f"Benchmark Results ({len(sample)} words, {elapsed:.1f}s)")
    table.add_column("Guesses", justify="right", style="cyan")
    table.add_column("Count", justify="right")
    table.add_column("Bar", style="green")

    max_count = max(distribution.values(), default=1)
    for k in range(1, 7):
        count = distribution[k]
        bar = "█" * int((count / max_count) * 30)
        table.add_row(str(k), str(count), bar)
    table.add_row("X", str(len(failures)), "[red]" + "█" * min(len(failures), 30) + "[/red]")

    console.print(table)
    console.print(
        f"Win rate: [bold green]{win_rate:.2f}%[/bold green] ({wins}/{len(sample)}) | "
        f"Average guesses: [bold yellow]{avg_guesses:.3f}[/bold yellow]"
    )
    if failures:
        console.print(f"[red]Failed words ({len(failures)}):[/red] {', '.join(failures[:20])}")
    return 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="wordle-solver",
        description="Information-theory Wordle solver & NYT daily auto-submitter.",
    )
    sub = parser.add_subparsers(dest="command", required=True)

    p_solve = sub.add_parser("solve", help="Interactive Wordle assistant")
    p_solve.add_argument("--hard-mode", action="store_true", help="Restrict guesses to candidates")
    p_solve.set_defaults(func=cmd_solve)

    p_sim = sub.add_parser("simulate", help="Simulate solving a specific 5-letter target word")
    p_sim.add_argument("word", help="Secret 5-letter target word")
    p_sim.add_argument("--hard-mode", action="store_true", help="Restrict guesses to candidates")
    p_sim.set_defaults(func=cmd_simulate)

    p_bench = sub.add_parser("benchmark", help="Benchmark solver across the answer dictionary")
    p_bench.add_argument("--limit", type=int, default=None, help="Random sample size (default: all)")
    p_bench.add_argument("--seed", type=int, default=42, help="Random seed for sampling")
    p_bench.add_argument("--hard-mode", action="store_true", help="Restrict guesses to candidates")
    p_bench.set_defaults(func=cmd_benchmark)

    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    return args.func(args)


if __name__ == "__main__":
    sys.exit(main())
