import os
import sqlite3
import asyncio
import logging
from datetime import datetime, timezone

from telegram import Update
from telegram.ext import Application, MessageHandler, ContextTypes, filters

logging.basicConfig(
    format="%(asctime)s - %(levelname)s - %(message)s",
    level=logging.INFO,
)

BOT_TOKEN = os.environ["BOT_TOKEN"]
DELETE_AFTER_SECONDS = int(os.getenv("DELETE_AFTER_SECONDS", "86400"))  # 24 hours
DB_PATH = os.getenv("DB_PATH", "/data/bot.db")

def init_db():
    os.makedirs(os.path.dirname(DB_PATH) or ".", exist_ok=True)
    with sqlite3.connect(DB_PATH) as conn:
        conn.execute("""
            CREATE TABLE IF NOT EXISTS scheduled_deletions (
                chat_id INTEGER NOT NULL,
                message_id INTEGER NOT NULL,
                delete_at INTEGER NOT NULL,
                PRIMARY KEY (chat_id, message_id)
            )
        """)
        conn.commit()

async def channel_post_handler(update: Update, context: ContextTypes.DEFAULT_TYPE):
    post = update.channel_post
    if not post:
        return

    # Schedule newly published channel posts for deletion.
    delete_at = int(datetime.now(timezone.utc).timestamp()) + DELETE_AFTER_SECONDS
    with sqlite3.connect(DB_PATH) as conn:
        conn.execute(
            "INSERT OR REPLACE INTO scheduled_deletions (chat_id, message_id, delete_at) VALUES (?, ?, ?)",
            (post.chat_id, post.message_id, delete_at),
        )
        conn.commit()

    logging.info("Scheduled channel post %s in %s", post.message_id, post.chat_id)

async def deletion_worker(app: Application):
    while True:
        now = int(datetime.now(timezone.utc).timestamp())
        with sqlite3.connect(DB_PATH) as conn:
            due = conn.execute(
                "SELECT chat_id, message_id FROM scheduled_deletions WHERE delete_at <= ?",
                (now,),
            ).fetchall()

        for chat_id, message_id in due:
            try:
                await app.bot.delete_message(chat_id=chat_id, message_id=message_id)
                logging.info("Deleted message %s in channel %s", message_id, chat_id)
            except Exception as exc:
                logging.warning("Could not delete %s in %s: %s", message_id, chat_id, exc)
            finally:
                with sqlite3.connect(DB_PATH) as conn:
                    conn.execute(
                        "DELETE FROM scheduled_deletions WHERE chat_id = ? AND message_id = ?",
                        (chat_id, message_id),
                    )
                    conn.commit()

        await asyncio.sleep(30)

async def post_init(app: Application):
    init_db()
    app.create_task(deletion_worker(app))

def main():
    init_db()
    app = (
        Application.builder()
        .token(BOT_TOKEN)
        .post_init(post_init)
        .build()
    )
    app.add_handler(MessageHandler(filters.ChatType.CHANNEL, channel_post_handler))
    logging.info("Auto-delete bot started. Delay: %s seconds", DELETE_AFTER_SECONDS)
    app.run_polling(allowed_updates=["channel_post"])

if __name__ == "__main__":
    main()
