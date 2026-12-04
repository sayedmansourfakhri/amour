import sqlite3
from datetime import datetime

DB_FILE = "amour.db"


def setup():
    conn = sqlite3.connect(DB_FILE)
    conn.execute(
        "CREATE TABLE IF NOT EXISTS research ("
        "id INTEGER PRIMARY KEY AUTOINCREMENT, "
        "goal TEXT, report TEXT, created_at TEXT)"
    )
    conn.commit()
    conn.close()


def save_research(goal, report):
    setup()
    conn = sqlite3.connect(DB_FILE)
    conn.execute(
        "INSERT INTO research (goal, report, created_at) VALUES (?, ?, ?)",
        (goal, report, datetime.now().strftime("%Y-%m-%d %H:%M")),
    )
    conn.commit()
    conn.close()


def list_research():
    setup()
    conn = sqlite3.connect(DB_FILE)
    rows = conn.execute(
        "SELECT id, goal, created_at FROM research ORDER BY id DESC"
    ).fetchall()
    conn.close()
    return rows


def get_report(research_id):
    setup()
    conn = sqlite3.connect(DB_FILE)
    row = conn.execute(
        "SELECT report FROM research WHERE id = ?", (research_id,)
    ).fetchone()
    conn.close()
    return row[0] if row else "No research with that number."


if __name__ == "__main__":
    print("AMOUR's past research:")
    for rid, goal, when in list_research():
        print(f"{rid}. {goal}  ({when})")
    choice = input("\nType a number to read that report (or press Enter to quit): ")
    if choice.strip():
        print("\n" + get_report(int(choice)))