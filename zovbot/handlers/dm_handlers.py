import logging

from telebot import types

from zovbot.database import repositories
from zovbot.keyboards import (
    chats_menu_keyboard,
    main_menu_keyboard,
    settings_placeholder_keyboard,
)
from zovbot.services.settings_service import (
    build_chats_menu_text,
    build_main_menu_text,
    SETTINGS_TEXT,
)
from zovbot.services.mute_service import set_global_mute


logger = logging.getLogger("zazyvala")


COMMANDS_TEXT = (
    "Команды в личных сообщениях:\n"
    "/start — главное меню\n"
    "/menu — главное меню\n"
    "/zovsettings — настройки\n"
    "/unzov_all — не звать меня нигде 1 час\n"
    "/zovcommands — этот список\n\n"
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
            chat_ids = [
                chat["chat_id"]
                for chat in repositories.get_user_chats(user_id)
            ]
            logger.info("DM /menu requested by user %s; chat IDs: %s", user_id, chat_ids)
            bot.reply_to(
                message,
                build_chats_menu_text(user_id, bot),
                reply_markup=chats_menu_keyboard(
                    user_id,
                    bot,
                ),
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
        set_global_mute(message.from_user.id)
        logger.info("Global mute set for user %s", message.from_user.id)
        try:
            bot.reply_to(
                message,
                "Хорошо, не буду звать тебя нигде 1 час."
                "Напиши любое сообщение в чате и ты снова будешь в реге.",
            )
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
