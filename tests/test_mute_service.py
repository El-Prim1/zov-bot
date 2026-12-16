import sqlite3
import unittest
from contextlib import contextmanager
from types import SimpleNamespace
from unittest.mock import patch

from zovbot.database import db, repositories
from zovbot.services import mute_service


class FakeBot:
    def __init__(self):
        self.sent = []
        self.unpinned = []

    def send_message(self, chat_id, text, **kwargs):
        self.sent.append((chat_id, text, kwargs))
        return SimpleNamespace(message_id=1)

    def unpin_chat_message(self, chat_id, message_id=None, **kwargs):
        self.unpinned.append((chat_id, message_id, kwargs))


class MuteServiceTests(unittest.TestCase):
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
        repositories.add_or_update_user(100, 1, None, "User")
        repositories.add_or_update_user(200, 1, None, "User")
        self.time_patch = patch.object(mute_service.time, "time", return_value=1000)
        self.time_patch.start()
        self.bot = FakeBot()

    def tearDown(self):
        self.time_patch.stop()
        self.repository_connection_patch.stop()
        self.connection_patch.stop()
        self.connection.close()

    @contextmanager
    def get_connection(self):
        with self.connection:
            yield self.connection

    def test_per_chat_mute_clears_only_when_user_messages_in_that_chat(self):
        mute_service.set_per_chat_mute(100, 1)

        self.assertTrue(mute_service.is_muted(100, 1))
        self.assertFalse(mute_service.is_muted(200, 1))

        mute_service.clear_mute_on_message(self.bot, 200, 1)
        self.assertTrue(mute_service.is_muted(100, 1))

        mute_service.clear_mute_on_message(self.bot, 100, 1)
        self.assertFalse(mute_service.is_muted(100, 1))

    def test_message_disables_global_mute_everywhere(self):
        mute_service.set_global_mute(1)

        self.assertTrue(mute_service.is_muted(100, 1))
        self.assertTrue(mute_service.is_muted(200, 1))

        mute_service.clear_mute_on_message(self.bot, 200, 1)

        self.assertFalse(mute_service.is_muted(100, 1))
        self.assertFalse(mute_service.is_muted(200, 1))
        self.assertEqual(repositories.get_global_mute(1), 0)
        self.assertEqual(len(self.bot.sent), 1)
        self.assertIn("Глобальный мьют отключён", self.bot.sent[0][1])

    def test_message_unpins_global_mute_confirmation(self):
        mute_service.set_global_mute(1)
        repositories.set_global_mute_pin(1, 1, 777, 4600)

        mute_service.clear_mute_on_message(self.bot, 100, 1)

        self.assertEqual(self.bot.unpinned, [(1, 777, {})])
        self.assertIsNone(repositories.get_global_mute_pin(1))
        self.assertEqual(len(self.bot.sent), 1)

    def test_reapplying_global_mute_after_disable(self):
        mute_service.set_global_mute(1)
        mute_service.clear_mute_on_message(self.bot, 200, 1)

        mute_service.set_global_mute(1)

        self.assertTrue(mute_service.is_muted(100, 1))
        self.assertTrue(mute_service.is_muted(200, 1))


if __name__ == "__main__":
    unittest.main()
