import logging

from requests.exceptions import RequestException
from telebot import apihelper, types

from zovbot.database import repositories
from zovbot.keyboards import (
    chats_menu_keyboard,
    main_menu_keyboard,
    settings_placeholder_keyboard,
)
from zovbot.services.settings_service import (
    build_chats_menu_text,
    build_main_menu_text,
    get_user_chats_with_titles,
    SETTINGS_TEXT,
)
from zovbot.services.mute_service import (
    GLOBAL_MUTE_CONFIRMATION_TEXT,
    pin_global_mute_confirmation,
    set_global_mute,
)


logger = logging.getLogger("zazyvala")


COMMANDS_TEXT = (
    "Команды в личных сообщениях:\n"
    "/start — главное меню\n"
    "/menu — главное меню\n"
    "/zovsettings — настройки\n"
    "/unzov_all — не звать меня нигде 1 час\n"
    "/zovcommands — этот список\n\n"
)


def _remove_departed_user_chats(bot, user_id):
    for chat in repositories.get_user_chats(user_id):
        chat_id = chat["chat_id"]
        try:
            member = bot.get_chat_member(chat_id, user_id)
        except (apihelper.ApiException, RequestException) as exc:
            logger.warning(
                "Could not verify user %s in chat %s; keeping saved chat: %s",
                user_id,
                chat_id,
                exc,
            )
            continue

        if member.status in ("left", "kicked"):
            repositories.remove_user(chat_id, user_id)
            logger.info(
                "Removed user %s from saved chats after membership status %s in chat %s",
                user_id,
                member.status,
                chat_id,
            )


def register_dm_handlers(bot):
    bot.set_my_commands(
        [
            types.BotCommand("start", "Запустить бота"),
            types.BotCommand("menu", "Главное меню"),
            types.BotCommand("zovsettings", "Настройки"),
            types.BotCommand("unzov_all", "Не звать 1 час нигде"),
            types.BotCommand("zovcommands", "Список команд"),
        ],
        scope=types.BotCommandScopeAllPrivateChats(),
    )

    @bot.message_handler(
        chat_types=["private"],
        commands=["start"],
    )
    def start(message):
        repositories.add_dm_user(message.from_user.id)
        logger.info("DM user added: %s", message.from_user.id)
        try:
            bot.reply_to(
                message,
                build_main_menu_text(),
                reply_markup=main_menu_keyboard(),
            )
        except Exception:
            logger.exception("Failed to send /start response")

    @bot.message_handler(
        chat_types=["private"],
        commands=["menu"],
    )
    def menu(message):
        try:
            user_id = message.from_user.id
            _remove_departed_user_chats(bot, user_id)
            chat_ids = [
                chat["chat_id"]
                for chat in repositories.get_user_chats(user_id)
            ]
            logger.info("DM /menu requested by user %s; chat IDs: %s", user_id, chat_ids)
            user_chats = get_user_chats_with_titles(user_id, bot)
            bot.reply_to(
                message,
                build_chats_menu_text(user_chats),
                reply_markup=chats_menu_keyboard(user_chats),
                disable_web_page_preview=True,
            )
        except Exception:
            logger.exception("Failed to send /menu response")

    @bot.message_handler(
        chat_types=["private"],
        commands=["zovsettings"],
    )
    def settings(message):
        try:
            bot.reply_to(
                message,
                SETTINGS_TEXT,
                reply_markup=settings_placeholder_keyboard(),
                disable_web_page_preview=True,
            )
        except Exception:
            logger.exception("Failed to send settings")

    @bot.message_handler(
        chat_types=["private"],
        commands=["unzov_all"],
    )
    def unzov_all(message):
        user_id = message.from_user.id
        muted_until = set_global_mute(user_id)
        logger.info("Global mute set for user %s", user_id)
        try:
            sent = bot.reply_to(
                message,
                GLOBAL_MUTE_CONFIRMATION_TEXT,
            )
            pin_global_mute_confirmation(bot, user_id, sent, muted_until)
        except Exception:
            logger.exception("Failed to send global mute confirmation")

    @bot.message_handler(
        chat_types=["private"],
        commands=["zovcommands"],
    )
    def commands(message):
        try:
            bot.reply_to(message, COMMANDS_TEXT)
        except Exception:
            logger.exception("Failed to send commands list")
