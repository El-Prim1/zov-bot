import logging
import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from telebot import TeleBot

from zovbot.config import BOT_TOKEN
from zovbot.database.db import create_tables
from zovbot.handlers.callbacks import register_callbacks
from zovbot.handlers.dm_handlers import register_dm_handlers
from zovbot.handlers.group_handlers import register_group_handlers
from zovbot.scheduler import start_scheduler, stop_scheduler
from zovbot.utils.logger import setup_logger

logger = setup_logger()


def main():
    if not BOT_TOKEN:
        logger.error("BOT_TOKEN is not set")
        sys.exit(1)

    create_tables()
    bot = TeleBot(BOT_TOKEN)
    register_group_handlers(bot)
    register_dm_handlers(bot)
    register_callbacks(bot)
    scheduler = start_scheduler(bot)
    logger.info("Zazyvala bot started")
    
    try:
        bot.infinity_polling(skip_pending=True)
    except KeyboardInterrupt:
        logger.info("Bot stopped by user")
    finally:
        stop_scheduler(scheduler)


if __name__ == "__main__":
    main()
