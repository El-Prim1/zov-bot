import logging
import random
import time
from datetime import datetime
from zoneinfo import ZoneInfo

from apscheduler.jobstores.base import JobLookupError
from apscheduler.schedulers.background import BackgroundScheduler
from telebot import apihelper

from zovbot.config import WEEKLY_REMINDER_DAY, WEEKLY_REMINDER_HOUR, SCHEDULER_TIMEZONE
from zovbot.database import repositories
from zovbot.keyboards import settings_keyboard
from zovbot.services.settings_service import build_settings_text


logger = logging.getLogger("zazyvala")

_scheduler = None


def _unpin_global_mute(bot, user_id, chat_id, message_id):
    pin = repositories.get_global_mute_pin(user_id)
    if not pin or pin["message_id"] != message_id:
        return
    try:
        bot.unpin_chat_message(chat_id, message_id)
    except apihelper.ApiTelegramException as exc:
        logger.warning("Failed to unpin global mute message for user %s: %s", user_id, exc)
    except Exception:
        logger.exception("Unexpected error unpinning global mute message for user %s", user_id)
    repositories.delete_global_mute_pin(user_id)


def schedule_global_mute_unpin(bot, user_id, chat_id, message_id, muted_until):
    if _scheduler is None or not _scheduler.running:
        logger.warning(
            "Scheduler is not running; global mute pin for user %s will be restored on restart",
            user_id,
        )
        return
    _scheduler.add_job(
        _unpin_global_mute,
        "date",
        run_date=datetime.fromtimestamp(muted_until, tz=ZoneInfo(SCHEDULER_TIMEZONE)),
        args=[bot, user_id, chat_id, message_id],
        id="global_mute_unpin:{0}".format(user_id),
        replace_existing=True,
    )


def cancel_global_mute_unpin(user_id):
    if _scheduler is None or not _scheduler.running:
        return
    try:
        _scheduler.remove_job("global_mute_unpin:{0}".format(user_id))
    except JobLookupError:
        pass
    except Exception:
        logger.exception("Failed to cancel global mute unpin job for user %s", user_id)


def _restore_global_mute_pins(bot):
    now = int(time.time())
    for pin in repositories.get_pending_global_mute_pins():
        if pin["muted_until"] <= now:
            _unpin_global_mute(
                bot,
                pin["user_id"],
                pin["chat_id"],
                pin["message_id"],
            )
        else:
            schedule_global_mute_unpin(
                bot,
                pin["user_id"],
                pin["chat_id"],
                pin["message_id"],
                pin["muted_until"],
            )


def _send_weekly_reminders(bot):
    for user_id in repositories.get_dm_user_ids():
        chats = repositories.get_user_chats(user_id)
        if not chats:
            continue
        text = build_settings_text(user_id, bot)
        if not text:
            continue
        try:
            bot.send_message(
                user_id,
                text,
                reply_markup=settings_keyboard(chats),
                disable_web_page_preview=True,
            )
        except apihelper.ApiTelegramException as exc:
            logger.error("Weekly reminder failed for user %s: %s", user_id, exc)
        except Exception:
            logger.exception("Unexpected weekly reminder error for user %s", user_id)
        time.sleep(random.uniform(0.3, 0.8))


def start_scheduler(bot):
    global _scheduler
    scheduler = BackgroundScheduler(timezone=ZoneInfo(SCHEDULER_TIMEZONE))
    _scheduler = scheduler
    weekday = {
        "monday": "mon",
        "tuesday": "tue",
        "wednesday": "wed",
        "thursday": "thu",
        "friday": "fri",
        "saturday": "sat",
        "sunday": "sun",
    }.get(WEEKLY_REMINDER_DAY.lower(), WEEKLY_REMINDER_DAY)
    scheduler.add_job(
        _send_weekly_reminders,
        "cron",
        day_of_week=weekday,
        hour=WEEKLY_REMINDER_HOUR,
        minute=0,
        args=[bot],
    )
    scheduler.start()
    _restore_global_mute_pins(bot)
    logger.info("Scheduler started with timezone %s", SCHEDULER_TIMEZONE)
    return scheduler


def stop_scheduler(scheduler):
    global _scheduler
    if scheduler:
        try:
            scheduler.shutdown(wait=True)
            logger.info("Scheduler stopped")
        except Exception:
            logger.exception("Error stopping scheduler")
    _scheduler = None
