import os
from dotenv import load_dotenv
from telegram import Update
from telegram.ext import ApplicationBuilder, ContextTypes, MessageHandler, filters
from bot_logic import inicializar_csvs, procesar_mensaje

load_dotenv()


async def manejar_mensaje(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    if not update.message or not update.message.text:
        return
    chat_id = f"tg:{update.effective_chat.id}"
    respuesta = procesar_mensaje(chat_id, update.message.text)
    await update.message.reply_text(respuesta)


def main() -> None:
    inicializar_csvs()
    token = os.getenv("TELEGRAM_BOT_TOKEN", "").strip()
    if not token:
        raise ValueError("Falta TELEGRAM_BOT_TOKEN en el archivo .env")

    app = ApplicationBuilder().token(token).build()
    app.add_handler(MessageHandler(filters.TEXT, manejar_mensaje))
    print("Bot de Telegram ORL escuchando...")
    app.run_polling()


if __name__ == "__main__":
    main()