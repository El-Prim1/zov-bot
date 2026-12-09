import logging

from telebot import types

from zazyvala.database import repositories
from zazyvala.keyboards import main_menu_keyboard, settings_keyboard
from zazyvala.services.settings_service import (
    build_main_menu_text,
    build_settings_text,
)
from zazyvala.services.mute_service import set_global_mute


logger = logging.getLogger("zazyvala")


HELP_TEXT = (
    "/zov - созвать\n"
    "/zovstop - остановить созыв\n"
    "/zovusers - количество участников в моей базе для этого чата\n"
    "/unzov - не звать 1 час в чате\n"
    "/unzov_all - не звать везде 1 час\n"
    "/zovsettings - настройки\n"
    "Text commands: сбор, зовстоп, участники\n"
    "Режимы: Везде, Только лс, Только в чате.\n"
    "Мьют длится 1 час и сбрасывается после написания сообщения в чате."
)


def register_dm_handlers(bot):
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
                build_main_menu_text(message.from_user.id),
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
            bot.reply_to(
                message,
                build_main_menu_text(message.from_user.id),
                reply_markup=main_menu_keyboard(),
            )
        except Exception:
            logger.exception("Failed to send /menu response")

    @bot.message_handler(
        chat_types=["private"],
        commands=["zovsettings"],
    )
    def settings(message):
        user_id = message.from_user.id
        text = build_settings_text(user_id, bot)
        if not text:
            text = "Ты еще не состоишь в чатах со мной."
        keyboard = settings_keyboard(
            repositories.get_user_chats(user_id),
            include_back=True,
        )
        try:
            bot.reply_to(
                message,
                text,
                reply_markup=keyboard,
                disable_web_page_preview=True,
                parse_mode="HTML"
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
        commands=["zovhelp"],
        chat_types=["private", "group", "supergroup"],
    )
    def help_command(message):
        try:
            bot.reply_to(message, HELP_TEXT)
        except Exception:
            logger.exception("Failed to send help text")
