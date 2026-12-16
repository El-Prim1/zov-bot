import logging
import time

from zovbot.database import repositories
from zovbot.config import MUTE_DURATION_SEC
from zovbot.scheduler import cancel_global_mute_unpin, schedule_global_mute_unpin


logger = logging.getLogger("zazyvala")

GLOBAL_MUTE_CONFIRMATION_TEXT = (
    "Глобальный мьют установлен на 1 час."
)

GLOBAL_MUTE_DISABLED_TEXT = (
    "Глобальный мьют отключён."
)


def pin_global_mute_confirmation(bot, user_id, message, muted_until):
    message_id = getattr(message, "message_id", None)
    if message_id is None:
        logger.warning("Cannot pin global mute confirmation for user %s: no message ID", user_id)
        return

    previous_pin = repositories.get_global_mute_pin(user_id)
    if previous_pin:
        try:
            bot.unpin_chat_message(previous_pin["chat_id"], previous_pin["message_id"])
        except Exception:
            logger.exception("Failed to unpin previous global mute message for user %s", user_id)
        repositories.delete_global_mute_pin(user_id)

    try:
        bot.pin_chat_message(user_id, message_id, disable_notification=True)
    except Exception:
        logger.exception("Failed to pin global mute confirmation for user %s", user_id)
        return

    repositories.set_global_mute_pin(user_id, user_id, message_id, muted_until)
    schedule_global_mute_unpin(bot, user_id, user_id, message_id, muted_until)


def send_global_mute_confirmation(bot, user_id, muted_until):
    try:
        sent = bot.send_message(
            user_id,
            GLOBAL_MUTE_CONFIRMATION_TEXT,
            disable_web_page_preview=True,
        )
    except Exception:
        logger.exception("Failed to send global mute confirmation to %s", user_id)
        return
    pin_global_mute_confirmation(bot, user_id, sent, muted_until)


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


def disable_global_mute(bot, user_id):
    pin = repositories.get_global_mute_pin(user_id)
    if pin:
        try:
            bot.unpin_chat_message(pin["chat_id"], pin["message_id"])
        except Exception:
            logger.exception("Failed to unpin global mute message for user %s", user_id)
        repositories.delete_global_mute_pin(user_id)
    cancel_global_mute_unpin(user_id)
    repositories.clear_global_mute(user_id)
    try:
        bot.send_message(
            user_id,
            GLOBAL_MUTE_DISABLED_TEXT,
            disable_web_page_preview=True,
        )
    except Exception:
        logger.exception("Failed to send global mute disabled notice to %s", user_id)


def clear_mute_on_message(bot, chat_id, user_id):
    repositories.clear_mute(chat_id, user_id)
    if repositories.get_global_mute(user_id) > int(time.time()):
        disable_global_mute(bot, user_id)
