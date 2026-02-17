import json
import os
from openai import OpenAI
from telegram import Update
from telegram.ext import (
    ApplicationBuilder,
    MessageHandler,
    ContextTypes,
    filters,
)
from telegram.constants import ChatAction
from telegram.ext import CommandHandler


BASE_DIR = r"Path to memory folder"
LIMIT = 15  # limit for short memory objects

client = OpenAI(
    base_url="https://openrouter.ai/api/v1",
    api_key="Paste here ur OpenRouter API.",
)

MODEL = "xiaomi/mimo-v2-flash:free"

TOKEN = "Paste here ur Telegram-Bot token"

def path_init(user_id):
    os.makedirs(BASE_DIR, exist_ok=True)
    path = os.path.join(BASE_DIR, f"memory{user_id}.json")

    if not os.path.exists(path):
        with open(path, "w", encoding="utf-8") as f:
            json.dump(
                {"short": [], "summary": ""},
                f,
                ensure_ascii=False,
                indent=2
            ) #create a short and long memory for new usr


def load(user_id):
    with open(os.path.join(BASE_DIR, f"memory{user_id}.json"), "r", encoding="utf-8") as f:
        return json.load(f) #load a json

def load_persona():
    path = os.path.join(BASE_DIR, "persona.json")
    if not os.path.exists(path):
        return ""
    with open(path, "r", encoding="utf-8") as f:
        return json.load(f).get("persona", "") #loading a low level prompt 

def save(user_id, data):
    with open(os.path.join(BASE_DIR, f"memory{user_id}.json"), "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2) #save a data


def make_summary_with_ai(data):     #function for summarize Data
    text = " | ".join(
        f"Q:{x['q']} A:{x['a']}"
        for x in data["short"]
    )

    messages = [
        {"role": "system", "content": "Summarize briefly and factually."},
        {"role": "user", "content": text}
    ]

    response = client.chat.completions.create(
        model=MODEL,
        messages=messages
    )

    part = response.choices[0].message.content.strip()

    if data["summary"]:
        data["summary"] += " || " + part
    else:
        data["summary"] = part


def add_pair(user_id, q, a):
    data = load(user_id)
    data["short"].append({"q": q, "a": a})

    if len(data["short"]) == LIMIT:
        make_summary_with_ai(data)
        data["short"] = []

    save(user_id, data) #check for limit of Short 

def clear_all(user_id):                         #save none to data
    save(user_id, {"short": [], "summary": ""})

def ask_ai(user_id, user_input):    #basically request with OpenAI
    data = load(user_id)

    short_text = " | ".join(
        f"Q:{x['q']} A:{x['a']}"
        for x in data["short"]
    )

    persona = load_persona()

    messages = []

    if persona:
        messages.append({
            "role": "system",
            "content": persona
        })

    if data["summary"]:
        messages.append({
            "role": "system",
            "content": f"Long-term memory: {data['summary']}"
        })

    if short_text:
        messages.append({
            "role": "system",
            "content": f"Recent dialog: {short_text}"
        })

    messages.append({
        "role": "user",
        "content": user_input
    })

    response = client.chat.completions.create(
        model=MODEL,
        messages=messages,
        extra_body={"reasoning": {"enabled": True}}
    )

    msg = response.choices[0].message
    answer = msg.content

    add_pair(user_id, user_input, answer)

    return answer, msg.reasoning_details

async def handle_message(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await context.bot.send_chat_action(
        chat_id=update.effective_chat.id,
        action=ChatAction.TYPING
    )
    uid = update.effective_user.id
    user_input = update.message.text

    path_init(uid)

    reply, reasoning = ask_ai(uid, user_input)

    await update.message.reply_text(reply, parse_mode="Markdown")           #Messages parser

async def handle_clear(update: Update, context: ContextTypes.DEFAULT_TYPE):
    uid = update.effective_user.id
    path_init(uid)
    clear_all(uid)

    await update.message.reply_text(
        "🧹 Память очищена. Начинаем с чистого листа."
    )                                                                           #data cleaner parser


if __name__ == "__main__":
    app = ApplicationBuilder().token(TOKEN).build()
    app.add_handler(CommandHandler("clear", handle_clear))
    app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, handle_message))

    try:
        print("Запуск бота...")
        app.run_polling()
    except Exception as e:
        print("Бот упал:", e)               #start bot and check issues