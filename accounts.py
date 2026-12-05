"""accounts.py - people, guests and who owns which report, for the AMOUR web app.

Everything lives in the same SQLite file as the rest of AMOUR (memory.DB_FILE).
Passwords are stored as scrypt hashes; session tokens are stored only as SHA-256 hashes.
"""
import hashlib
import hmac
import os
import re
import secrets
import sqlite3
from datetime import datetime, date

import memory

EMAIL = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")

# Daily limits. Change them with environment variables on Render.
LIMITS = {
    "guest": {"research": int(os.getenv("GUEST_DAILY_RESEARCH", 2)), "chat": int(os.getenv("GUEST_DAILY_CHAT", 5))},
    "user": {"research": int(os.getenv("USER_DAILY_RESEARCH", 10)), "chat": int(os.getenv("USER_DAILY_CHAT", 40))},
}
ADMIN_EMAILS = {e.strip().lower() for e in os.getenv("ADMIN_EMAILS", "").split(",") if e.strip()}


def db():
    conn = sqlite3.connect(memory.DB_FILE)
    conn.row_factory = sqlite3.Row
    return conn


def setup():
    memory.setup()
    with db() as c:
        c.executescript("""
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT, name TEXT, email TEXT UNIQUE, pw_hash TEXT, salt TEXT,
            default_mode TEXT DEFAULT 'single', default_lang TEXT DEFAULT 'en', created_at TEXT);
        CREATE TABLE IF NOT EXISTS sessions (token_hash TEXT PRIMARY KEY, user_id INTEGER, created_at TEXT);
        CREATE TABLE IF NOT EXISTS owners (
            research_id INTEGER PRIMARY KEY, owner TEXT, mode TEXT, starred INTEGER DEFAULT 0,
            share_token TEXT UNIQUE, seconds INTEGER, confidence INTEGER, sources INTEGER);
        CREATE TABLE IF NOT EXISTS usage (actor TEXT, day TEXT, kind TEXT, n INTEGER, PRIMARY KEY (actor, day, kind));
        CREATE TABLE IF NOT EXISTS watch_owner (goal TEXT, owner TEXT, PRIMARY KEY (goal, owner));
        CREATE TABLE IF NOT EXISTS prices (id INTEGER PRIMARY KEY AUTOINCREMENT, research_id INTEGER, goal TEXT,
            item TEXT, amount REAL, currency TEXT, found_at TEXT);
        """)
    memory.setup_watch()
    memory.setup_changes()


def now():
    return datetime.now().strftime("%Y-%m-%d %H:%M")


# ---------------- passwords and sessions ----------------

def _hash(password, salt):
    return hashlib.scrypt(password.encode(), salt=bytes.fromhex(salt), n=2 ** 14, r=8, p=1, dklen=32).hex()


def create_user(name, email, password):
    name, email = name.strip()[:60], email.strip().lower()
    if not name:
        raise ValueError("Enter your name.")
    if not EMAIL.match(email):
        raise ValueError("Enter a valid email address.")
    if len(password) < 8:
        raise ValueError("Use at least 8 characters for your password.")
    salt = secrets.token_hex(16)
    try:
        with db() as c:
            cur = c.execute("INSERT INTO users (name, email, pw_hash, salt, created_at) VALUES (?, ?, ?, ?, ?)",
                            (name, email, _hash(password, salt), salt, now()))
            return cur.lastrowid
    except sqlite3.IntegrityError:
        raise ValueError("An account with this email already exists. Sign in instead.")


def check_login(email, password):
    with db() as c:
        row = c.execute("SELECT * FROM users WHERE email = ?", (email.strip().lower(),)).fetchone()
    if row and hmac.compare_digest(row["pw_hash"], _hash(password, row["salt"])):
        return row["id"]
    return None


def new_session(user_id):
    token = secrets.token_urlsafe(32)
    with db() as c:
        c.execute("INSERT INTO sessions VALUES (?, ?, ?)", (hashlib.sha256(token.encode()).hexdigest(), user_id, now()))
    return token


def end_session(token):
    with db() as c:
        c.execute("DELETE FROM sessions WHERE token_hash = ?", (hashlib.sha256((token or "").encode()).hexdigest(),))


def user_for_token(token):
    if not token:
        return None
    with db() as c:
        row = c.execute("SELECT u.* FROM sessions s JOIN users u ON u.id = s.user_id WHERE s.token_hash = ?",
                        (hashlib.sha256(token.encode()).hexdigest(),)).fetchone()
    return dict(row) if row else None


def public_user(u):
    return {"id": u["id"], "name": u["name"], "email": u["email"], "default_mode": u["default_mode"],
            "default_lang": u["default_lang"], "created_at": u["created_at"], "admin": is_admin(u)}


def is_admin(u):
    return bool(u) and u["email"] in ADMIN_EMAILS


def update_profile(user_id, name=None, default_mode=None, default_lang=None):
    with db() as c:
        if name is not None and name.strip():
            c.execute("UPDATE users SET name = ? WHERE id = ?", (name.strip()[:60], user_id))
        if default_mode in ("single", "team", "tools"):
            c.execute("UPDATE users SET default_mode = ? WHERE id = ?", (default_mode, user_id))
        if default_lang in ("en", "ur"):
            c.execute("UPDATE users SET default_lang = ? WHERE id = ?", (default_lang, user_id))


def change_password(user_id, old, new):
    with db() as c:
        row = c.execute("SELECT * FROM users WHERE id = ?", (user_id,)).fetchone()
    if not row or not hmac.compare_digest(row["pw_hash"], _hash(old, row["salt"])):
        raise ValueError("Your current password is not correct.")
    if len(new) < 8:
        raise ValueError("Use at least 8 characters for your new password.")
    salt = secrets.token_hex(16)
    with db() as c:
        c.execute("UPDATE users SET pw_hash = ?, salt = ? WHERE id = ?", (_hash(new, salt), salt, user_id))


# ---------------- ownership ----------------

def claim(research_id, owner, mode, seconds=None, confidence=None, sources=None):
    with db() as c:
        c.execute("INSERT OR REPLACE INTO owners (research_id, owner, mode, starred, seconds, confidence, sources) "
                  "VALUES (?, ?, ?, 0, ?, ?, ?)", (research_id, owner, mode, seconds, confidence, sources))


def transfer(old_owner, new_owner):
    """A guest who signs up or signs in keeps the reports they made as a guest."""
    with db() as c:
        c.execute("UPDATE owners SET owner = ? WHERE owner = ?", (new_owner, old_owner))
        c.execute("UPDATE OR IGNORE watch_owner SET owner = ? WHERE owner = ?", (new_owner, old_owner))


def owned_ids(owner, local_all=False):
    with db() as c:
        if local_all:   # on your own PC you see everything, including reports made before accounts existed
            return [r[0] for r in c.execute("SELECT id FROM research")]
        return [r[0] for r in c.execute("SELECT research_id FROM owners WHERE owner = ?", (owner,))]


def library(ids):
    if not ids:
        return []
    marks = ",".join("?" * len(ids))
    with db() as c:
        rows = c.execute(f"SELECT r.id, r.goal, r.created_at, o.mode, o.starred, o.share_token, o.seconds, "
                         f"o.confidence, o.sources FROM research r LEFT JOIN owners o ON o.research_id = r.id "
                         f"WHERE r.id IN ({marks}) ORDER BY r.id DESC", ids).fetchall()
    return [dict(r) for r in rows]


def meta(research_id):
    with db() as c:
        row = c.execute("SELECT * FROM owners WHERE research_id = ?", (research_id,)).fetchone()
    return dict(row) if row else {}


def set_star(research_id, starred):
    with db() as c:
        c.execute("INSERT OR IGNORE INTO owners (research_id) VALUES (?)", (research_id,))
        c.execute("UPDATE owners SET starred = ? WHERE research_id = ?", (1 if starred else 0, research_id))


def share(research_id, on):
    token = secrets.token_urlsafe(10) if on else None
    with db() as c:
        c.execute("INSERT OR IGNORE INTO owners (research_id) VALUES (?)", (research_id,))
        c.execute("UPDATE owners SET share_token = ? WHERE research_id = ?", (token, research_id))
    return token


def shared(token):
    with db() as c:
        row = c.execute("SELECT r.id, r.goal, r.report, r.created_at, o.mode FROM owners o JOIN research r "
                        "ON r.id = o.research_id WHERE o.share_token = ?", (token,)).fetchone()
    return dict(row) if row else None


def delete_report(research_id):
    with db() as c:
        c.execute("DELETE FROM research WHERE id = ?", (research_id,))
        c.execute("DELETE FROM owners WHERE research_id = ?", (research_id,))
        c.execute("DELETE FROM prices WHERE research_id = ?", (research_id,))
    try:
        import semantic
        semantic.get_collection().delete(ids=[str(research_id)])
        semantic.get_chunks().delete(where={"research_id": research_id})
    except Exception:
        pass


def delete_account(user_id):
    owner = f"user:{user_id}"
    for rid in owned_ids(owner):
        delete_report(rid)
    with db() as c:
        c.execute("DELETE FROM watch_owner WHERE owner = ?", (owner,))
        c.execute("DELETE FROM sessions WHERE user_id = ?", (user_id,))
        c.execute("DELETE FROM users WHERE id = ?", (user_id,))


# ---------------- watchlist ----------------

def add_watch_owner(goal, owner):
    with db() as c:
        c.execute("INSERT OR IGNORE INTO watch_owner VALUES (?, ?)", (goal, owner))


def watched_goals(owner, local_all=False):
    with db() as c:
        if local_all:
            return {r[0] for r in c.execute("SELECT goal FROM watch")}
        return {r[0] for r in c.execute("SELECT goal FROM watch_owner WHERE owner = ?", (owner,))}


def remove_watch(goal, owner):
    with db() as c:
        c.execute("DELETE FROM watch_owner WHERE goal = ? AND owner = ?", (goal, owner))
        if not c.execute("SELECT 1 FROM watch_owner WHERE goal = ?", (goal,)).fetchone():
            c.execute("DELETE FROM watch WHERE goal = ?", (goal,))


# ---------------- daily usage limits ----------------

def used(actor, kind):
    with db() as c:
        row = c.execute("SELECT n FROM usage WHERE actor = ? AND day = ? AND kind = ?",
                        (actor, date.today().isoformat(), kind)).fetchone()
    return row[0] if row else 0


def spend(actors, kind):
    with db() as c:
        for a in actors:
            c.execute("INSERT INTO usage VALUES (?, ?, ?, 1) ON CONFLICT(actor, day, kind) DO UPDATE SET n = n + 1",
                      (a, date.today().isoformat(), kind))


# ---------------- prices for one person's reports ----------------

def price_topics(ids):
    if not ids:
        return []
    marks = ",".join("?" * len(ids))
    with db() as c:
        return [r[0] for r in c.execute(f"SELECT DISTINCT goal FROM prices WHERE research_id IN ({marks}) ORDER BY goal", ids)]


def price_history(ids, goal, currency):
    if not ids:
        return [], []
    marks = ",".join("?" * len(ids))
    with db() as c:
        rows = c.execute(f"SELECT found_at, amount FROM prices WHERE goal = ? AND currency = ? AND research_id IN ({marks}) "
                         f"ORDER BY found_at", [goal, currency, *ids]).fetchall()
        latest = c.execute(f"SELECT item, amount, currency, found_at FROM prices WHERE goal = ? AND research_id IN ({marks}) "
                           f"AND found_at = (SELECT MAX(found_at) FROM prices WHERE goal = ? AND research_id IN ({marks}))",
                           [goal, *ids, goal, *ids]).fetchall()
    by_date = {}
    for when, amount in rows:
        by_date.setdefault(when, []).append(amount)
    import statistics
    history = [{"date": d, "lowest": min(a), "typical": statistics.median(a), "highest": max(a)} for d, a in by_date.items()]
    return history, [{"item": i, "amount": a, "currency": cur, "found": f} for i, a, cur, f in latest]
