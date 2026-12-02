# bot.py - connects to WhatsApp and passes your messages to money.py
import logging
import os
import sys

from neonize.client import NewClient
from neonize.events import ConnectedEv, LoggedOutEv, MessageEv
from neonize.utils import extract_text

from money import handle

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
log = logging.getLogger("bot")

# Only these numbers may use the bot (country code, no +). Example: OWNER=6281234567890
OWNERS = {s.strip() for s in os.environ.get("OWNER", "").split(",") if s.strip()}
if not OWNERS:
    sys.exit("Set OWNER first, e.g.  OWNER=6281234567890 python bot.py")

# Login session is saved in wa-session.db (keep it private)
client = NewClient("wa-session.db")


@client.event(ConnectedEv)
def on_connected(_: NewClient, __: ConnectedEv):
    log.info("Connected to WhatsApp")


@client.event(LoggedOutEv)
def on_logged_out(_: NewClient, __: LoggedOutEv):
    log.error("Logged out. Delete wa-session.db and scan the QR again.")
    os._exit(1)  # exit so systemd notices


@client.event(MessageEv)
def on_message(c: NewClient, msg: MessageEv):
    src = msg.Info.MessageSource
    if src.IsFromMe or src.IsGroup:
        return

    # WhatsApp may hide the phone number behind a hidden "lid" id; the number is then in SenderAlt
    sender_ids = {src.Sender.User, src.SenderAlt.User, src.Chat.User} - {""}
    if not sender_ids & OWNERS:
        log.info("Ignored message from %s", sorted(sender_ids))
        return

    text = extract_text(msg.Message)
    if not text:
        return

    try:
        reply = handle(text)
    except Exception as e:
        log.exception("handle() failed")
        reply = f"Error: {e}"
    c.reply_message(reply, msg)


client.connect()  # shows a QR code on first run, then keeps running
