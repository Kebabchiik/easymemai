import json
from pathlib import Path
from openai import OpenAI
from telegram import Update
from telegram.ext import ApplicationBuilder, MessageHandler, CommandHandler, ContextTypes, filters
from telegram.constants import ChatAction

BASE_DIR = Path("Path to memory folder")
LIMIT = 15
MODEL = "xiaomi/mimo-v2-flash:free"
TOKEN = "Paste here ur Telegram-Bot token"

DEFAULT_MEMORY = {"short": [], "summary": ""}

client = OpenAI(
    base_url="https://openrouter.ai/api/v1",
    api_key="Paste here ur OpenRouter API.",
)
# --------------------
#   Work with Memory
# --------------------
def get_memory_path(user_id: int) -> Path:
    return BASE_DIR / f"memory{user_id}.json"

def path_init(user_id: int) -> Path:
    BASE_DIR.mkdir(parents=True, exist_ok=True)
    path = get_memory_path(user_id)
    if not path.exists():
        path.write_text(json.dumps(DEFAULT_MEMORY, ensure_ascii=False, indent=2), encoding="utf-8")
    return path

def load(user_id: int) -> dict:
    path = get_memory_path(user_id)
    if not path.exists():
        return DEFAULT_MEMORY.copy()
    try:
        with path.open("r", encoding="utf-8") as f:
            return json.load(f)
    except json.JSONDecodeError:
        return DEFAULT_MEMORY.copy()

def save(user_id: int, data: dict):
    path = get_memory_path(user_id)
    BASE_DIR.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)

def load_persona() -> str:
    path = BASE_DIR / "persona.json"
    if not path.exists():
        return ""
    try:
        with path.open("r", encoding="utf-8") as f:
            return json.load(f).get("persona", "")
    except json.JSONDecodeError:
        return ""
# ----------------
#  AI Integration
# ----------------
def make_summary_with_ai(data: dict):
    text = " | ".join(f"Q:{x['q']} A:{x['a']}" for x in data["short"])
    messages = [
        {"role": "system", "content": "Summarize briefly and factually."},
        {"role": "user", "content": text}
    ]
    response = client.chat.completions.create(model=MODEL, messages=messages)
    part = response.choices[0].message.content.strip()
    data["summary"] = f"{data['summary']} || {part}" if data["summary"] else part

def add_pair(user_id: int, q: str, a: str):
    data = load(user_id)
    data["short"].append({"q": q, "a": a})
    if len(data["short"]) >= LIMIT:
        make_summary_with_ai(data)
        data["short"] = []
    save(user_id, data)

def clear_all(user_id: int):
    save(user_id, {"short": [], "summary": ""})

def ask_ai(user_id: int, user_input: str):
    data = load(user_id)
    short_text = " | ".join(f"Q:{x['q']} A:{x['a']}" for x in data["short"])
    persona = load_persona()

    messages = []
    if persona:
        messages.append({"role": "system", "content": persona})
    if data["summary"]:
        messages.append({"role": "system", "content": f"Long-term memory: {data['summary']}"})
    if short_text:
        messages.append({"role": "system", "content": f"Recent dialogue: {short_text}"})
    messages.append({"role": "user", "content": user_input})

    response = client.chat.completions.create(model=MODEL, messages=messages, extra_body={"reasoning": {"enabled": True}})
    msg = response.choices[0].message
    answer = msg.content
    add_pair(user_id, user_input, answer)
    return answer, msg.reasoning_details

# ----------------
#   Bot handlers
# ----------------

async def handle_message(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await context.bot.send_chat_action(chat_id=update.effective_chat.id, action=ChatAction.TYPING)
    uid = update.effective_user.id
    user_input = update.message.text
    path_init(uid)
    reply, reasoning = ask_ai(uid, user_input)
    await update.message.reply_text(reply, parse_mode="Markdown")

async def handle_clear(update: Update, context: ContextTypes.DEFAULT_TYPE):
    uid = update.effective_user.id
    path_init(uid)
    clear_all(uid)
    await update.message.reply_text("🧹 Память очищена. Начинаем с чистого листа.")


# ----------
#  Bot Run
# ----------

if __name__ == "__main__":
    app = ApplicationBuilder().token(TOKEN).build()
    app.add_handler(CommandHandler("clear", handle_clear))
    app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, handle_message))
    print("Запуск бота...")
    app.run_polling()

