import time

from zovbot.database.db import get_connection


def add_or_update_user(chat_id, user_id, username, first_name):
    with get_connection() as connection:
        connection.execute(
            """
            INSERT INTO users (
                chat_id, user_id, username, first_name, last_seen, mode, muted_until
            ) VALUES (?, ?, ?, ?, ?, 'both', 0)
            ON CONFLICT(chat_id, user_id) DO UPDATE SET
                username = excluded.username,
                first_name = excluded.first_name,
                last_seen = excluded.last_seen
            """,
            (chat_id, user_id, username or None, first_name, int(time.time())),
        )


def remove_user(chat_id, user_id):
    with get_connection() as connection:
        connection.execute(
            "DELETE FROM users WHERE chat_id = ? AND user_id = ?",
            (chat_id, user_id),
        )


def remove_chat(chat_id):
    with get_connection() as connection:
        connection.execute("DELETE FROM users WHERE chat_id = ?", (chat_id,))
        connection.execute(
            "DELETE FROM convene_cooldown WHERE chat_id = ?",
            (chat_id,),
        )
        connection.execute(
            "DELETE FROM convene_state WHERE chat_id = ?",
            (chat_id,),
        )
        connection.execute(
            "DELETE FROM global_mute_chat_exceptions WHERE chat_id = ?",
            (chat_id,),
        )


def migrate_chat_id(old_chat_id, new_chat_id):
    if old_chat_id == new_chat_id:
        return

    with get_connection() as connection:
        connection.execute(
            """
            INSERT INTO users (
                chat_id, user_id, username, first_name, last_seen, mode, muted_until
            )
            SELECT ?, user_id, username, first_name, last_seen, mode, muted_until
            FROM users
            WHERE chat_id = ?
            ON CONFLICT(chat_id, user_id) DO UPDATE SET
                username = COALESCE(users.username, excluded.username),
                first_name = CASE
                    WHEN excluded.last_seen > users.last_seen
                    THEN excluded.first_name
                    ELSE users.first_name
                END,
                last_seen = MAX(users.last_seen, excluded.last_seen),
                mode = CASE
                    WHEN users.mode = 'both' THEN excluded.mode
                    ELSE users.mode
                END,
                muted_until = MAX(users.muted_until, excluded.muted_until)
            """,
            (new_chat_id, old_chat_id),
        )
        connection.execute(
            "DELETE FROM users WHERE chat_id = ?",
            (old_chat_id,),
        )
        connection.execute(
            """
            INSERT INTO convene_cooldown (chat_id, last_convene_at)
            SELECT ?, last_convene_at
            FROM convene_cooldown
            WHERE chat_id = ?
            ON CONFLICT(chat_id) DO UPDATE SET
                last_convene_at = MAX(
                    convene_cooldown.last_convene_at,
                    excluded.last_convene_at
                )
            """,
            (new_chat_id, old_chat_id),
        )
        connection.execute(
            "DELETE FROM convene_cooldown WHERE chat_id = ?",
            (old_chat_id,),
        )
        connection.execute(
            """
            INSERT INTO convene_state (chat_id, active, stopped, started_at)
            SELECT ?, active, stopped, started_at
            FROM convene_state
            WHERE chat_id = ?
            ON CONFLICT(chat_id) DO UPDATE SET
                active = MAX(convene_state.active, excluded.active),
                stopped = MAX(convene_state.stopped, excluded.stopped),
                started_at = CASE
                    WHEN convene_state.active = 1 THEN convene_state.started_at
                    ELSE excluded.started_at
                END
            """,
            (new_chat_id, old_chat_id),
        )
        connection.execute(
            "DELETE FROM convene_state WHERE chat_id = ?",
            (old_chat_id,),
        )
        connection.execute(
            """
            INSERT OR IGNORE INTO global_mute_chat_exceptions (user_id, chat_id)
            SELECT user_id, ?
            FROM global_mute_chat_exceptions
            WHERE chat_id = ?
            """,
            (new_chat_id, old_chat_id),
        )
        connection.execute(
            "DELETE FROM global_mute_chat_exceptions WHERE chat_id = ?",
            (old_chat_id,),
        )


def get_users_for_chat(chat_id):
    with get_connection() as connection:
        rows = connection.execute(
            """
            SELECT chat_id, user_id, username, first_name, last_seen, mode, muted_until
            FROM users
            WHERE chat_id = ?
            ORDER BY last_seen ASC, user_id ASC
            """,
            (chat_id,),
        ).fetchall()
    return [dict(row) for row in rows]


def get_user_chats(user_id):
    with get_connection() as connection:
        rows = connection.execute(
            """
            SELECT chat_id, mode, muted_until
            FROM users
            WHERE user_id = ?
            ORDER BY chat_id ASC
            """,
            (user_id,),
        ).fetchall()
    return [dict(row) for row in rows]


def get_user_count(chat_id):
    with get_connection() as connection:
        return connection.execute(
            "SELECT COUNT(*) FROM users WHERE chat_id = ?",
            (chat_id,),
        ).fetchone()[0]


def set_user_mode(chat_id, user_id, mode):
    with get_connection() as connection:
        connection.execute(
            "UPDATE users SET mode = ? WHERE chat_id = ? AND user_id = ?",
            (mode, chat_id, user_id),
        )


def get_user_mode(chat_id, user_id):
    with get_connection() as connection:
        row = connection.execute(
            "SELECT mode FROM users WHERE chat_id = ? AND user_id = ?",
            (chat_id, user_id),
        ).fetchone()
    return row["mode"] if row else "both"


def set_mute(chat_id, user_id, muted_until):
    with get_connection() as connection:
        connection.execute(
            "UPDATE users SET muted_until = ? WHERE chat_id = ? AND user_id = ?",
            (muted_until, chat_id, user_id),
        )


def get_mute(chat_id, user_id):
    with get_connection() as connection:
        row = connection.execute(
            "SELECT muted_until FROM users WHERE chat_id = ? AND user_id = ?",
            (chat_id, user_id),
        ).fetchone()
    return row["muted_until"] if row else 0


def clear_mute(chat_id, user_id):
    set_mute(chat_id, user_id, 0)


def set_global_mute(user_id, muted_until):
    with get_connection() as connection:
        connection.execute(
            """
            INSERT INTO global_mutes (user_id, muted_until)
            VALUES (?, ?)
            ON CONFLICT(user_id) DO UPDATE SET muted_until = excluded.muted_until
            """,
            (user_id, muted_until),
        )
        connection.execute(
            "DELETE FROM global_mute_chat_exceptions WHERE user_id = ?",
            (user_id,),
        )


def get_global_mute(user_id):
    with get_connection() as connection:
        row = connection.execute(
            "SELECT muted_until FROM global_mutes WHERE user_id = ?",
            (user_id,),
        ).fetchone()
    return row["muted_until"] if row else 0


def clear_global_mute(user_id):
    with get_connection() as connection:
        connection.execute(
            "DELETE FROM global_mutes WHERE user_id = ?",
            (user_id,),
        )
        connection.execute(
            "DELETE FROM global_mute_chat_exceptions WHERE user_id = ?",
            (user_id,),
        )


def clear_global_mute_for_chat(user_id, chat_id):
    with get_connection() as connection:
        connection.execute(
            """
            INSERT OR IGNORE INTO global_mute_chat_exceptions (user_id, chat_id)
            VALUES (?, ?)
            """,
            (user_id, chat_id),
        )


def is_global_mute_cleared_for_chat(user_id, chat_id):
    with get_connection() as connection:
        row = connection.execute(
            """
            SELECT 1
            FROM global_mute_chat_exceptions
            WHERE user_id = ? AND chat_id = ?
            """,
            (user_id, chat_id),
        ).fetchone()
    return row is not None


def set_global_mute_pin(user_id, chat_id, message_id, muted_until):
    with get_connection() as connection:
        connection.execute(
            """
            INSERT INTO global_mute_pins (user_id, chat_id, message_id, muted_until)
            VALUES (?, ?, ?, ?)
            ON CONFLICT(user_id) DO UPDATE SET
                chat_id = excluded.chat_id,
                message_id = excluded.message_id,
                muted_until = excluded.muted_until
            """,
            (user_id, chat_id, message_id, muted_until),
        )


def get_global_mute_pin(user_id):
    with get_connection() as connection:
        row = connection.execute(
            """
            SELECT chat_id, message_id, muted_until
            FROM global_mute_pins
            WHERE user_id = ?
            """,
            (user_id,),
        ).fetchone()
    return dict(row) if row else None


def get_pending_global_mute_pins():
    with get_connection() as connection:
        rows = connection.execute(
            "SELECT user_id, chat_id, message_id, muted_until FROM global_mute_pins"
        ).fetchall()
    return [dict(row) for row in rows]


def delete_global_mute_pin(user_id):
    with get_connection() as connection:
        connection.execute(
            "DELETE FROM global_mute_pins WHERE user_id = ?",
            (user_id,),
        )


def add_dm_user(user_id):
    with get_connection() as connection:
        connection.execute(
            """
            INSERT INTO dm_users (user_id, dm_enabled)
            VALUES (?, 1)
            ON CONFLICT(user_id) DO UPDATE SET dm_enabled = 1
            """,
            (user_id,),
        )


def get_dm_user_ids():
    with get_connection() as connection:
        rows = connection.execute(
            "SELECT user_id FROM dm_users"
        ).fetchall()
    return [row["user_id"] for row in rows]


def get_convene_cooldown(chat_id):
    with get_connection() as connection:
        row = connection.execute(
            "SELECT last_convene_at FROM convene_cooldown WHERE chat_id = ?",
            (chat_id,),
        ).fetchone()
    return row["last_convene_at"] if row else 0


def set_convene_cooldown(chat_id, last_convene_at):
    with get_connection() as connection:
        connection.execute(
            """
            INSERT INTO convene_cooldown (chat_id, last_convene_at)
            VALUES (?, ?)
            ON CONFLICT(chat_id) DO UPDATE SET
                last_convene_at = excluded.last_convene_at
            """,
            (chat_id, last_convene_at),
        )


def get_convene_state(chat_id):
    with get_connection() as connection:
        row = connection.execute(
            "SELECT active, stopped, started_at FROM convene_state WHERE chat_id = ?",
            (chat_id,),
        ).fetchone()
    return dict(row) if row else None


def set_convene_state(chat_id, active, stopped, started_at):
    with get_connection() as connection:
        connection.execute(
            """
            INSERT INTO convene_state (chat_id, active, stopped, started_at)
            VALUES (?, ?, ?, ?)
            ON CONFLICT(chat_id) DO UPDATE SET
                active = excluded.active,
                stopped = excluded.stopped,
                started_at = excluded.started_at
            """,
            (chat_id, int(active), int(stopped), started_at),
        )


def update_convene_state(chat_id, active=None, stopped=None):
    with get_connection() as connection:
        if active is not None:
            connection.execute(
                "UPDATE convene_state SET active = ? WHERE chat_id = ?",
                (int(active), chat_id),
            )
        if stopped is not None:
            connection.execute(
                "UPDATE convene_state SET stopped = ? WHERE chat_id = ?",
                (int(stopped), chat_id),
            )
