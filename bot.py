from telegram import Update
from telegram.ext import ApplicationBuilder, CommandHandler, ContextTypes
from datetime import time, datetime
import pytz

from db import cursor, conn

TOKEN = "8299500451:AAElZ51QlxjBoWUJ8y528hyeOYaUEXjm7us"

# ---------- COMMANDS ----------

async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text(
        "⏰ Daily Reminder Bot\n\n"
        "Commands:\n"
        "/set HH:MM message\n"
        "/list\n"
        "/delete ID\n"
        "/timezone Region/City\n\n"
        "Example:\n"
        "/set 09:00 Drink water\n"
        "/timezone Asia/Kolkata"
    )

# Set timezone
async def set_timezone(update: Update, context: ContextTypes.DEFAULT_TYPE):
    try:
        tz = context.args[0]
        pytz.timezone(tz)
    except:
        await update.message.reply_text("❌ Invalid timezone.\nExample: Asia/Kolkata")
        return

    cursor.execute(
        "UPDATE reminders SET timezone=? WHERE user_id=?",
        (tz, update.effective_user.id)
    )
    conn.commit()

    await update.message.reply_text(f"✅ Timezone set to {tz}")

# Set reminder
async def set_reminder(update: Update, context: ContextTypes.DEFAULT_TYPE):
    try:
        time_str = context.args[0]
        message = " ".join(context.args[1:])
        hour, minute = map(int, time_str.split(":"))
    except:
        await update.message.reply_text("❌ Usage: /set HH:MM message")
        return

    user_id = update.effective_user.id

    cursor.execute(
        "INSERT INTO reminders (user_id, time, message, timezone) VALUES (?, ?, ?, ?)",
        (user_id, time_str, message, "UTC")
    )
    conn.commit()

    async def send(context: ContextTypes.DEFAULT_TYPE):
        await context.bot.send_message(
            chat_id=user_id,
            text=f"⏰ Reminder: {message}"
        )

    context.job_queue.run_daily(send, time=time(hour, minute))

    await update.message.reply_text("✅ Reminder saved")

# List reminders
async def list_reminders(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_id = update.effective_user.id
    cursor.execute(
        "SELECT id, time, message FROM reminders WHERE user_id=?",
        (user_id,)
    )
    rows = cursor.fetchall()

    if not rows:
        await update.message.reply_text("📭 No reminders found.")
        return

    text = "📋 Your reminders:\n"
    for r in rows:
        text += f"{r[0]}. {r[1]} - {r[2]}\n"

    await update.message.reply_text(text)

# Delete reminder
async def delete_reminder(update: Update, context: ContextTypes.DEFAULT_TYPE):
    try:
        reminder_id = int(context.args[0])
    except:
        await update.message.reply_text("❌ Usage: /delete ID")
        return

    cursor.execute(
        "DELETE FROM reminders WHERE id=? AND user_id=?",
        (reminder_id, update.effective_user.id)
    )
    conn.commit()

    await update.message.reply_text("🗑 Reminder deleted")

# ---------- APP ----------

app = (
    ApplicationBuilder()
    .token(TOKEN)
    .connect_timeout(30)
    .read_timeout(30)
    .build()
)

app.add_handler(CommandHandler("start", start))
app.add_handler(CommandHandler("set", set_reminder))
app.add_handler(CommandHandler("list", list_reminders))
app.add_handler(CommandHandler("delete", delete_reminder))
app.add_handler(CommandHandler("timezone", set_timezone))

print("Bot running...")
app.run_polling(drop_pending_updates=True)
