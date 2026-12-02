# PRD — WhatsApp Assistant Bots (Personal + Family)

| | |
|---|---|
| Owner | Ega Guntara |
| Status | Requirements agreed — ready for M0 |
| Last updated | 2026-12-02 |
| Plan doc (with timeline) | https://claude.ai/artifact/SwecmHxCJkBfm1Ssnr9EeW |

---

## 1. Summary

Two WhatsApp bots, built from **one shared Python codebase**, running 24/7 on a Raspberry Pi with no manual steps once deployed:

1. **Personal assistant bot**: Ega's own cash flow, budgets, habits, daily scheduled messages, and a monthly Excel report.
2. **Family bot**: lives in the existing family WhatsApp group (Ega + his wife). It tracks household cash flow and budgets, and suggests where to save when a category goes over budget.

Development order: **build the personal bot → test it for one full money cycle → build the family bot** (reusing the personal bot's modules).

## 2. Goals

- G1: Make it effortless to log money through WhatsApp, an app already used every day.
- G2: Know at any time where the money stands in the current **payday period (25th → 24th)**.
- G3: Get warned early when a category is going over budget, with concrete saving suggestions.
- G4: Receive a complete Excel report automatically on the **24th of every month**.
- G5: Get reminded of daily routines at fixed times (e.g. *"jangan lupa absen"* 10:00 Mon–Fri).
- G6: Everything runs automatically: start on boot, recover from crashes and power cuts, back up data, and alert when something is wrong.
- G7: Later, a "mini AI that learns": suggestions based on money-management methods and on our own spending history.

## 3. Non-goals (for now)

- Official WhatsApp Cloud API (possible fallback later, see Risks).
- Multiple balances or accounts (cash / bank / e-wallet). **One balance only.**
- Bank or e-wallet integration, receipt photo reading, voice notes.
- Google Calendar integration.
- A web dashboard or mobile app.
- AI / LLM features in phase 1 (rule-based first).

## 4. Users

| User | Bot | Notes |
|---|---|---|
| Ega | Personal bot | Only user of the personal bot |
| Ega + wife | Family bot | Household money is held by his wife. Both log entries in the family group |

Personal and household money are **completely separate**: separate WhatsApp numbers, separate databases. Nothing from the personal bot ever appears in the family group.

## 5. Key concepts

- **Period:** the money period runs from the **25th to the 24th** of the next month (payday cycle). "This period", budgets and the monthly report all use this period, not the calendar month.
  - For a date `d`: if `d.day >= 25`, the period starts on the 25th of `d`'s month; otherwise it starts on the 25th of the previous month. It ends on the 24th.
- **Category:** a group of income or expenses, e.g. *makan*, *kendaraan*, *rumah*. Created by the user.
- **Habit:** a known, named expense or income type, e.g. *pajak mobil*, *bensin*, *gaji*. It belongs to a category and optionally has a usual amount and a frequency (monthly / yearly). Created by the user.
- **Budget:** a limit per category per period.
- **Schedule:** a message the bot sends on its own at a fixed time on chosen days.
- **Form:** the setup flow. The user sends a keyword, the bot replies with a form, and the user fills it in and sends it back.

**The bot starts empty.** Categories, habits, budgets and schedules are all entered by the user through chat.

## 6. Functional requirements — Personal bot (Phase 1)

### 6.1 Access
- FR-1: The bot only responds to the owner's number(s) from config. Messages from anyone else are ignored and logged.
- FR-2: The owner check must handle WhatsApp's hidden "LID" IDs: check `Sender`, `SenderAlt` and `Chat`.

### 6.2 Forms (shared engine)
- FR-3: A keyword starts a form. The bot replies with a template of `Field: ` lines.
- FR-4: The user replies with the filled form. The bot parses it, then either confirms what was saved or lists the missing or invalid fields.
- FR-5: Any form can be cancelled with `batal`. An unfinished form expires after a timeout (default 10 minutes).
- FR-6: The engine is generic, so new forms can be added without new parsing code. It is reused by the family bot.

Example:
```
You: jadwal baru
Bot: Jadwal baru — isi lalu kirim balik:
     Pesan:
     Jam:
     Hari: (setiap hari / senin-jumat / senin,rabu,...)
You: Pesan: jangan lupa absen
     Jam: 10:00
     Hari: senin-jumat
Bot: ✅ Jadwal #1 disimpan: "jangan lupa absen", 10:00, Senin–Jumat
```

### 6.3 Categories and habits
- FR-7: `kategori baru` / `kategori list` / `kategori hapus <id>`.
- FR-8: `habit baru` / `habit list` / `habit hapus <id>`. Fields: name (required), category (required), usual amount (optional), frequency (optional: bulanan / tahunan).
- FR-9: When a logged expense matches no habit (e.g. `pajak mobil 3,5jt`), the bot logs it as uncategorised (or asks for a category) and offers to save it as a new habit.

### 6.4 Cash flow
- FR-10: Log expenses and income. The default input is `[+|-]amount description [#category]`. A number with no sign is an expense; `+` is income.
- FR-11: Amount formats: `25000`, `25.000`, `25rb`, `25k`, `1.5jt`, `1,5jt`, `2juta`. With a unit, `.` or `,` is a decimal point. Without a unit, they are thousand separators. Currency is IDR, shown as `Rp25.000`.
- FR-12: The description is matched to a habit, and through it to a category.
- FR-13: Commands: `saldo` (balance), `periode ini` (current period summary), `hari ini`, `list` (last 10), `undo` (delete last entry), `help`.
- FR-14: Every reply to a logged entry shows what was saved (amount, category) and the new balance.
- FR-15: The final input format is settled during development and testing (open question).

### 6.5 Daily scheduled messages
- FR-16: `jadwal baru` form with fields: message, time (HH:MM), days (`setiap hari`, `senin-jumat`, or a list of days).
- FR-17: `jadwal list` / `jadwal hapus <id>`.
- FR-18: Messages are sent at the exact time on the chosen days. Schedules survive restarts and reboots (stored in the DB).

### 6.6 Budgets and suggestions (rule-based)
- FR-19: `budget baru` form: category and amount per period. `budget list` / `budget hapus`.
- FR-20: Warnings when a category reaches 80% and 100% of its budget, sent right after the entry that crosses the line.
- FR-21: Rule-based suggestions:
  - a pace forecast ("at this pace, *makan* ends the period Rp300.000 over")
  - the biggest over-budget categories
  - a check against a known method such as **50/30/20** (needs / wants / savings; each category is tagged as needs, wants or savings)

### 6.7 Monthly Excel report
- FR-22: Sent automatically to WhatsApp on the **24th at 23:00** (configurable), covering the period 25th → 24th.
- FR-23: Contents:
  - all transactions
  - a summary per category
  - budget vs actual
  - a **remarks** section listing the over-budget categories and how to save
- FR-24: The `laporan` command sends the current period's report on demand.
- FR-25: Totals in the Excel file must match the bot's summary exactly.

### 6.8 Language
- FR-26: The bot understands Indonesian and English commands. Replies are in Indonesian by default.

## 7. Functional requirements — Family bot (Phase 3)

- FR-30: A second WhatsApp number, added to the **existing** family group.
- FR-31: Only Ega and his wife can use it, and every entry records who logged it.
- FR-32: **Trigger rule:** the group also carries normal chat, so the bot only treats clearly marked messages as commands or transactions (e.g. a starting keyword or a message starting with an amount). The exact rule is decided in F3.
- FR-33: Household categories, habits, budgets, suggestions, schedules and the monthly report, all reused from phase 1 and sent to the group.
- FR-34: Separate database and session from the personal bot.

## 8. Later (not scheduled): "mini AI that learns"
- Average spending per category; alerts on unusual spending.
- Budgets that adjust to real spending.
- Optionally an AI model (e.g. Claude API) for free-form sentences ("tadi isi bensin 30 ribu sama beli galon") and written advice.

## 9. Non-functional requirements

- NFR-1 **Availability:** runs 24/7 on the Raspberry Pi as a systemd service; starts on boot and restarts on crash.
- NFR-2 **Recovery:** survives reboot and power cut. A UPS or SSD boot is recommended against SD card corruption.
- NFR-3 **Monitoring:** an ntfy alert when the bot is down or logged out of WhatsApp.
- NFR-4 **Backup:** daily SQLite backup (`.backup`), kept for 30 days.
- NFR-5 **Time:** all dates use timezone **Asia/Jakarta** from config, never the machine's default.
- NFR-6 **Privacy:** financial data and the WhatsApp session file never leave the Pi or laptop and are never committed to git.
- NFR-7 **Testability:** business logic is separate from the WhatsApp layer, so it can be tested offline with pytest. Every milestone has explicit pass criteria.
- NFR-8 **Reuse:** one codebase; each bot is a config file (number/session, allowed users or group, DB path, schedules).

## 10. Architecture and tech stack

| Layer | Choice |
|---|---|
| Language | Python 3.12 on laptop and Pi (the Pi follows the laptop; on the Pi it is installed with `uv`). Pi 4, SSD boot, Raspberry Pi OS Lite 64-bit |
| WhatsApp | **neonize 0.12.4** (Python binding of whatsmeow, unofficial, multi-device). Tested API notes are in CLAUDE.md |
| Storage | SQLite, one DB file per bot |
| Scheduling | APScheduler, with jobs persisted in the DB |
| Excel | openpyxl |
| Tests | pytest |
| Runtime | systemd service on the Pi; ntfy for alerts; cron for backup |
| Dev workflow | Develop on the **laptop** → private GitHub repo → `git pull` on the Pi → restart the service |

Proposed layout:
```
personal-assistant/
├── CLAUDE.md, PRD.md, README.md
├── requirements.txt, .gitignore, .env.example
├── assistant/
│   ├── __main__.py     # python -m assistant --config personal.env
│   ├── config.py       # loads .env per bot
│   ├── wa.py           # neonize layer: connect, owner check, send/reply, files
│   ├── forms.py        # generic form engine
│   ├── db.py           # schema + migrations
│   ├── cashflow.py     # parsing, logging, period math, summaries
│   ├── habits.py       # categories + habits
│   ├── schedules.py    # daily scheduled messages
│   ├── budgets.py      # budgets + rule-based suggestions
│   └── report.py       # Excel report
├── tests/
├── deploy/             # wa-personal.service, deploy.sh, backup.sh
└── prototype/          # tested prototype from the planning session (reference only)
```

Data model (draft):
- `categories(id, name, kind[needs|wants|savings|income], created_at)`
- `habits(id, name UNIQUE, category_id, usual_amount NULL, frequency NULL, created_at)`
- `tx(id, amount INTEGER signed, category_id NULL, habit_id NULL, note, logged_by, created_at)`
- `budgets(id, category_id, amount)`, a standing amount per period
- `schedules(id, message, time 'HH:MM', days, active, created_at)`

## 11. Dev → deploy workflow

1. Develop and run on the laptop. During phase 1 the bot runs **only** on the laptop.
2. **Only one running bot per WhatsApp number.** Laptop and Pi are separate linked devices; if both run, every message gets two replies.
3. Each machine is linked separately by QR. Never copy `*-session.db` between machines.
4. `.gitignore`: `.venv/`, `*.db`, `backup/`, `.env`, `*.env` (except `.env.example`).
5. Pinned `requirements.txt`, same Python version on both machines.
6. Deploy: `git pull && pip install -r requirements.txt && sudo systemctl restart wa-personal`.
7. After go-live (17 Dec), test changes on the laptop with a **second spare number**, or stop the Pi's bot first.

## 12. Milestones and estimates (3 h/day, starting 28 Nov 2026)

### Phase 1 — Personal bot (~58 h)

| # | Milestone | Hours | Dates | Done when |
|---|---|---|---|---|
| M0 | Laptop + Pi setup, spare number #1, git repo | 4 | 28 Nov | Both machines ready, repo created, number on WhatsApp |
| M1 | WhatsApp connection, owner-only (laptop) | 3 | 29 Nov | Replies only to Ega; reconnects without a QR |
| M2 | Form engine + categories and habits | 9 | 30 Nov–2 Dec | Create/list/delete by chat; offline tests pass |
| M3 | Cash flow core (25th → 24th) | 6 | 3–4 Dec | All commands pass offline and WhatsApp tests, incl. the 24th/25th boundary |
| M4 | Daily scheduled messages | 6 | 5–6 Dec | Arrive on time on the right days, incl. after a restart |
| M5 | Budgets + rule-based suggestions | 9 | 7–9 Dec | Over budget → warning + concrete suggestion |
| M6 | Excel report on the 24th | 9 | 10–12 Dec | Arrives on schedule; totals match |
| M7 | Deploy to Pi + fully automatic | 6 | 13–14 Dec | Runs on Pi; survives crash, reboot and power cut; ntfy alerts |
| — | Buffer | 6 | 15–16 Dec | |

### Phase 2 — Test (17 Dec – 24 Jan 2027, ~12 h of fixes)
- 17 Dec go-live: clear test data, enter real categories, habits, budgets and schedules.
- Log every real transaction; keep a bug list; settle the input format.
- 24 Dec: first real report (partial period). 24 Jan: **full-cycle report = exit gate.**

### Phase 3 — Family bot (25 Jan – 3 Feb 2027, ~30 h; live 4 Feb)
| # | Step | Hours |
|---|---|---|
| F1 | Spare number #2, add to family group, group mode | 3 |
| F2 | Who-logged tracking; only Ega + wife allowed | 3 |
| F3 | Group trigger rule; tune parsing to how his wife writes | 6 |
| F4 | Set up household categories, habits, budgets with his wife | 3 |
| F5 | Household suggestions and warnings | 6 |
| F6 | Report to group; family schedules | 3 |
| F7 | Second systemd service, backup, alert | 3 |
| — | Buffer | 3 |

## 13. Risks

| Risk | Mitigation |
|---|---|
| WhatsApp bans the number (unofficial library) | Spare numbers only, low volume, reply only to known users; Cloud API as a fallback |
| Power cut corrupts the SD card | UPS or SSD boot; daily backup kept off the SD card |
| Spare phone offline too long → linked devices logged out | Keep the phone online; ntfy alert on logout |
| Group trigger misreads normal chat | Strict trigger, confirm every entry, `undo` |
| Bot runs on laptop and Pi at once → double replies | One running bot per number (§11) |
| Form engine takes longer than planned | Buffer days |

## 14. Open questions

1. Final input format for transactions (decided during M3 and phase 2).
2. Family group trigger rule (decided in F3).
3. Which categories count as needs / wants / savings for 50/30/20 (set when categories are created).
4. Entries logged on the 24th after the 23:00 report: the period still includes them. Resend the report on request with `laporan`, or send it at 23:59?
5. ~~Laptop OS~~ Answered 2 Dec: Windows 10.
