# money.py - cash flow logic (no WhatsApp code here, so it can be tested alone)
import os
import re
import sqlite3
import threading

DB_PATH = os.environ.get("DB_PATH", "cashflow.db")

# WhatsApp events arrive on other threads, so allow that and guard with a lock
db = sqlite3.connect(DB_PATH, check_same_thread=False)
db.row_factory = sqlite3.Row
lock = threading.Lock()

db.execute("""
    CREATE TABLE IF NOT EXISTS tx (
        id         INTEGER PRIMARY KEY AUTOINCREMENT,
        amount     INTEGER NOT NULL,          -- positive = income, negative = expense
        category   TEXT    NOT NULL,
        note       TEXT,
        created_at TEXT    NOT NULL DEFAULT (datetime('now','localtime'))
    )
""")
db.commit()

UNITS = {"k": 1_000, "rb": 1_000, "ribu": 1_000, "jt": 1_000_000, "juta": 1_000_000}


def rp(n):
    """25000 -> 'Rp25.000', -25000 -> '-Rp25.000'"""
    sign = "-" if n < 0 else ""
    return f"{sign}Rp{abs(n):,}".replace(",", ".")


def parse_amount(s):
    """'25rb' '25k' '1.5jt' '1,5jt' '25.000' '25000' -> int, or None if not a number"""
    m = re.fullmatch(r"(\d+(?:[.,]\d+)*)(k|rb|ribu|jt|juta)?", s.lower())
    if not m:
        return None
    num, unit = m.groups()
    if unit:  # with a unit, . or , is a decimal point (1.5jt)
        return round(float(num.replace(",", ".")) * UNITS[unit])
    return int(num.replace(".", "").replace(",", ""))  # without: thousand separators


def balance():
    return db.execute("SELECT COALESCE(SUM(amount), 0) FROM tx").fetchone()[0]


def summary(where, label):
    r = db.execute(f"""SELECT
            COALESCE(SUM(CASE WHEN amount > 0 THEN amount END), 0) AS income,
            COALESCE(SUM(CASE WHEN amount < 0 THEN amount END), 0) AS expense,
            COUNT(*) AS n
        FROM tx WHERE {where}""").fetchone()
    cats = db.execute(f"""SELECT category, SUM(amount) AS total FROM tx
        WHERE {where} AND amount < 0
        GROUP BY category ORDER BY total ASC LIMIT 5""").fetchall()
    out = (f"*{label}* ({r['n']} entries)\n"
           f"In:  {rp(r['income'])}\n"
           f"Out: {rp(-r['expense'])}\n"
           f"Net: {rp(r['income'] + r['expense'])}")
    if cats:
        out += "\n\nTop spending:\n" + "\n".join(f"• {c['category']}: {rp(-c['total'])}" for c in cats)
    return out


HELP = """*Cash flow bot*
25rb kopi         → expense
-25rb makan #food → expense, category food
+5jt gaji         → income
saldo             → balance
today / month     → summary
list              → last 10 entries
undo              → delete last entry"""


def handle(text):
    """Takes the text you sent, returns the reply text."""
    with lock:
        return _handle(text.strip())


def _handle(t):
    cmd = t.lower()

    if cmd in ("help", "bantuan", "?"):
        return HELP

    if cmd in ("saldo", "balance"):
        return f"Balance: *{rp(balance())}*"

    if cmd in ("today", "hari ini"):
        return summary("date(created_at) = date('now','localtime')", "Today")

    if cmd in ("month", "bulan ini"):
        return summary("strftime('%Y-%m', created_at) = strftime('%Y-%m','now','localtime')", "This month")

    if cmd in ("list", "riwayat"):
        rows = db.execute("SELECT * FROM tx ORDER BY id DESC LIMIT 10").fetchall()
        if not rows:
            return "No entries yet."
        return "\n".join(
            f"#{r['id']} {r['created_at'][5:16]} {rp(r['amount'])} {r['category']}"
            + (f" - {r['note']}" if r['note'] else "")
            for r in rows)

    if cmd in ("undo", "batal"):
        last = db.execute("SELECT * FROM tx ORDER BY id DESC LIMIT 1").fetchone()
        if not last:
            return "Nothing to undo."
        db.execute("DELETE FROM tx WHERE id = ?", (last["id"],))
        db.commit()
        return f"Deleted #{last['id']}: {rp(last['amount'])} {last['category']}"

    # Transaction: [+|-]amount words... [#category]
    m = re.fullmatch(r"([+-]?)\s*(\S+)\s*(.*)", t, re.S)
    amount = parse_amount(m.group(2)) if m else None
    if not amount:
        return f'Didn\'t understand "{t}". Send *help* for examples.'

    sign, _, rest = m.groups()
    tag = re.search(r"#(\S+)", rest)
    rest = re.sub(r"#\S+", "", rest, count=1).strip()
    category = (tag.group(1) if tag else (rest.split()[0] if rest else "other")).lower()

    signed = amount if sign == "+" else -amount  # no sign = expense
    db.execute("INSERT INTO tx (amount, category, note) VALUES (?, ?, ?)",
               (signed, category, rest or None))
    db.commit()

    kind = "✅ In" if signed > 0 else "🧾 Out"
    return f"{kind} {rp(abs(signed))} ({category})\nBalance: {rp(balance())}"
