# CLAUDE.md — WhatsApp Assistant Bots

This file carries the context of the planning session on claude.ai (27 Nov 2026) into Claude Code.
**Read `PRD.md` first.** It holds the agreed requirements, milestones and estimates.

## Project in one paragraph
Two WhatsApp bots from one Python codebase, running 24/7 on a Raspberry Pi. The **personal bot** comes first: Ega's cash flow, habits, budgets, daily scheduled messages, and an Excel report on the 24th. It is tested for one full payday period (25th → 24th). Then comes the **family bot** in the existing family group with his wife. Development happens on the laptop, with deployment to the Pi via a private GitHub repo.

## Current status
- Requirements: **agreed** (PRD.md).
- Plan doc with timeline: https://claude.ai/artifact/SwecmHxCJkBfm1Ssnr9EeW. It still describes M0/M7 as Pi-first; PRD.md is newer: laptop dev + deploy to the Pi.
- Code: only a tested **prototype** in `prototype/` (see below). The real project structure has not been created yet.
- Repo: https://github.com/Guntara11/personal-assistant (private, branch `main`). LF line endings forced by `.gitattributes`.
- **M0 in progress** (started 2 Dec, ~4 days behind the PRD dates; re-plan dates after M0). Done: L1–L3 (laptop venv, Python 3.12.1, neonize imports; ignore rules), repo pushed. Open: Pi (P1–P4), spare number (N1). Pi plan: flash Lite 64-bit to SSD with Imager (key-only SSH), Python 3.12 via uv, venv made with that python + pip, read-only deploy key, clone to `~/personal-assistant`.
- Laptop: Windows 10, PowerShell. Claude Code writes laptop files (agreed 2 Dec). Laptop SSH key `~/.ssh/id_ed25519` is **not** on GitHub; laptop pushes over HTTPS (Git Credential Manager).

## How Ega wants to work (important)
- **Agree before building.** Confirm goals and milestones before writing code. In the planning session, code was written too early and Ega stopped it to set goals first. Don't jump ahead of the current milestone.
- **One milestone at a time, fully tested.** Each step has explicit pass criteria. Move on only when they pass. Ega is a senior QA engineer (ISTQB), so give test tables with expected results.
- **Explain commands.** Explain every bash/Linux command briefly (what it does, what the flags mean). Ega is learning Linux and keeps a running list of the commands used. At the end of a step, give the new commands as a markdown list to add to it.
- **Code on the Raspberry Pi:** show code and commands inline, ready to type. Ega types server-side things himself. For code on the laptop, ask once whether he wants Claude Code to write the files or to show code for him to type.
- **Language:** Ega writes in English, mixed with Indonesian. Reply in English. The bot's own replies to users are Indonesian by default.
- Prefer one clear recommendation with trade-offs over long option lists.

## Decisions already made (don't reopen without reason)
| Topic | Decision |
|---|---|
| Language / runtime | Python **3.12** on both machines: the Pi follows the laptop's version (decided 2 Dec). The Pi's OS ships a different Python, so the Pi gets 3.12 via `uv` (prebuilt, no compiling) |
| Pi hardware / OS | Raspberry Pi 4, **SSD boot**, Raspberry Pi OS Lite 64-bit (current = Debian 13 Trixie), `aarch64`. A new Pi, set up from scratch |
| Spare number #1 | An **eSIM in Ega's main phone**, registered in **WhatsApp Business** (his personal WhatsApp stays separate). Keep the prepaid number active (masa aktif) and two-step verification on |
| WhatsApp library | **neonize 0.12.4** (unofficial; whatsmeow-based). Chosen over Baileys/Node because Ega prefers Python |
| Official Cloud API | Not now (needs business verification + public HTTPS webhook). Possible fallback |
| Storage | SQLite, one DB per bot |
| Scheduler | APScheduler, jobs persisted |
| Excel | openpyxl |
| Bots | Two separate WhatsApp numbers (spare SIMs); personal and family data fully separate |
| Family group | The **existing** family group, so a trigger rule is needed to ignore normal chat |
| Money period | **25th → 24th** (payday); report sent on the **24th at 23:00** |
| Balances | One balance only |
| Setup UX | Bot starts empty; user creates categories, habits, budgets and schedules via **forms** (`jadwal baru` → bot replies with a form → user fills it in) |
| Suggestions | Rule-based first (e.g. 50/30/20, pace forecast); "learning" and AI later |
| Alerts | ntfy (Ega already uses it; he does **not** want Telegram) |
| Hosting | Raspberry Pi 24/7, not the HP ProDesk (that one is dedicated to Ega's flood/water-tank project) |
| Dev workflow | Laptop → GitHub (private) → `git pull` on the Pi → `systemctl restart` |

## Rules for dev vs deploy
- **Only one running bot per WhatsApp number.** Laptop and Pi are separate linked devices; both running = double replies. In phase 1 the bot runs on the laptop; from go-live (17 Dec) it runs on the Pi.
- Link each machine by its own QR. Never copy session DB files between machines.
- Never commit `*.db`, `.env`, `backup/`, `.venv/`.
- All date logic uses the configured timezone (Asia/Jakarta), never the machine default.

## neonize 0.12.4: verified API notes
Checked by reading the installed package during the session; the prototype ran up to the connect call.
- `from neonize.client import NewClient`; `client = NewClient("wa-session.db")`. The name doubles as the session DB file.
- Events: `from neonize.events import ConnectedEv, LoggedOutEv, MessageEv`, registered with `@client.event(MessageEv)`; handlers take `(client, event)`.
- Message fields: `msg.Info.MessageSource` has `Chat`, `Sender`, `SenderAlt`, `IsFromMe`, `IsGroup`. A JID has `.User` (the number or LID) and `.Server`.
- WhatsApp may give a hidden **LID** instead of the phone number in `Sender`/`Chat`; the number is then in `SenderAlt`. Check all three against the allowed list.
- Text: `from neonize.utils import extract_text`; `extract_text(msg.Message)` covers plain text, extended text and captions.
- Reply: `client.reply_message("text", msg)`. Send: `client.send_message(jid_or_"628…", "text")`. Sending documents (the Excel report) still needs to be checked in M6.
- `client.connect()` **blocks** and handles Ctrl+C cleanly. It shows the QR in the terminal (via segno) on first run.
- Handlers run on threads started from Go, so SQLite needs `check_same_thread=False` plus a lock.
- A missing `ffmpeg` only logs a warning at connect.
- Wheels exist for Linux x86_64 and aarch64, macOS and Windows (py310+). There is no 32-bit ARM wheel.
- Ban risk: any unofficial library can get a number banned. Spare numbers only, low volume, reply only to known users.

## Prototype (reference only)
`prototype/` holds the tested prototype from the session. It is a single-file cash flow plus a WhatsApp bot. It does **not** follow the final requirements: it uses a calendar month instead of 25→24, has no forms, habits, budgets or schedules, and takes the category from the first word. Reuse ideas from it, not its structure.
- `money.py`: amount parser (`25rb`, `1,5jt`, `25.000`…), `rp()` formatter, SQLite log, summary, undo.
- `test_money.py`: offline test; all PASS on 27 Nov (`DB_PATH=test.db python test_money.py`).
- `bot.py`: neonize wiring with the owner and LID check.

## Commands Ega already has in his Linux list
`ssh`, `uname -m`, `hostname -I`, `apt update/upgrade/install`, `timedatectl`, `date`, `mkdir`, `cd`, `ls -a`, `nano` (Ctrl+O/X/_), `python3 -m venv`, `source .venv/bin/activate`, `deactivate`, `pip install pkg==x`, `pip show`, `python -m py_compile`, `realpath`, `whoami`, `which`, `systemctl enable --now/status/restart/stop/kill`, `systemctl daemon-reload`, `journalctl -u … -f/-n`, `crontab -e`, `sqlite3 db ".backup 'file'"`, `find … -mtime +30 -delete`, `rm`, `VAR=value command`.
