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
        print(f"chat_id - {chat_id}")
        try:
            chat_title = bot.get_chat(chat_id).title
        except apihelper.ApiTelegramException as exc:
            logger.warning(
                "Failed to get title for chat %s: %s",
                chat_id,
                exc,
            )
            chat_title = "Chat unavailable"
        chat_title = chat_title or "Chat unavailable"
        mode_name = MODE_NAMES.get(chat["mode"], "Everywhere")
        muted_until = chat["muted_until"]
        line = "• {0} — {1}".format(chat_title, mode_name)
        if muted_until > now:
            line += ", muted until {0}".format(
                datetime.fromtimestamp(muted_until).strftime("%H:%M")
            )
        lines.append(line)
    return "\n".join(lines)
