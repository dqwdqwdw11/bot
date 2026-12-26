import os
from groq import Groq
from telegram import Update
from telegram.ext import ApplicationBuilder, CommandHandler, ContextTypes, MessageHandler, filters

TELEGRAM_BOT_TOKEN = os.environ["TELEGRAM_BOT_TOKEN"]
GROQ_API_KEY = os.environ["GROQ_API_KEY"]
GROQ_MODEL = os.getenv("GROQ_MODEL", "openai/gpt-oss-120b")

groq_client = Groq(api_key=GROQ_API_KEY)
user_histories: dict[int, list[dict[str, str]]] = {}
MAX_HISTORY = 12


async def start(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    chat_id = update.effective_chat.id
    user_histories[chat_id] = []
    await update.message.reply_text("Salom! Men bilan gaplashishingiz mumkin. Tarixni o'chirish: /reset")


async def reset(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    chat_id = update.effective_chat.id
    user_histories[chat_id] = []
    await update.message.reply_text("Tarix tozalandi.")


async def chat(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    if not update.message or not update.message.text:
        return

    chat_id = update.effective_chat.id
    history = user_histories.setdefault(chat_id, [])
    history.append({"role": "user", "content": update.message.text.strip()})
    history[:] = history[-MAX_HISTORY:]

    await context.bot.send_chat_action(chat_id=chat_id, action="typing")

    try:
        res = groq_client.chat.completions.create(
            model=GROQ_MODEL,
            messages=[{"role": "system", "content": "Siz qisqa va aniq javob beruvchi yordamchisiz."}, *history],
            temperature=0.7,
            max_tokens=1024,
        )
        reply = res.choices[0].message.content or "Javob yo'q."
        history.append({"role": "assistant", "content": reply})
        history[:] = history[-MAX_HISTORY:]
    except Exception as e:
        reply = f"Xatolik: {e}"

    for i in range(0, len(reply), 4000):
        await update.message.reply_text(reply[i : i + 4000])


def main() -> None:
    app = ApplicationBuilder().token(TELEGRAM_BOT_TOKEN).build()
    app.add_handler(CommandHandler("start", start))
    app.add_handler(CommandHandler("reset", reset))
    app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, chat))
    print("Bot Render'da ishga tushdi...")
    app.run_polling()


if __name__ == "__main__":
    main()