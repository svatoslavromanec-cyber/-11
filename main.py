from telethon import TelegramClient, events
from telethon.tl.types import UpdateUserStatus
import asyncio
import sqlite3
from datetime import datetime, timedelta, timezone
import pytz

# API дані (замінити на свої)
api_id = 30755551
api_hash = "634320251375fff6d9e7f66b9a7dd5a1"

client = TelegramClient("session_name", api_id, api_hash)

# база
conn = sqlite3.connect("status.db", check_same_thread=False)
cursor = conn.cursor()

cursor.execute("""
CREATE TABLE IF NOT EXISTS status_log(
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id INTEGER,
    status TEXT,
    timestamp_utc TEXT
)
""")
conn.commit()

FRIEND_ID = 1981521113  # ID або username друга

# логування статусу
@client.on(events.Raw())
async def handler(event):
    if isinstance(event, UpdateUserStatus) and event.user_id == FRIEND_ID:
        status = str(event.status)
        now_utc = datetime.now(timezone.utc).isoformat()

        cursor.execute("""
            INSERT INTO status_log(user_id, status, timestamp_utc)
            VALUES (?, ?, ?)
        """, (FRIEND_ID, status, now_utc))
        conn.commit()

        kyiv_tz = pytz.timezone("Europe/Kyiv")
        dt = datetime.fromisoformat(now_utc).astimezone(kyiv_tz)
        print(f"[LOG] {dt.strftime('%Y-%m-%d %H:%M:%S')} – {status}")

# команда для історії
@client.on(events.NewMessage(pattern="/history24"))
async def history24(event):
    since = datetime.now(timezone.utc) - timedelta(hours=24)

    cursor.execute("""
        SELECT status, timestamp_utc FROM status_log
        WHERE user_id=? AND timestamp_utc >= ?
        ORDER BY id DESC
    """, (FRIEND_ID, since.isoformat()))
    rows = cursor.fetchall()

    if rows:
        kyiv_tz = pytz.timezone("Europe/Kyiv")
        text = "Активність за останні 24 години:\n"
        for status, ts in rows:
            dt = datetime.fromisoformat(ts).astimezone(kyiv_tz)
            if "UserStatusOffline" in status:
                text += f"{dt.strftime('%Y-%m-%d %H:%M:%S')} – Вийшов\n"
            elif "UserStatusOnline" in status:
                text += f"{dt.strftime('%Y-%m-%d %H:%M:%S')} – Зайшов\n"
            else:
                text += f"{dt.strftime('%Y-%m-%d %H:%M:%S')} – {status}\n"
    else:
        text = "Немає даних за останні 24 години."

    await event.respond(text)

# головна функція
async def main():
    await client.start()
    print("Бот запущений і відстежує статус друга...")
    await client.run_until_disconnected()

asyncio.run(main())