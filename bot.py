# bot.py
import logging
import os
import threading
from flask import Flask
from telegram import Update, ReplyKeyboardMarkup, ReplyKeyboardRemove
from telegram.ext import (
    Application,
    CommandHandler,
    MessageHandler,
    ConversationHandler,
    ContextTypes,
    filters,
)

# -------------------- CONFIG --------------------
TOKEN = os.getenv("BOT_TOKEN")
PORT = int(os.environ.get("PORT", 8080))

# -------------------- LOGGING --------------------
logging.basicConfig(
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
    level=logging.INFO,
)
logger = logging.getLogger(__name__)

# -------------------- STATES --------------------
PLATFORM, TOPIC, TONE, CUSTOM = range(4)

PLATFORMS = [
    "Instagram Reels",
    "Threads",
    "Twitter/X",
    "LinkedIn",
    "YouTube",
    "TikTok",
]

TONES = [
    "Funny",
    "Professional",
    "Aggressive",
    "Inspirational",
]

# -------------------- FLASK KEEP ALIVE --------------------
app = Flask(__name__)

@app.route("/")
def home():
    return "Bot is running."

def run_flask():
    app.run(host="0.0.0.0", port=PORT)

# -------------------- BOT HANDLERS --------------------
async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    keyboard = [[p] for p in PLATFORMS]
    await update.message.reply_text(
        "Welcome to the AI Prompt Generator Bot.\n\nSelect a platform:",
        reply_markup=ReplyKeyboardMarkup(keyboard, one_time_keyboard=True, resize_keyboard=True),
    )
    return PLATFORM


async def select_platform(update: Update, context: ContextTypes.DEFAULT_TYPE):
    text = update.message.text

    if text not in PLATFORMS:
        await update.message.reply_text("Invalid selection. Please choose a valid platform.")
        return PLATFORM

    context.user_data["platform"] = text
    await update.message.reply_text(
        "Enter your topic (minimum 3 characters):",
        reply_markup=ReplyKeyboardRemove(),
    )
    return TOPIC


async def enter_topic(update: Update, context: ContextTypes.DEFAULT_TYPE):
    text = update.message.text.strip()

    if len(text) < 3:
        await update.message.reply_text("Topic must be at least 3 characters long. Try again.")
        return TOPIC

    context.user_data["topic"] = text

    keyboard = [[t] for t in TONES]
    await update.message.reply_text(
        "Select a tone:",
        reply_markup=ReplyKeyboardMarkup(keyboard, one_time_keyboard=True, resize_keyboard=True),
    )
    return TONE


async def select_tone(update: Update, context: ContextTypes.DEFAULT_TYPE):
    text = update.message.text

    if text not in TONES:
        await update.message.reply_text("Invalid tone. Please choose a valid option.")
        return TONE

    context.user_data["tone"] = text

    await update.message.reply_text(
        "Enter custom instructions or type /skip for default:"
    )
    return CUSTOM


async def custom_instructions(update: Update, context: ContextTypes.DEFAULT_TYPE):
    context.user_data["custom"] = update.message.text
    return await generate_prompt(update, context)


async def skip_custom(update: Update, context: ContextTypes.DEFAULT_TYPE):
    context.user_data["custom"] = "No custom instructions."
    return await generate_prompt(update, context)


async def generate_prompt(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await context.bot.send_chat_action(chat_id=update.effective_chat.id, action="typing")

    platform = context.user_data.get("platform")
    topic = context.user_data.get("topic")
    tone = context.user_data.get("tone")
    custom = context.user_data.get("custom")

    prompt = f"""
Create high-performing content for {platform}.

Topic:
{topic}

Tone:
{tone}

Instructions:
- Hook audience within first 3 seconds
- Use strong engagement triggers
- Keep it platform-optimized
- Add CTA at the end

Custom Instructions:
{custom}

Output Requirements:
- Highly engaging
- Scroll-stopping
- Clear structure
- Optimized for virality
"""

    formatted = f"```\n{prompt.strip()}\n```"

    await update.message.reply_text(formatted, parse_mode="Markdown")

    return ConversationHandler.END


async def cancel(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text("Operation cancelled.", reply_markup=ReplyKeyboardRemove())
    return ConversationHandler.END


# -------------------- MAIN --------------------
def main():
    if not TOKEN:
        raise ValueError("BOT_TOKEN environment variable not set")

    application = Application.builder().token(TOKEN).build()

    conv_handler = ConversationHandler(
        entry_points=[CommandHandler("start", start)],
        states={
            PLATFORM: [MessageHandler(filters.TEXT & ~filters.COMMAND, select_platform)],
            TOPIC: [MessageHandler(filters.TEXT & ~filters.COMMAND, enter_topic)],
            TONE: [MessageHandler(filters.TEXT & ~filters.COMMAND, select_tone)],
            CUSTOM: [
                CommandHandler("skip", skip_custom),
                MessageHandler(filters.TEXT & ~filters.COMMAND, custom_instructions),
            ],
        },
        fallbacks=[CommandHandler("cancel", cancel)],
    )

    application.add_handler(conv_handler)

    flask_thread = threading.Thread(target=run_flask)
    flask_thread.start()

    application.run_polling()


if __name__ == "__main__":
    main()
