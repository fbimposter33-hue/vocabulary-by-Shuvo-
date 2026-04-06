import sqlite3
import random
import asyncio
import json
from datetime import datetime

from telegram import Update, InlineKeyboardMarkup, InlineKeyboardButton
from telegram.ext import Application, CommandHandler, ContextTypes, CallbackQueryHandler

BOT_TOKEN = "BOT_TOKEN"

# ================= LOAD JSON =================
with open("words_9000_unique.json", "r", encoding="utf-8") as f:
    words = json.load(f)

# ================= DB =================
conn = sqlite3.connect("users.db", check_same_thread=False)
cursor = conn.cursor()
cursor.execute("CREATE TABLE IF NOT EXISTS users (chat_id INTEGER PRIMARY KEY, day INTEGER)")
conn.commit()

# ================= GET WORDS =================
def get_words_for_day(day):
    random.seed(day)
    return random.sample(words, 100)

# ================= SEND WORDS =================
async def send_day(chat_id, day, bot):
    selected = get_words_for_day(day)

    text = f"📘 Day {day} Vocabulary:\n\n"

    for w in selected:
        text += f"🔹 {w['word']} - {w['bn']}\n"
        text += f"   ✏️ {w['ex']}\n\n"

    keyboard = [
        [
            InlineKeyboardButton("➡️ Next Day", callback_data="next"),
            InlineKeyboardButton("🔁 Repeat", callback_data="repeat")
        ]
    ]

    await bot.send_message(
        chat_id=chat_id,
        text=text[:4000],  # Telegram limit fix
        reply_markup=InlineKeyboardMarkup(keyboard)
    )

# ================= START =================
async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    chat_id = update.effective_chat.id

    cursor.execute("INSERT OR IGNORE INTO users (chat_id, day) VALUES (?, ?)", (chat_id, 1))
    conn.commit()

    await send_day(chat_id, 1, context.bot)

# ================= BUTTON =================
async def button(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    chat_id = query.message.chat_id

    cursor.execute("SELECT day FROM users WHERE chat_id=?", (chat_id,))
    row = cursor.fetchone()
    day = row[0] if row else 1

    if query.data == "next":
        day += 1
        cursor.execute("UPDATE users SET day=? WHERE chat_id=?", (day, chat_id))
        conn.commit()

    await query.answer()
    await send_day(chat_id, day, context.bot)

# ================= AUTO SCHEDULER =================
async def scheduler(app):
    while True:
        now = datetime.now()

        if now.hour == 10 and now.minute == 0:
            cursor.execute("SELECT chat_id, day FROM users")
            users = cursor.fetchall()

            for chat_id, day in users:
                await send_day(chat_id, day, app.bot)

            await asyncio.sleep(60)

        await asyncio.sleep(30)

# ================= MAIN =================
def main():
    app = Application.builder().token(BOT_TOKEN).build()

    app.add_handler(CommandHandler("start", start))
    app.add_handler(CallbackQueryHandler(button))

    loop = asyncio.get_event_loop()
    loop.create_task(scheduler(app))

    print("✅ Bot running...")
    app.run_polling()

if __name__ == "__main__":
    main()
