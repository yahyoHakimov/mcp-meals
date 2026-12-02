"""A tiny MCP server: a meal log.

An MCP server exposes three kinds of things to an AI client:

  tools      functions the MODEL decides to call        (like Fitora's ai/tools.py)
  resources  read-only data the APP attaches by URI      (like opening a file)
  prompts    reusable prompt templates the USER picks    (like a slash command)

Run it directly only for debugging; normally a client starts it as a
subprocess and talks to it over stdin/stdout (the "stdio" transport).
That is why this file never print()s: stdout belongs to the protocol.
"""

import sqlite3
from datetime import date
from pathlib import Path
from typing import TypedDict

from mcp.server.mcpserver import MCPServer

DB_PATH = Path(__file__).parent / "meals.db"
DAILY_TARGET_KCAL = 2200

mcp = MCPServer(
    "meals",
    instructions="Log meals and answer questions about what the user ate.",
)


def db() -> sqlite3.Connection:
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    conn.execute(
        """CREATE TABLE IF NOT EXISTS meals (
               id INTEGER PRIMARY KEY,
               day TEXT NOT NULL,
               name TEXT NOT NULL,
               kcal INTEGER NOT NULL,
               protein_g REAL NOT NULL DEFAULT 0
           )"""
    )
    return conn


# --- Tools -----------------------------------------------------------------
# The function name, type hints, and docstring become the tool's JSON schema.
# The model reads the docstring to decide WHEN to call the tool, so write it
# for the model, not for a developer.


@mcp.tool()
def add_meal(name: str, kcal: int, protein_g: float = 0, day: str | None = None) -> str:
    """Log a meal the user ate. `day` is YYYY-MM-DD and defaults to today."""
    day = day or date.today().isoformat()
    with db() as conn:
        conn.execute(
            "INSERT INTO meals (day, name, kcal, protein_g) VALUES (?, ?, ?, ?)",
            (day, name, kcal, protein_g),
        )
    return f"Logged {name} ({kcal} kcal) for {day}."


@mcp.tool()
def get_meals(day: str | None = None) -> list[dict]:
    """List the meals logged on a day (YYYY-MM-DD, default today)."""
    day = day or date.today().isoformat()
    with db() as conn:
        rows = conn.execute(
            "SELECT name, kcal, protein_g FROM meals WHERE day = ? ORDER BY id", (day,)
        ).fetchall()
    return [dict(r) for r in rows]


class Totals(TypedDict):
    day: str
    kcal: int
    protein_g: float
    target_kcal: int
    remaining_kcal: int


# A typed return value (TypedDict or Pydantic model) gives the tool an OUTPUT
# schema too, so the client receives real JSON ("structured content") and not
# just text. A bare `dict` would be sent as a text blob.
@mcp.tool()
def daily_totals(day: str | None = None) -> Totals:
    """Total calories and protein for a day, compared with the daily calorie target.

    Call this instead of adding numbers yourself.
    """
    day = day or date.today().isoformat()
    with db() as conn:
        row = conn.execute(
            "SELECT COALESCE(SUM(kcal), 0) AS kcal, COALESCE(SUM(protein_g), 0) AS protein_g "
            "FROM meals WHERE day = ?",
            (day,),
        ).fetchone()
    return {
        "day": day,
        "kcal": row["kcal"],
        "protein_g": row["protein_g"],
        "target_kcal": DAILY_TARGET_KCAL,
        "remaining_kcal": DAILY_TARGET_KCAL - row["kcal"],
    }


# --- Resources -------------------------------------------------------------
# Data addressed by a URI. The client application reads these and puts them
# in the context; the model does not "call" them.


@mcp.resource("meals://targets")
def targets() -> str:
    """The user's daily nutrition targets."""
    return f"Daily calorie target: {DAILY_TARGET_KCAL} kcal"


@mcp.resource("meals://log/{day}")
def meal_log(day: str) -> str:
    """Plain-text meal log for one day (YYYY-MM-DD). A URI template: {day} is a parameter."""
    meals = get_meals(day)
    if not meals:
        return f"No meals logged on {day}."
    return "\n".join(f"- {m['name']}: {m['kcal']} kcal, {m['protein_g']} g protein" for m in meals)


# --- Prompts ---------------------------------------------------------------
# A named, parameterised prompt the user can pick in the client UI.


@mcp.prompt()
def review_day(day: str) -> str:
    """Ask the assistant to review one day of eating."""
    return (
        f"Review what I ate on {day}. Use the daily_totals and get_meals tools, "
        "tell me whether I hit my calorie target, and suggest one improvement."
    )


if __name__ == "__main__":
    mcp.run()  # stdio transport by default
