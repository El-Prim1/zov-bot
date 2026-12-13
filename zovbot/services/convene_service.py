import logging
import random
import re
import time

from telebot import apihelper

from zovbot.config import (
    CHUNK_SIZE,
    CHUNK_DELAY_MIN,
    CHUNK_DELAY_MAX,
    CONVENE_COOLDOWN_SEC,
    MAX_SEND_RETRIES,
    SEND_TIMEOUT_SEC,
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
    """Extract retry_after value from Telegram API exception.
    
    Telegram API can return retry_after in various formats:
    - "Retry after 30 seconds"
    - "retry_after: 30"
    - "Flood wait: 30"
    - JSON response with retry_after field
    """
    error_text = str(exc)
    
    # Try to extract from JSON response if available
    try:
        import json
        # Try to find JSON in error message
        json_match = re.search(r'\{[^}]+\}', error_text)
        if json_match:
            data = json.loads(json_match.group())
            if "parameters" in data and "retry_after" in data["parameters"]:
                return int(data["parameters"]["retry_after"])
            if "retry_after" in data:
                return int(data["retry_after"])
    except (json.JSONDecodeError, KeyError, ValueError):
        pass
    
    # Try various regex patterns
    patterns = [
        r"retry.?after.?[:\s]+([0-9]+)",
        r"retry_after[\"']?\s*[:=]\s*([0-9]+)",
        r"flood.?wait[\"']?\s*[:\s]+([0-9]+)",
        r"wait[\"']?\s*[:\s]+([0-9]+)",
    ]
    
    for pattern in patterns:
        match = re.search(pattern, error_text, re.IGNORECASE)
        if match:
            try:
                return int(match.group(1))
            except ValueError:
                continue
    
    # Default fallback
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
            retry_count = 0
            start_time = time.time()
            
            while not sent and retry_count < MAX_SEND_RETRIES:
                # Check timeout
                if time.time() - start_time > SEND_TIMEOUT_SEC:
                    logger.error(
                        "Send timeout for chat %s after %s seconds, %s retries",
                        chat_id,
                        SEND_TIMEOUT_SEC,
                        retry_count,
                    )
                    break
                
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
                        # Cap retry_after to prevent excessive waiting
                        retry_after = min(retry_after, SEND_TIMEOUT_SEC)
                        logger.warning(
                            "FloodWait in chat %s: retry after %s sec (capped to %s)",
                            chat_id,
                            retry_after,
                            SEND_TIMEOUT_SEC,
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
                        # Try to extract specific user_id from error
                        unavailable_user_id = None
                        user_id_match = re.search(r'user[_\s]?id["\']?\s*[:=]\s*([0-9]+)', error_text)
                        if user_id_match:
                            try:
                                unavailable_user_id = int(user_id_match.group(1))
                            except ValueError:
                                pass
                        
                        if unavailable_user_id:
                            # Remove only the specific unavailable user
                            repositories.remove_user(chat_id, unavailable_user_id)
                            logger.warning(
                                "Removed unavailable user %s from chat %s",
                                unavailable_user_id,
                                chat_id,
                            )
                            # Try to resend without this user if chunk has multiple users
                            if len(chunk) > 1:
                                remaining_users = [
                                    u for u in chunk 
                                    if u["user_id"] != unavailable_user_id
                                ]
                                if remaining_users:
                                    text = build_convene_text(
                                        reason,
                                        [format_mention(user) for user in remaining_users],
                                    )
                                    # Check if we've reached max retries
                                    if retry_count + 1 >= MAX_SEND_RETRIES:
                                        logger.error(
                                            "Max retries reached for chat %s after removing user %s, "
                                            "sending remaining users without retry",
                                            chat_id,
                                            unavailable_user_id,
                                        )
                                        try:
                                            bot.send_message(
                                                chat_id,
                                                text,
                                                parse_mode="HTML",
                                                disable_web_page_preview=True,
                                            )
                                            sent = True
                                        except Exception:
                                            logger.exception(
                                                "Final send failed for chat %s", chat_id
                                            )
                                            sent = True
                                    else:
                                        # Increment retry count and continue to retry with new text
                                        retry_count += 1
                                        continue
                        else:
                            # Couldn't identify specific user, log and skip chunk
                            logger.warning(
                                "User unavailable error in chat %s, but couldn't identify specific user: %s",
                                chat_id,
                                error_text,
                            )
                        
                        sent = True
                    else:
                        logger.exception("Failed to send convene chunk")
                        sent = True
                except Exception:
                    logger.exception("Unexpected error sending convene chunk")
                    sent = True
                
                retry_count += 1
                if not sent and retry_count < MAX_SEND_RETRIES:
                    time.sleep(random.uniform(1.0, 2.0))
            
            if not sent:
                logger.error(
                    "Failed to send convene chunk to chat %s after %s retries",
                    chat_id,
                    retry_count,
                )

            time.sleep(random.uniform(CHUNK_DELAY_MIN, CHUNK_DELAY_MAX))

        repositories.update_convene_state(chat_id, active=False)
    send_dm(
        bot,
        chat_id,
        message.chat.title or str(chat_id),
        reason,
        dm_users,
    )
