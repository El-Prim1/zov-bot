import logging
import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from telebot import TeleBot

from zazyvala.config import BOT_TOKEN
from zazyvala.database.db import create_tables
from zazyvala.handlers.callbacks import register_callbacks
from zazyvala.handlers.dm_handlers import register_dm_handlers
from zazyvala.handlers.group_handlers import register_group_handlers
from zazyvala.scheduler import start_scheduler
from zazyvala.utils.logger import setup_logger

logger = setup_logger()


def main():
    if not BOT_TOKEN:
        logger.error("BOT_TOKEN is not set")
        sys.exit("BOT_TOKEN is not set in .env")

    create_tables()
    bot = TeleBot(BOT_TOKEN)
    register_group_handlers(bot)
    register_dm_handlers(bot)
    register_callbacks(bot)
    start_scheduler(bot)
    logger.info("Zazyvala bot started")
    bot.infinity_polling(skip_pending=True)


if __name__ == "__main__":
    main()
