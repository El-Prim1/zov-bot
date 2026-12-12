import os

from dotenv import load_dotenv


load_dotenv()

BOT_TOKEN = os.getenv("BOT_TOKEN")
DB_PATH = "users.db"
CHUNK_SIZE = 5
CHUNK_DELAY_MIN = 1.0
CHUNK_DELAY_MAX = 2.0
CONVENE_COOLDOWN_SEC = 60
MUTE_DURATION_SEC = 3600
WEEKLY_REMINDER_DAY = "monday"
WEEKLY_REMINDER_HOUR = 10
