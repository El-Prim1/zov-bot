import sqlite3
from pathlib import Path

from zovbot.config import DB_PATH


def get_connection():
    db_file = Path(__file__).resolve().parents[2] / DB_PATH
    db_file.parent.mkdir(parents=True, exist_ok=True)
    connection = sqlite3.connect(str(db_file), timeout=30)
    connection.row_factory = sqlite3.Row
    connection.execute("PRAGMA foreign_keys = ON")
    return connection


def create_tables():
    with get_connection() as connection:
        connection.executescript(
            """
            CREATE TABLE IF NOT EXISTS users (
                chat_id INTEGER NOT NULL,
                user_id INTEGER NOT NULL,
                username TEXT,
                first_name TEXT NOT NULL,
                last_seen INTEGER NOT NULL,
                mode TEXT NOT NULL DEFAULT 'both',
                muted_until INTEGER NOT NULL DEFAULT 0,
                PRIMARY KEY (chat_id, user_id)
            );

            CREATE INDEX IF NOT EXISTS idx_users_chat_id ON users(chat_id);

            CREATE TABLE IF NOT EXISTS global_mutes (
                user_id INTEGER PRIMARY KEY,
                muted_until INTEGER NOT NULL
            );

            CREATE TABLE IF NOT EXISTS global_mute_chat_exceptions (
                user_id INTEGER NOT NULL,
                chat_id INTEGER NOT NULL,
                PRIMARY KEY (user_id, chat_id)
            );

            CREATE TABLE IF NOT EXISTS dm_users (
                user_id INTEGER PRIMARY KEY,
                dm_enabled INTEGER NOT NULL DEFAULT 1
            );

            CREATE TABLE IF NOT EXISTS convene_cooldown (
                chat_id INTEGER PRIMARY KEY,
                last_convene_at INTEGER NOT NULL
            );

            CREATE TABLE IF NOT EXISTS convene_state (
                chat_id INTEGER PRIMARY KEY,
                active INTEGER NOT NULL DEFAULT 1,
                stopped INTEGER NOT NULL DEFAULT 0,
                started_at INTEGER NOT NULL
            );

            CREATE TABLE IF NOT EXISTS global_mute_pins (
                user_id INTEGER PRIMARY KEY,
                chat_id INTEGER NOT NULL,
                message_id INTEGER NOT NULL,
                muted_until INTEGER NOT NULL
            );
            """
        )
