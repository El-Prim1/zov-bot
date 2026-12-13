import sqlite3
import unittest
from contextlib import contextmanager
from unittest.mock import patch

from zovbot.database import db, repositories
from zovbot.services import mute_service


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

        mute_service.clear_mute_on_message(200, 1)
        self.assertTrue(mute_service.is_muted(100, 1))

        mute_service.clear_mute_on_message(100, 1)
        self.assertFalse(mute_service.is_muted(100, 1))

    def test_global_mute_is_cleared_per_chat_after_message(self):
        mute_service.set_global_mute(1)

        self.assertTrue(mute_service.is_muted(100, 1))
        self.assertTrue(mute_service.is_muted(200, 1))

        mute_service.clear_mute_on_message(200, 1)
        self.assertTrue(mute_service.is_muted(100, 1))
        self.assertFalse(mute_service.is_muted(200, 1))

    def test_reapplying_global_mute_resets_chat_exceptions(self):
        mute_service.set_global_mute(1)
        mute_service.clear_mute_on_message(200, 1)

        mute_service.set_global_mute(1)

        self.assertTrue(mute_service.is_muted(100, 1))
        self.assertTrue(mute_service.is_muted(200, 1))


if __name__ == "__main__":
    unittest.main()
