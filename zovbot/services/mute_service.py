import time

from zovbot.database import repositories
from zovbot.config import MUTE_DURATION_SEC


def is_muted(chat_id, user_id):
    now = int(time.time())
    per_chat_muted = repositories.get_mute(chat_id, user_id) > now
    global_muted = repositories.get_global_mute(user_id) > now
    global_cleared_for_chat = repositories.is_global_mute_cleared_for_chat(
        user_id,
        chat_id,
    )
    return per_chat_muted or (global_muted and not global_cleared_for_chat)


def set_per_chat_mute(chat_id, user_id):
    muted_until = int(time.time()) + MUTE_DURATION_SEC
    repositories.set_mute(chat_id, user_id, muted_until)
    return muted_until


def set_global_mute(user_id):
    muted_until = int(time.time()) + MUTE_DURATION_SEC
    repositories.set_global_mute(user_id, muted_until)
    return muted_until


def clear_mute_on_message(chat_id, user_id):
    repositories.clear_mute(chat_id, user_id)
    if repositories.get_global_mute(user_id) > int(time.time()):
        repositories.clear_global_mute_for_chat(user_id, chat_id)
