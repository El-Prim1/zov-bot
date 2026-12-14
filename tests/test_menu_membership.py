import sqlite3
import unittest
from contextlib import contextmanager
from types import SimpleNamespace
from unittest.mock import patch

from requests.exceptions import ConnectionError
from telebot import apihelper

from zovbot.database import db, repositories
from zovbot.handlers.dm_handlers import _remove_departed_user_chats


class MenuMembershipTests(unittest.TestCase):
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
        for chat_id in (100, 200, 300, 400):
            repositories.add_or_update_user(chat_id, 1, None, "User")

    def tearDown(self):
        self.repository_connection_patch.stop()
        self.connection_patch.stop()
        self.connection.close()

    @contextmanager
    def get_connection(self):
        with self.connection:
            yield self.connection

    def test_menu_prunes_only_explicitly_departed_memberships(self):
        api_error = apihelper.ApiTelegramException(
            "getChatMember",
            None,
            {"error_code": 400, "description": "temporary API failure"},
        )

        class FakeBot:
            def get_chat_member(self, chat_id, user_id):
                result = {
                    100: "left",
                    200: "kicked",
                    300: "member",
                    400: api_error,
                }[chat_id]
                if isinstance(result, Exception):
                    raise result
                return SimpleNamespace(status=result)

        _remove_departed_user_chats(FakeBot(), 1)

        remaining_chat_ids = {
            chat["chat_id"] for chat in repositories.get_user_chats(1)
        }
        self.assertEqual(remaining_chat_ids, {300, 400})

    def test_menu_keeps_membership_when_request_fails(self):
        class FakeBot:
            def get_chat_member(self, chat_id, user_id):
                raise ConnectionError("network unavailable")

        _remove_departed_user_chats(FakeBot(), 1)

        self.assertEqual(len(repositories.get_user_chats(1)), 4)


if __name__ == "__main__":
    unittest.main()
