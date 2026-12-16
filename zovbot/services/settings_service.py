import logging
import time
import html
from datetime import datetime
from zoneinfo import ZoneInfo

from telebot import apihelper

from zovbot.config import SCHEDULER_TIMEZONE
from zovbot.database import repositories


logger = logging.getLogger("zazyvala")


MODE_NAMES = {
    "both": "Везде",
    "dm_only": "Только ЛС",
    "chat_only": "Только в чате",
}

SETTINGS_TEXT = "Настройки\n\nПока здесь доступны только режимы чатов."

CHATS_PER_PAGE = 5


def build_settings_text(user_id, bot):
    chats = repositories.get_user_chats(user_id)
    now = int(time.time())
    lines = ["Твои настройки:"]
    if not chats:
        return None

    tz = ZoneInfo(SCHEDULER_TIMEZONE)
    for chat in chats:
        chat_id = chat["chat_id"]
        chat_title = html.escape(get_chat_title(bot, chat_id))
        mode_name = MODE_NAMES.get(chat["mode"], "Везде")
        muted_until = chat["muted_until"]
        line = "<blockquote>• {0} — {1}</blockquote>".format(chat_title, mode_name)
        if muted_until > now:
            muted_time = datetime.fromtimestamp(muted_until, tz=tz).strftime("%H:%M")
            line += ", отключено до {0}".format(muted_time)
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


def paginate_chats(chats, page=0):
    total_pages = max(1, (len(chats) + CHATS_PER_PAGE - 1) // CHATS_PER_PAGE)
    page = max(0, min(page, total_pages - 1))
    start = page * CHATS_PER_PAGE
    return chats[start:start + CHATS_PER_PAGE], page, total_pages


def build_chats_menu_text(chats, page=0):
    if not chats:
        return "У тебя пока нет чатов."

    _, page, total_pages = paginate_chats(chats, page)
    text = "Выбери чат, чтобы настроить его:"
    if total_pages > 1:
        text += "\n\nСтраница {0} из {1}".format(page + 1, total_pages)
    return text


def build_main_menu_text():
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
