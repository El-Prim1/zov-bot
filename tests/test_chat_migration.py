import sqlite3
import unittest
from contextlib import contextmanager
from unittest.mock import patch

from zovbot.database import db, repositories


class ChatMigrationTests(unittest.TestCase):
    def setUp(self):
        self.connection = sqlite3.connect(":memory:")
        self.connection.row_factory = sqlite3.Row
        self.connection.execute("PRAGMA foreign_keys = ON")
        self.connection_patch = patch.object(db, "get_connection", self.get_connection)
        self.connection_patch.start()
        self.repository_connection_patch = patch.object(
            repositories,
            "get_connection",
            self.get_connection,
        )
        self.repository_connection_patch.start()
        db.create_tables()

    def tearDown(self):
        self.repository_connection_patch.stop()
        self.connection_patch.stop()
        self.connection.close()

    @contextmanager
    def get_connection(self):
        with self.connection:
            yield self.connection

    def test_migration_moves_and_merges_chat_data_idempotently(self):
        with self.get_connection() as connection:
            connection.executemany(
                """
                INSERT INTO users (
                    chat_id, user_id, username, first_name, last_seen, mode, muted_until
                ) VALUES (?, ?, ?, ?, ?, ?, ?)
                """,
                [
                    (100, 1, "old_name", "Old Name", 200, "dm_only", 1500),
                    (100, 2, None, "Second User", 250, "both", 0),
                    (200, 1, "new_name", "New Name", 300, "both", 1700),
                ],
            )
            connection.executemany(
                """
                INSERT INTO convene_cooldown (chat_id, last_convene_at)
                VALUES (?, ?)
                """,
                [(100, 500), (200, 700)],
            )
            connection.executemany(
                """
                INSERT INTO convene_state (chat_id, active, stopped, started_at)
                VALUES (?, ?, ?, ?)
                """,
                [(100, 1, 1, 200), (200, 1, 0, 250)],
            )
            connection.executemany(
                """
                INSERT INTO global_mute_chat_exceptions (user_id, chat_id)
                VALUES (?, ?)
                """,
                [(1, 100), (1, 200)],
            )

        repositories.migrate_chat_id(100, 200)
        repositories.migrate_chat_id(100, 200)

        users = repositories.get_users_for_chat(200)
        self.assertEqual({user["user_id"] for user in users}, {1, 2})
        merged_user = next(user for user in users if user["user_id"] == 1)
        self.assertEqual(merged_user["mode"], "dm_only")
        self.assertEqual(merged_user["muted_until"], 1700)
        self.assertEqual(merged_user["last_seen"], 300)
        self.assertEqual(repositories.get_users_for_chat(100), [])

        self.assertEqual(repositories.get_convene_cooldown(200), 700)
        self.assertEqual(repositories.get_convene_cooldown(100), 0)
        self.assertEqual(
            repositories.get_convene_state(200),
            {"active": 1, "stopped": 1, "started_at": 250},
        )
        self.assertIsNone(repositories.get_convene_state(100))
        self.assertTrue(repositories.is_global_mute_cleared_for_chat(1, 200))
        with self.get_connection() as connection:
            old_exceptions = connection.execute(
                "SELECT COUNT(*) FROM global_mute_chat_exceptions WHERE chat_id = 100"
            ).fetchone()[0]
        self.assertEqual(old_exceptions, 0)

    def test_remove_chat_clears_only_its_chat_scoped_data(self):
        repositories.add_or_update_user(100, 1, None, "User")
        repositories.add_or_update_user(200, 1, None, "User")
        repositories.set_convene_cooldown(100, 500)
        repositories.set_convene_cooldown(200, 700)
        repositories.set_convene_state(100, True, False, 400)
        repositories.set_convene_state(200, True, False, 600)
        repositories.clear_global_mute_for_chat(1, 100)
        repositories.clear_global_mute_for_chat(1, 200)

        repositories.remove_chat(100)

        self.assertEqual(repositories.get_users_for_chat(100), [])
        self.assertEqual(len(repositories.get_users_for_chat(200)), 1)
        self.assertEqual(repositories.get_convene_cooldown(100), 0)
        self.assertEqual(repositories.get_convene_cooldown(200), 700)
        self.assertIsNone(repositories.get_convene_state(100))
        self.assertIsNotNone(repositories.get_convene_state(200))
        self.assertFalse(repositories.is_global_mute_cleared_for_chat(1, 100))
        self.assertTrue(repositories.is_global_mute_cleared_for_chat(1, 200))


if __name__ == "__main__":
    unittest.main()
