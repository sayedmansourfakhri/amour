# prices.py - find prices in reports and keep them over time, so AMOUR can chart them.
# Uses simple patterns (regular expressions), so it costs ZERO Gemini calls.
import re
import sqlite3
import statistics
from datetime import datetime

import memory

PRICE = re.compile(
    r"(?P<cur>Rs\.?|PKR|USD|US\$|\$)\s?(?P<amount>\d[\d,]*(?:\.\d+)?)\s?(?P<unit>k|K|lakh|million)?"
    r"|(?P<amount2>\d[\d,]*(?:\.\d+)?)\s?(?P<unit2>k|K|lakh|million)?\s?(?P<cur2>PKR|rupees|USD|dollars)",
    re.IGNORECASE)
CURRENCY = {"rs": "PKR", "rs.": "PKR", "pkr": "PKR", "rupees": "PKR",
            "usd": "USD", "us$": "USD", "$": "USD", "dollars": "USD"}
MULTIPLIER = {"k": 1_000, "lakh": 100_000, "million": 1_000_000}


def find_prices(report):
    body = report.split("Sources:")[0]
    found = []
    for line in body.splitlines():
        for m in PRICE.finditer(line):
            cur = (m.group("cur") or m.group("cur2")).lower()
            amount = float((m.group("amount") or m.group("amount2")).replace(",", ""))
            amount *= MULTIPLIER.get((m.group("unit") or m.group("unit2") or "").lower(), 1)
            item = re.sub(r"\[[\d,\s]+\]|\*\*", "", line[max(0, m.start() - 60):m.start()])
            item = re.split(r"[.;]\s", item)[-1].strip(" :-*•")
            found.append({"item": item[-60:] or "price", "amount": amount, "currency": CURRENCY[cur]})
    return found


def setup():
    conn = sqlite3.connect(memory.DB_FILE)
    conn.execute("CREATE TABLE IF NOT EXISTS prices (id INTEGER PRIMARY KEY AUTOINCREMENT, "
                 "research_id INTEGER, goal TEXT, item TEXT, amount REAL, currency TEXT, found_at TEXT)")
    conn.commit()
    conn.close()


def record_prices(research_id, goal, report, when=None):
    setup()
    when = when or datetime.now().strftime("%Y-%m-%d %H:%M")
    rows = [(research_id, goal, p["item"], p["amount"], p["currency"], when) for p in find_prices(report)]
    conn = sqlite3.connect(memory.DB_FILE)
    conn.execute("DELETE FROM prices WHERE research_id = ?", (research_id,))
    conn.executemany("INSERT INTO prices (research_id, goal, item, amount, currency, found_at) "
                     "VALUES (?, ?, ?, ?, ?, ?)", rows)
    conn.commit()
    conn.close()
    return len(rows)


def goals_with_prices():
    setup()
    conn = sqlite3.connect(memory.DB_FILE)
    rows = conn.execute("SELECT DISTINCT goal FROM prices ORDER BY goal").fetchall()
    conn.close()
    return [r[0] for r in rows]


def price_history(goal, currency="PKR"):
    """One row per research run: date, lowest, typical (median) and highest price."""
    setup()
    conn = sqlite3.connect(memory.DB_FILE)
    rows = conn.execute("SELECT found_at, amount FROM prices WHERE goal = ? AND currency = ? "
                        "ORDER BY found_at", (goal, currency)).fetchall()
    conn.close()
    by_date = {}
    for when, amount in rows:
        by_date.setdefault(when, []).append(amount)
    return [{"date": d, "lowest": min(a), "typical": statistics.median(a), "highest": max(a)}
            for d, a in by_date.items()]


def latest_prices(goal):
    setup()
    conn = sqlite3.connect(memory.DB_FILE)
    rows = conn.execute("SELECT item, amount, currency, found_at FROM prices WHERE goal = ? AND "
                        "found_at = (SELECT MAX(found_at) FROM prices WHERE goal = ?)",
                        (goal, goal)).fetchall()
    conn.close()
    return rows


if __name__ == "__main__":
    # One-time: scan all old reports for prices
    conn = sqlite3.connect(memory.DB_FILE)
    rows = conn.execute("SELECT id, goal, report, created_at FROM research WHERE goal != ''").fetchall()
    conn.close()
    total = sum(record_prices(rid, goal, report, when) for rid, goal, report, when in rows)
    print(f"Found {total} prices in {len(rows)} old reports.")
