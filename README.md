# wa-assistant

Two WhatsApp bots (personal + family) from one Python codebase, running 24/7 on a Raspberry Pi.
Requirements and milestones: [PRD.md](PRD.md). Working notes: [CLAUDE.md](CLAUDE.md).

## Layout
- `assistant/` - the bot (from M1)
- `tests/` - offline pytest tests
- `deploy/` - systemd unit, deploy and backup scripts (M7)
- `prototype/` - tested prototype from the planning session (reference only)

## Laptop setup (Windows, PowerShell)
```powershell
py -3.X -m venv .venv          # X = the Pi's Python minor version (see PRD §10)
.venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

## Deploy to the Pi
```bash
cd ~/wa-assistant && git pull && .venv/bin/pip install -r requirements.txt && sudo systemctl restart wa-personal
```

## Rules
- Only **one** running bot per WhatsApp number (laptop *or* Pi), otherwise every message gets two replies.
- Each machine links by its own QR. Never copy `*-session.db` between machines.
- Never commit `*.db`, `*.env`, `backup/`, `.venv/`.
