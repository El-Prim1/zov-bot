import logging
import random
import time
from zoneinfo import ZoneInfo

from apscheduler.schedulers.background import BackgroundScheduler
from telebot import apihelper

from zovbot.config import WEEKLY_REMINDER_DAY, WEEKLY_REMINDER_HOUR, SCHEDULER_TIMEZONE
from zovbot.database import repositories
from zovbot.keyboards import settings_keyboard
from zovbot.services.settings_service import build_settings_text


logger = logging.getLogger("zazyvala")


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
    scheduler = BackgroundScheduler(timezone=ZoneInfo(SCHEDULER_TIMEZONE))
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
    logger.info("Scheduler started with timezone %s", SCHEDULER_TIMEZONE)
    return scheduler


def stop_scheduler(scheduler):
    if scheduler:
        try:
            scheduler.shutdown(wait=True)
            logger.info("Scheduler stopped")
        except Exception:
            logger.exception("Error stopping scheduler")
