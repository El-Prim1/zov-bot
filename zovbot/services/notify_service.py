import random
import time
import logging

from telebot import apihelper

from zazyvala.database import repositories
from zazyvala.keyboards import convene_dm_keyboard


logger = logging.getLogger("zazyvala")


def decide_who_gets_dm(chat_id, user_id):
    from zazyvala.services.mute_service import is_muted

    if is_muted(chat_id, user_id):
        return False
    mode = repositories.get_user_mode(chat_id, user_id)
    return mode in ("both", "dm_only") and user_id in repositories.get_dm_user_ids()


def build_dm_text(chat_title, reason):
    if reason:
        return 'Тебя зовут в чате «{0}»:\nПричина: {1}'.format(chat_title, reason)
    return 'Тебя зовут в чате «{0}»'.format(chat_title)


def send_dm(bot, chat_id, chat_title, reason, users):
    for user in users:
        user_id = user["user_id"]
        if not decide_who_gets_dm(chat_id, user_id):
            continue
        text = build_dm_text(chat_title, reason)
        try:
            bot.send_message(
                user_id,
                text,
                reply_markup=convene_dm_keyboard(chat_id),
                disable_web_page_preview=True,
            )
        except apihelper.ApiTelegramException as exc:
            error_text = str(exc)
            logger.error("DM failed for user %s: %s", user_id, error_text)
            if "blocked" in error_text.lower():
                continue
            continue
        except Exception:
            logger.exception("Unexpected error sending DM to user %s", user_id)
        time.sleep(random.uniform(0.3, 0.8))
