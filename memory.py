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
    cursor = conn.execute(
        "INSERT INTO research (goal, report, created_at) VALUES (?, ?, ?)",
        (goal, report, datetime.now().strftime("%Y-%m-%d %H:%M")),
    )
    research_id = cursor.lastrowid
    conn.commit()
    conn.close()
    return research_id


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


# ---------- Watch list (weekly re-checks) ----------

def setup_watch():
    conn = sqlite3.connect(DB_FILE)
    conn.execute(
        "CREATE TABLE IF NOT EXISTS watch ("
        "id INTEGER PRIMARY KEY AUTOINCREMENT, "
        "goal TEXT UNIQUE, last_checked TEXT)"
    )
    conn.commit()
    conn.close()


def add_watch(goal):
    setup_watch()
    conn = sqlite3.connect(DB_FILE)
    conn.execute(
        "INSERT OR IGNORE INTO watch (goal, last_checked) VALUES (?, ?)",
        (goal, datetime.now().strftime("%Y-%m-%d %H:%M")),
    )
    conn.commit()
    conn.close()


def list_watches():
    setup_watch()
    conn = sqlite3.connect(DB_FILE)
    rows = conn.execute("SELECT id, goal, last_checked FROM watch").fetchall()
    conn.close()
    return rows


def mark_checked(watch_id):
    conn = sqlite3.connect(DB_FILE)
    conn.execute(
        "UPDATE watch SET last_checked = ? WHERE id = ?",
        (datetime.now().strftime("%Y-%m-%d %H:%M"), watch_id),
    )
    conn.commit()
    conn.close()


# ---------- What changed (weekly updates) ----------

def latest_report_for(goal):
    setup()
    conn = sqlite3.connect(DB_FILE)
    row = conn.execute("SELECT report FROM research WHERE goal = ? ORDER BY id DESC LIMIT 1",
                       (goal,)).fetchone()
    conn.close()
    return row[0] if row else ""


def setup_changes():
    conn = sqlite3.connect(DB_FILE)
    conn.execute("CREATE TABLE IF NOT EXISTS changes ("
                 "id INTEGER PRIMARY KEY AUTOINCREMENT, goal TEXT, summary TEXT, created_at TEXT)")
    conn.commit()
    conn.close()


def add_change(goal, summary):
    setup_changes()
    conn = sqlite3.connect(DB_FILE)
    conn.execute("INSERT INTO changes (goal, summary, created_at) VALUES (?, ?, ?)",
                 (goal, summary, datetime.now().strftime("%Y-%m-%d %H:%M")))
    conn.commit()
    conn.close()


def list_changes(limit=5):
    setup_changes()
    conn = sqlite3.connect(DB_FILE)
    rows = conn.execute("SELECT goal, summary, created_at FROM changes ORDER BY id DESC LIMIT ?",
                        (limit,)).fetchall()
    conn.close()
    return rows


if __name__ == "__main__":
    print("AMOUR's past research:")
    for rid, goal, when in list_research():
        print(f"{rid}. {goal}  ({when})")
    choice = input("\nType a number to read that report (or press Enter to quit): ")
    if choice.strip():
        print("\n" + get_report(int(choice)))
