"""Interactive terminal assistant for playing Wordle alongside the solver."""

from rich.console import Console
from rich.table import Table

from wordle_solver.engine import pattern_from_string, pattern_to_emoji
from wordle_solver.models import WIN_PATTERN
from wordle_solver.solver import WordleSolver

console = Console()


def run_interactive_session(hard_mode: bool = False) -> None:
    """Guide the user turn-by-turn through a live Wordle puzzle."""
    solver = WordleSolver(hard_mode=hard_mode)
    console.print("[bold green]Wordle Interactive Solver[/bold green]")
    console.print(
        "Enter feedback as 5 chars using [bold]g[/bold]=green, [bold]y[/bold]=yellow, "
        "[bold]b[/bold]=gray (or 2/1/0). Type [bold]q[/bold] to quit.\n"
    )

    for turn in range(1, 7):
        if not solver.candidates:
            console.print("[bold red]No matching words left![/bold red] Double-check your feedback.")
            return

        suggestion = solver.next_guess()
        preview = ", ".join(solver.candidates[:8])
        if len(solver.candidates) > 8:
            preview += f", ... (+{len(solver.candidates) - 8} more)"

        console.print(
            f"[bold cyan]Turn {turn}/6[/bold cyan] | "
            f"Candidates: [bold]{len(solver.candidates)}[/bold] ({preview})"
        )
        console.print(f"Suggested guess: [bold yellow]{suggestion.upper()}[/bold yellow]")

        guess_input = console.input(f"Word guessed [{suggestion}]: ").strip().lower()
        if guess_input == "q":
            return
        guess = guess_input or suggestion
        if len(guess) != 5 or not guess.isalpha():
            console.print("[red]Please enter a valid 5-letter word.[/red]\n")
            continue

        while True:
            raw_feedback = console.input("Feedback (e.g. bybbg): ").strip().lower()
            if raw_feedback == "q":
                return
            try:
                pattern = pattern_from_string(raw_feedback)
                break
            except ValueError as exc:
                console.print(f"[red]{exc}[/red]")

        console.print(f"  {guess.upper()}  {pattern_to_emoji(pattern)}\n")
        solver.record_feedback(guess, pattern)

        if pattern == WIN_PATTERN:
            console.print(f"[bold green]Solved in {turn}/6![/bold green]")
            return

    console.print("[bold red]Out of guesses (6/6).[/bold red]")


def print_simulation_table(target: str, solver: WordleSolver) -> None:
    """Simulate a single game and display the turn-by-turn board."""
    result = solver.simulate_game(target)
    table = Table(title=f"Simulation for '{target.upper()}'")
    table.add_column("Turn", justify="right", style="cyan")
    table.add_column("Guess", style="bold")
    table.add_column("Feedback")

    for idx, turn in enumerate(result.guesses, start=1):
        table.add_row(str(idx), turn.guess.upper(), pattern_to_emoji(turn.pattern))

    console.print(table)
    if result.solved:
        console.print(f"[bold green]Solved in {result.attempts}/6![/bold green]")
    else:
        console.print(f"[bold red]Failed to solve '{target.upper()}' in 6 tries.[/bold red]")
