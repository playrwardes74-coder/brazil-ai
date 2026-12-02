
import os
import logging

from dotenv import load_dotenv
from openai import AsyncOpenAI

from telegram import (
    Update,
    InlineKeyboardButton,
    InlineKeyboardMarkup,
    BotCommand,
)

from telegram.ext import (
    Application,
    CommandHandler,
    CallbackQueryHandler,
    MessageHandler,
    ContextTypes,
    filters,
)

# =========================
# BRAZIL AI CONFIGURATION
# =========================

load_dotenv()

TELEGRAM_TOKEN = os.getenv("TELEGRAM_BOT_TOKEN")
GROQ_KEY = os.getenv("GROQ_API_KEY")

MODEL = "openai/gpt-oss-120b"

if not TELEGRAM_TOKEN or not GROQ_KEY:
    raise ValueError("Telegram or Groq API key is missing in .env")

ai = AsyncOpenAI(
    api_key=GROQ_KEY,
    base_url="https://api.groq.com/openai/v1"
)

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(levelname)s - %(message)s",
)

# =========================
# USER MEMORY AND LANGUAGES
# =========================

user_memory = {}
user_languages = {}

SYSTEM_PROMPT = """
You are BRAZIL AI, an advanced AI assistant.
Be intelligent, helpful, accurate and friendly.
Understand and respond naturally in the user's language.
Explain complicated subjects clearly.
Never invent facts or claim actions you did not perform.
"""

LANGUAGES = {
    "ar": "🇸🇦 العربية",
    "en": "🇺🇸 English",
    "ru": "🇷🇺 Русский",
}

# =========================
# USER INTERFACE TRANSLATIONS
# =========================

UI_TEXTS = {
    "ar": {
        "start": "🚀 ابدأ المحادثة",
        "language": "🌍 تغيير اللغة",
        "new": "🆕 محادثة جديدة",
        "help": "ℹ️ المساعدة",
        "back": "⬅️ رجوع",
        "welcome": "🤖 أهلاً بك في BRAZIL AI!",
        "description": "✨ مساعدك الشخصي بالذكاء الاصطناعي.",
        "choose": "اختر أحد الخيارات التالية:",
        "choose_language": "🌍 اختر لغتك المفضلة:",
        "language_changed": "✅ تم تغيير اللغة إلى العربية 🇸🇦",
        "ready": "🚀 أنا جاهز! أرسل سؤالك.",
        "new_started": "🆕 بدأت محادثة جديدة!",
        "cleared": "تم مسح سياق المحادثة السابقة.",
        "help_title": "🤖 مساعدة BRAZIL AI",
        "help_text": "💬 أرسل أي رسالة للتحدث مع الذكاء الاصطناعي.\n🌍 يمكنك تغيير اللغة.\n🆕 يمكنك بدء محادثة جديدة.",
        "thinking": "🤔 BRAZIL AI يفكر...",
        "error": "⚠️ حدث خطأ أثناء الاتصال بخدمة الذكاء الاصطناعي.",
        "empty": "لم أتمكن من إنشاء إجابة.",
        "main_menu": "🏠 القائمة الرئيسية:",
    },

    "en": {
        "start": "🚀 Start Chat",
        "language": "🌍 Change Language",
        "new": "🆕 New Chat",
        "help": "ℹ️ Help",
        "back": "⬅️ Back",
        "welcome": "🤖 Welcome to BRAZIL AI!",
        "description": "✨ Your personal AI assistant.",
        "choose": "Choose an option below:",
        "choose_language": "🌍 Choose your preferred language:",
        "language_changed": "✅ Language changed to English 🇺🇸",
        "ready": "🚀 I'm ready! Send me your question.",
        "new_started": "🆕 New conversation started!",
        "cleared": "Your previous conversation context was cleared.",
        "help_title": "🤖 BRAZIL AI HELP",
        "help_text": "💬 Send any message to chat with AI.\n🌍 Change your preferred language.\n🆕 Start a new conversation.",
        "thinking": "🤔 BRAZIL AI is thinking...",
        "error": "⚠️ An error occurred while connecting to the AI service.",
        "empty": "I couldn't generate a response.",
        "main_menu": "🏠 Main menu:",
    },

    "ru": {
        "start": "🚀 Начать чат",
        "language": "🌍 Изменить язык",
        "new": "🆕 Новый чат",
        "help": "ℹ️ Помощь",
        "back": "⬅️ Назад",
        "welcome": "🤖 Добро пожаловать в BRAZIL AI!",
        "description": "✨ Ваш персональный ИИ-помощник.",
        "choose": "Выберите один из вариантов:",
        "choose_language": "🌍 Выберите предпочитаемый язык:",
        "language_changed": "✅ Язык изменён на русский 🇷🇺",
        "ready": "🚀 Я готов! Задайте свой вопрос.",
        "new_started": "🆕 Новый чат начат!",
        "cleared": "Контекст предыдущего разговора очищен.",
        "help_title": "🤖 ПОМОЩЬ BRAZIL AI",
        "help_text": "💬 Отправьте сообщение, чтобы поговорить с ИИ.\n🌍 Измените язык.\n🆕 Начните новый разговор.",
        "thinking": "🤔 BRAZIL AI думает...",
        "error": "⚠️ Ошибка подключения к службе ИИ.",
        "empty": "Не удалось создать ответ.",
        "main_menu": "🏠 Главное меню:",
    },
}


def get_language(user_id):
    return user_languages.get(user_id, "en")


def ui_text(user_id, key):
    language = get_language(user_id)
    return UI_TEXTS[language].get(key, key)


# =========================
# MAIN MENU
# =========================

def main_menu(user_id):

    keyboard = [
        [
            InlineKeyboardButton(
                ui_text(user_id, "start"),
                callback_data="start_chat"
            ),
            InlineKeyboardButton(
                ui_text(user_id, "language"),
                callback_data="languages"
            ),
        ],
        [
            InlineKeyboardButton(
                ui_text(user_id, "new"),
                callback_data="new_chat"
            ),
            InlineKeyboardButton(
                ui_text(user_id, "help"),
                callback_data="help"
            ),
        ],
    ]

    return InlineKeyboardMarkup(keyboard)


# =========================
# LANGUAGE MENU
# =========================

def language_menu(user_id):

    buttons = []

    for code, name in LANGUAGES.items():

        buttons.append([
            InlineKeyboardButton(
                name,
                callback_data=f"lang:{code}"
            )
        ])

    buttons.append([
        InlineKeyboardButton(
            ui_text(user_id, "back"),
            callback_data="back"
        )
    ])

    return InlineKeyboardMarkup(buttons)


# =========================
# START COMMAND
# =========================

async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):

    user_id = update.effective_user.id

    user_memory.setdefault(user_id, [])
    user_languages.setdefault(user_id, "en")

    await update.message.reply_text(
        ui_text(user_id, "welcome")
        + "\n\n"
        + ui_text(user_id, "description")
        + "\n\n"
        + ui_text(user_id, "choose"),
        reply_markup=main_menu(user_id),
    )


# =========================
# BUTTON HANDLER
# =========================

async def button_handler(
    update: Update,
    context: ContextTypes.DEFAULT_TYPE
):

    query = update.callback_query
    await query.answer()

    user_id = query.from_user.id
    data = query.data

    if data == "start_chat":

        await query.message.reply_text(
            ui_text(user_id, "ready")
        )

    elif data == "languages":

        await query.message.reply_text(
            ui_text(user_id, "choose_language"),
            reply_markup=language_menu(user_id),
        )

    elif data == "new_chat":

        user_memory[user_id] = []

        await query.message.reply_text(
            ui_text(user_id, "new_started")
            + "\n"
            + ui_text(user_id, "cleared")
        )

    elif data == "help":

        await query.message.reply_text(
            ui_text(user_id, "help_title")
            + "\n\n"
            + ui_text(user_id, "help_text")
        )

    elif data == "back":

        await query.message.reply_text(
            ui_text(user_id, "main_menu"),
            reply_markup=main_menu(user_id),
        )

    elif data.startswith("lang:"):

        code = data.split(":", 1)[1]

        if code in LANGUAGES:

            user_languages[user_id] = code

            await query.message.reply_text(
                ui_text(user_id, "language_changed"),
                reply_markup=main_menu(user_id),
            )


# =========================
# COMMANDS
# =========================

async def new_command(
    update: Update,
    context: ContextTypes.DEFAULT_TYPE
):

    user_id = update.effective_user.id

    user_memory[user_id] = []

    await update.message.reply_text(
        ui_text(user_id, "new_started")
        + "\n"
        + ui_text(user_id, "cleared"),
        reply_markup=main_menu(user_id),
    )


async def help_command(
    update: Update,
    context: ContextTypes.DEFAULT_TYPE
):

    user_id = update.effective_user.id

    await update.message.reply_text(
        ui_text(user_id, "help_title")
        + "\n\n"
        + ui_text(user_id, "help_text"),
        reply_markup=main_menu(user_id),
    )


# =========================
# SEND LONG MESSAGES
# =========================

async def send_long_message(message, text):

    for i in range(0, len(text), 4000):

        await message.reply_text(
            text[i:i + 4000]
        )



# =========================
# AI CHAT ENGINE
# =========================

async def chat(
    update: Update,
    context: ContextTypes.DEFAULT_TYPE
):

    user_id = update.effective_user.id
    user_text = update.message.text

    history = user_memory.setdefault(user_id, [])

    selected_language = get_language(user_id)

    language_instruction = (
        f"Always respond in this language: "
        f"{LANGUAGES[selected_language]}."
    )

    history.append({
        "role": "user",
        "content": user_text,
    })

    history = history[-20:]
    user_memory[user_id] = history

    waiting = await update.message.reply_text(
        ui_text(user_id, "thinking")
    )

    try:

        response = await ai.chat.completions.create(
            model=MODEL,
            messages=[
                {
                    "role": "system",
                    "content": SYSTEM_PROMPT + "\n" + language_instruction
                },
                *history
            ],
        )

        answer = response.choices[0].message.content

        if not answer:
            answer = ui_text(user_id, "empty")

        history.append({
            "role": "assistant",
            "content": answer,
        })

        user_memory[user_id] = history[-20:]

        await waiting.delete()

        await send_long_message(
            update.message,
            answer
        )

    except Exception:

        logging.exception("BRAZIL AI API ERROR")

        await waiting.edit_text(
            ui_text(user_id, "error")
            + "\n"
            + "Please check the PowerShell window."
        )


# =========================
# TELEGRAM COMMANDS
# =========================

async def setup_commands(app):

    await app.bot.set_my_commands([
        BotCommand("start", "Start BRAZIL AI"),
        BotCommand("new", "New conversation"),
        BotCommand("help", "Help"),
    ])


# =========================
# RUN BOT
# =========================

def main():

    app = (
        Application.builder()
        .token(TELEGRAM_TOKEN)
        .post_init(setup_commands)
        .build()
    )

    app.add_handler(
        CommandHandler("start", start)
    )

    app.add_handler(
        CommandHandler("new", new_command)
    )

    app.add_handler(
        CommandHandler("help", help_command)
    )

    app.add_handler(
        CallbackQueryHandler(button_handler)
    )

    app.add_handler(
        MessageHandler(
            filters.TEXT & ~filters.COMMAND,
            chat
        )
    )

    print("BRAZIL AI is running!")

    app.run_polling()


if __name__ == "__main__":
    main()
