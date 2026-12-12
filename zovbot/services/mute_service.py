import time

from zazyvala.database import repositories
from zazyvala.config import MUTE_DURATION_SEC


def is_muted(chat_id, user_id):
    now = int(time.time())
    return (
        repositories.get_mute(chat_id, user_id) > now
        or repositories.get_global_mute(user_id) > now
    )


def set_per_chat_mute(chat_id, user_id):
    muted_until = int(time.time()) + MUTE_DURATION_SEC
    repositories.set_mute(chat_id, user_id, muted_until)
    return muted_until


def set_global_mute(user_id):
    muted_until = int(time.time()) + MUTE_DURATION_SEC
    repositories.set_global_mute(user_id, muted_until)
    return muted_until


def clear_mute_on_message(chat_id, user_id):
    now = int(time.time())
    if repositories.get_mute(chat_id, user_id) > now:
        repositories.clear_mute(chat_id, user_id)
    if repositories.get_global_mute(user_id) > now:
        repositories.clear_global_mute(user_id)
