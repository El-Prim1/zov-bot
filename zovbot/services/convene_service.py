import logging
import random
import time

from telebot import apihelper

from zovbot.config import (
    CHUNK_SIZE,
    CHUNK_DELAY_MIN,
    CHUNK_DELAY_MAX,
    CONVENE_COOLDOWN_SEC,
)
from zovbot.database import repositories
from zovbot.services.mute_service import is_muted
from zovbot.services.notify_service import send_dm
from zovbot.utils.helpers import build_convene_text, format_mention, is_admin


logger = logging.getLogger("zazyvala")


def _is_flood_wait(exc):
    text = str(exc).lower()
    return "flood" in text or "retry after" in text or "too many requests" in text


def _extract_retry_after(exc):
    import re

    match = re.search(r"retry.?after.?([0-9]+)", str(exc), re.IGNORECASE)
    if match:
        return int(match.group(1))
    return 30


def stop_convene(chat_id, bot, user_id):
    if not is_admin(bot, chat_id, user_id):
        return "admin"
    chat_state = repositories.get_convene_state(chat_id)
    if not chat_state or not chat_state["active"]:
        return "inactive"
    repositories.update_convene_state(chat_id, stopped=True)
    return "stopped"


def convene(bot, message, reason=None):
    chat_id = message.chat.id
    user_id = message.from_user.id

    if message.chat.type == "private":
        try:
            bot.reply_to(message, "Созыв работает только в группах")
        except Exception:
            logger.exception("Failed to send private convene error")
        return

    if not is_admin(bot, chat_id, user_id):
        try:
            bot.reply_to(message, "Созыв доступен только администраторам и владельцу чата")
        except Exception:
            logger.exception("Failed to send admin error")
        return

    now = int(time.time())
    last_convene_at = repositories.get_convene_cooldown(chat_id)
    if now - last_convene_at < CONVENE_COOLDOWN_SEC:
        remaining = CONVENE_COOLDOWN_SEC - (now - last_convene_at)
        try:
            bot.reply_to(message, "Подождите, следующий созыв доступен через {0} секунд".format(remaining))
        except Exception:
            logger.exception("Failed to send cooldown error")
        return

    repositories.set_convene_cooldown(chat_id, now)
    started_at = int(time.time())
    repositories.set_convene_state(chat_id, True, False, started_at)
    all_users = repositories.get_users_for_chat(chat_id)
    group_users = [
        user
        for user in all_users
        if not is_muted(chat_id, user["user_id"])
        and user["mode"] != "dm_only"
    ]
    dm_users = [
        user
        for user in all_users
        if not is_muted(chat_id, user["user_id"])
        and user["mode"] != "chat_only"
    ]

    logger.info(
        "Convene call by user %s in chat %s, database count %s",
        user_id,
        chat_id,
        repositories.get_user_count(chat_id),
    )

    if not group_users:
        try:
            bot.send_message(
                chat_id,
                "Некого звать: у всех включена пауза или режим «Только в личных сообщениях»",
                disable_web_page_preview=True,
            )
        except Exception:
            logger.exception("Failed to send empty convene result")
        repositories.update_convene_state(chat_id, active=False)
    else:
        chunks = [
            group_users[index:index + CHUNK_SIZE]
            for index in range(0, len(group_users), CHUNK_SIZE)
        ]

        for chunk in chunks:
            chat_state = repositories.get_convene_state(chat_id)
            if chat_state and chat_state["stopped"]:
                try:
                    bot.send_message(chat_id, "Созыв остановлен")
                except Exception:
                    logger.exception("Failed to send stopped message")
                repositories.update_convene_state(chat_id, active=False)
                return

            text = build_convene_text(
                reason,
                [format_mention(user) for user in chunk],
            )
            sent = False
            while not sent:
                try:
                    bot.send_message(
                        chat_id,
                        text,
                        parse_mode="HTML",
                        disable_web_page_preview=True,
                    )
                    logger.info("Sent convene chunk to chat %s, size %s", chat_id, len(chunk))
                    sent = True
                except apihelper.ApiTelegramException as exc:
                    if _is_flood_wait(exc):
                        retry_after = _extract_retry_after(exc)
                        logger.warning(
                            "FloodWait in chat %s: retry after %s sec",
                            chat_id,
                            retry_after,
                        )
                        try:
                            bot.send_message(
                                chat_id,
                                "Telegram просит подождать {0} секунд, продолжаю...".format(
                                    retry_after
                                ),
                            )
                        except Exception:
                            logger.exception("Failed to send FloodWait notice")
                        time.sleep(retry_after)
                        continue
                    error_text = str(exc).lower()
                    if "user" in error_text and (
                        "not found" in error_text
                        or "kicked" in error_text
                        or "deactivated" in error_text
                    ):
                        for user in chunk:
                            repositories.remove_user(chat_id, user["user_id"])
                        logger.exception("Removed unavailable users from chat %s", chat_id)
                        sent = True
                    else:
                        logger.exception("Failed to send convene chunk")
                        sent = True
                except Exception:
                    logger.exception("Unexpected error sending convene chunk")
                    sent = True

            time.sleep(random.uniform(CHUNK_DELAY_MIN, CHUNK_DELAY_MAX))

        repositories.update_convene_state(chat_id, active=False)
    send_dm(
        bot,
        chat_id,
        message.chat.title or str(chat_id),
        reason,
        dm_users,
    )
