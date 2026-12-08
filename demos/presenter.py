"""Shared helpers for the workshop demos: a consistent look and presenter-controlled pacing.

Every demo pauses between steps and waits for Enter, so the presenter controls the pace.
Run any demo with --auto to play it straight through (useful for testing or self-study).
"""
import sys
import time
from contextlib import contextmanager

from rich.console import Console
from rich.panel import Panel
from rich.rule import Rule
from rich.table import Table
from rich.theme import Theme

THEME = Theme({
    "accent": "bold #14b8a6",      # teal
    "warn": "bold #f59e0b",        # amber
    "bad": "bold #ef4444",
    "good": "bold #22c55e",
    "muted": "#94a3b8",
    "secret": "bold #f472b6",
    "cipher": "#a78bfa",
})
console = Console(theme=THEME, highlight=False)
AUTO = "--auto" in sys.argv


def banner(number, title, subtitle):
    console.print()
    console.print(Panel.fit(
        f"[accent]Demo {number}[/accent]  ·  [bold]{title}[/bold]\n[muted]{subtitle}[/muted]",
        title="FHE Fundamentals Workshop", border_style="#14b8a6", padding=(1, 4)))


def step(title, problem=None):
    """Start a new step: a rule with the step title, and the problem it answers."""
    pause()
    console.print()
    console.print(Rule(f"[accent]{title}[/accent]", style="#334155"))
    if problem:
        console.print(f"[warn]Problem:[/warn] {problem}\n")


def pause(msg="press Enter to continue"):
    if AUTO:
        return
    console.print(f"[muted]   ⏎ {msg}[/muted]", end="")
    try:
        input()
    except EOFError:
        pass


def note(text):
    console.print(Panel(text, border_style="#475569", padding=(0, 2)))


def takeaway(text):
    console.print(Panel(f"[bold]{text}[/bold]", title="Takeaway", title_align="left",
                        border_style="#22c55e", padding=(1, 2)))


def table(title, columns, rows, **kw):
    t = Table(title=title, title_style="bold", border_style="#475569", header_style="bold #14b8a6", **kw)
    for c in columns:
        if isinstance(c, tuple):
            t.add_column(c[0], justify=c[1])
        else:
            t.add_column(c)
    for r in rows:
        t.add_row(*[str(x) for x in r])
    console.print(t)


def short(n, keep=18):
    """Show a big integer as its first digits plus its length."""
    s = str(n)
    if len(s) <= keep + 4:
        return s
    return f"{s[:keep]}…  ({len(s)} digits)"


def bar(value, limit, width=40):
    """A text meter: how full is the noise budget?"""
    frac = min(value / limit, 1.0)
    filled = int(round(frac * width))
    colour = "good" if frac < 0.6 else ("warn" if frac < 1.0 else "bad")
    over = " OVERFLOW" if value > limit else ""
    return f"[{colour}]{'█' * filled}[/{colour}][muted]{'·' * (width - filled)}[/muted] {value:.0f}/{limit:.0f}[bad]{over}[/bad]"


@contextmanager
def timed(label):
    """Show a spinner while something runs, then report how long it took."""
    t0 = time.perf_counter()
    with console.status(f"[accent]{label}…[/accent]", spinner="dots"):
        box = {}
        yield box
    box["seconds"] = time.perf_counter() - t0
    console.print(f"[muted]   {label}: {box['seconds'] * 1000:.0f} ms[/muted]")
