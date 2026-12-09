import logging
import time
from datetime import datetime

from telebot import apihelper

from zazyvala.database import repositories


logger = logging.getLogger("zazyvala")


MODE_NAMES = {
    "both": "Everywhere",
    "dm_only": "Only DM",
    "chat_only": "Only in chat",
}


def build_settings_text(user_id, bot):
    chats = repositories.get_user_chats(user_id)
    now = int(time.time())
    lines = ["Your convene settings:"]
    if not chats:
        return None

    for chat in chats:
        chat_id = chat["chat_id"]
        chat_title = get_chat_title(bot, chat_id)
        mode_name = MODE_NAMES.get(chat["mode"], "Everywhere")
        muted_until = chat["muted_until"]
        line = "• {0} — {1}".format(chat_title, mode_name)
        if muted_until > now:
            line += ", muted until {0}".format(
                datetime.fromtimestamp(muted_until).strftime("%H:%M")
            )
        lines.append(line)
    return "\n".join(lines)


def get_chat_title(bot, chat_id):
    try:
        return bot.get_chat(chat_id).title or "Chat unavailable"
    except apihelper.ApiTelegramException as exc:
        logger.warning(
            "Failed to get title for chat %s: %s",
            chat_id,
            exc,
        )
        return "Chat unavailable"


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
        "Zazyvala — main menu 👋\n\n"
        "You are here: mode 'calling everywhere'\n"
        "Chats with you: {0} | Muted: {1}\n\n"
        "Choose what to do:"
    ).format(len(chats), muted_count)
