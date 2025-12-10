import asyncio
import sqlite3
from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import (
    ApplicationBuilder,
    CommandHandler,
    CallbackQueryHandler,
    ContextTypes,
    MessageHandler,
    filters
)

# ---------------- CONFIG -----------------
CONFIG = {
    "TOKEN": "ВАШ_ТОКЕН_ТУТ",  # встав свій токен сюди
    "ADMIN_USERNAME": "@Honeybaby2400",
    "ACCESS_CHANNEL": "@dddafka",
    "REQUIRED_CHATS": ["@FFaXXXXX"],
    "DB": "bot_users.db"
}
# -----------------------------------------
# --------- Database helpers -------------
def init_db():
    conn = sqlite3.connect(CONFIG["DB"])
    cur = conn.cursor()
    cur.execute("""
    CREATE TABLE IF NOT EXISTS users (
        id INTEGER PRIMARY KEY,
        username TEXT,
        first_name TEXT,
        last_name TEXT
    )
    """)
    conn.commit()
    conn.close()

def add_user(user):
    conn = sqlite3.connect(CONFIG["DB"])
    cur = conn.cursor()
    cur.execute(
        "INSERT OR IGNORE INTO users (id, username, first_name, last_name) VALUES (?, ?, ?, ?)",
        (user.id, user.username, user.first_name, user.last_name)
    )
    conn.commit()
    conn.close()

def get_all_user_ids():
    conn = sqlite3.connect(CONFIG["DB"])
    cur = conn.cursor()
    cur.execute("SELECT id FROM users")
    rows = cur.fetchall()
    conn.close()
    return [r[0] for r in rows]
# --------- Subscription check ------------
async def is_subscribed(bot, user_id: int, chat_id: str) -> bool:
    try:
        member = await bot.get_chat_member(chat_id, user_id)
        return member.status in ["member", "administrator", "creator"]
    except:
        return False
# --------- Handlers ----------------------
async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user = update.effective_user
    add_user(user)
    
    text = "Привіт! Щоб отримати доступ, підпишись на канал та групи:\n\n"
    text += f"Канал доступу: {CONFIG['ACCESS_CHANNEL']}\n"
    for chat in CONFIG['REQUIRED_CHATS']:
        text += f"Обов'язкова підписка: {chat}\n"

    buttons = [
        [InlineKeyboardButton(f"Перейти в {CONFIG['ACCESS_CHANNEL']}", url=f"https://t.me/{CONFIG['ACCESS_CHANNEL'].replace('@','')}")]
    ]
    for chat in CONFIG['REQUIRED_CHATS']:
        buttons.append([InlineKeyboardButton(f"Перейти в {chat}", url=f"https://t.me/{chat.replace('@','')}")])

    buttons.append([InlineKeyboardButton("Я підписався ✔", callback_data="check_subs")])

    await update.message.reply_text(text, reply_markup=InlineKeyboardMarkup(buttons))

async def check_subs_callback(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    user_id = query.from_user.id
    bot = context.bot

    all_ok = True
    chats_to_check = [CONFIG["ACCESS_CHANNEL"]] + CONFIG["REQUIRED_CHATS"]
    for chat in chats_to_check:
        if not await is_subscribed(bot, user_id, chat):
            all_ok = False
            break

    if all_ok:
        await query.answer()
        await query.edit_message_text("🎉 Дякую! Ви підписані на всі канали. Доступ відкрито!")
    else:
        await query.answer()
        await query.edit_message_text("❌ Ви не підписані на всі канали/групи. Спробуйте ще раз /start")
async def help_cmd(update: Update, context: ContextTypes.DEFAULT_TYPE):
    txt = (
        "/start — запустити бота\n"
        "/help — допомога\n"
        "/stats — кількість користувачів (адмін)\n"
        "/broadcast <текст> — розсилка всім (адмін)\n"
    )
    await update.message.reply_text(txt)

async def stats_cmd(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user = update.effective_user
    if user.username != CONFIG["ADMIN_USERNAME"].replace("@",""):
        await update.message.reply_text("Команда доступна тільки адміну.")
        return
    users = get_all_user_ids()
    await update.message.reply_text(f"Збережених користувачів: {len(users)}")

async def broadcast_cmd(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user = update.effective_user
    if user.username != CONFIG["ADMIN_USERNAME"].replace("@",""):
        await update.message.reply_text("Команда доступна тільки адміну.")
        return
    if not context.args:
        await update.message.reply_text("Вкажіть повідомлення після команди: /broadcast Привіт усім")
        return
    message = " ".join(context.args)
    user_ids = get_all_user_ids()
    await update.message.reply_text(f"Розсилка запущена — {len(user_ids)} отримувачів.")
    success = 0
    failed = 0
    for uid in user_ids:
        try:
            await context.bot.send_message(chat_id=uid, text=message)
            success += 1
            await asyncio.sleep(0.05)
        except:
            failed += 1
    await update.message.reply_text(f"Готово. Успішно: {success}. Не вдалося: {failed}.")

async def echo_msg(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if update.effective_user:
        add_user(update.effective_user)
    if update.message and update.message.text:
        await update.message.reply_text(f"Відлуння: {update.message.text}")
# --------- Main --------------------------
async def main():
    init_db()
    app = ApplicationBuilder().token(CONFIG["TOKEN"]).build()

    app.add_handler(CommandHandler("start", start))
    app.add_handler(CommandHandler("help", help_cmd))
    app.add_handler(CommandHandler("stats", stats_cmd))
    app.add_handler(CommandHandler("broadcast", broadcast_cmd))
    app.add_handler(CallbackQueryHandler(check_subs_callback, pattern="check_subs"))
    app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, echo_msg))

    print("Бот запущено. Ctrl+C для зупинки.")
    await app.run_polling()

if __name__ == "__main__":
    asyncio.run(main())
