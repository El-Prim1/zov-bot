import logging
import time
import html
from datetime import datetime

from telebot import apihelper

from zazyvala.database import repositories


logger = logging.getLogger("zazyvala")


MODE_NAMES = {
    "both": "Везде",
    "dm_only": "Только ЛС",
    "chat_only": "Только в чате",
}

SETTINGS_TEXT = "Настройки\n\nПока здесь доступны только режимы чатов."


def build_settings_text(user_id, bot):
    chats = repositories.get_user_chats(user_id)
    now = int(time.time())
    lines = ["Твои настройки:"]
    if not chats:
        return None

    for chat in chats:
        chat_id = chat["chat_id"]
        chat_title = html.escape(get_chat_title(bot, chat_id))
        mode_name = MODE_NAMES.get(chat["mode"], "Везде")
        muted_until = chat["muted_until"]
        line = "<blockquote>• {0} — {1}</blockquote>".format(chat_title, mode_name)
        if muted_until > now:
            line += ", отключено до {0}".format(
                datetime.fromtimestamp(muted_until).strftime("%H:%M")
            )
        lines.append(line)
    return "\n".join(lines)


def get_chat_title(bot, chat_id):
    try:
        return bot.get_chat(chat_id).title or "Чат не доступен"
    except apihelper.ApiTelegramException as exc:
        logger.warning(
            "Failed to get title for chat %s: %s",
            chat_id,
            exc,
        )
        return "Чат не доступен"


def get_user_chats_with_titles(user_id, bot):
    return [
        dict(chat, title=get_chat_title(bot, chat["chat_id"]))
        for chat in repositories.get_user_chats(user_id)
    ]


def get_user_chat_with_title(user_id, chat_id, bot):
    for chat in repositories.get_user_chats(user_id):
        if chat["chat_id"] == chat_id:
            return dict(chat, title=get_chat_title(bot, chat_id))
    return None


def build_chats_menu_text(user_id, bot):
    chats = get_user_chats_with_titles(user_id, bot)
    if not chats:
        return "У тебя пока нет чатов."

    lines = ["Твои чаты и режимы:"]
    for chat in chats:
        lines.append(
            "• {0} — Режим: {1}".format(
                chat["title"],
                MODE_NAMES.get(chat["mode"], "Везде"),
            )
        )
    return "\n".join(lines)


def build_main_menu_text(user_id):
    chats = repositories.get_user_chats(user_id)
    now = int(time.time())
    global_muted = repositories.get_global_mute(user_id) > now
    muted_count = (
        len(chats)
        if global_muted
        else sum(chat["muted_until"] > now for chat in chats)
    )
    return (
        "Привет! Я ZovBot 👋\n"
        "Я собираю людей в группах, чтобы никто не пропускал сбор.\n\n"

        "Что я умею:\n\n"
        "📣 Созыв в группе — админ пишет Сбор + причина, я зову всех по 5 человек\n\n"
        "💌 Дубль в ЛС — если ты нажал /start, сбор придет и сюда\n\n"
        "⚙️ Режимы на каждый чат — Везде, Только ЛС, Только в чате\n\n"
        "🔕 Не звать 1 час — ставишь паузу, я тебя не трогаю\n\n"

        "Настрой, где тебя звать, кнопками ниже 👇"
    )
