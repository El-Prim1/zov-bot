import time
from datetime import datetime

from zazyvala.database import repositories


MODE_NAMES = {
    "both": "Everywhere",
    "dm_only": "Only DM",
    "chat_only": "Only in chat",
}


def build_settings_text(user_id, chat_titles=None):
    chats = repositories.get_user_chats(user_id)
    now = int(time.time())
    lines = ["Your convene settings:"]
    if not chats:
        return None

    chat_titles = chat_titles or {}
    for chat in chats:
        chat_id = chat["chat_id"]
        mode_name = MODE_NAMES.get(chat["mode"], "Everywhere")
        muted_until = chat["muted_until"]
        line = "• {0} — {1}".format(chat_titles.get(chat_id, str(chat_id)), mode_name)
        if muted_until > now:
            line += ", muted until {0}".format(
                datetime.fromtimestamp(muted_until).strftime("%H:%M")
            )
        lines.append(line)
    return "\n".join(lines)
