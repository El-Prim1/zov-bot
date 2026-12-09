import logging
import time

from telebot import types

from zazyvala.database import repositories
from zazyvala.services.convene_service import convene, stop_convene
from zazyvala.services.mute_service import clear_mute_on_message
from zazyvala.services.mute_service import set_per_chat_mute
from zazyvala.utils.helpers import is_admin


logger = logging.getLogger("zazyvala")
BOT_USER_ID = None


COMMANDS_TEXT = (
    "Команды в группах:\n"
    "/zov — начать созыв. Пример: /zov встреча в 20:00\n"
    "/zovstop — остановить созыв\n"
    "/zovusers — узнать количество участников в чате\n"
    "/unzov — не звать меня 1 час в этом чате\n"
    "/zovhelp — помощь\n"
    "/zovcommands — этот список\n\n"
    "Текстовые команды в группах работают так же, как команды со слэшем:\n"
    "Сбор/зов — начать созыв. Пример: Sbor встреча в 20:00\n"
    "Zovstop/зовстоп — остановить созыв\n"
    "Участники — узнать количество участников в чате"
)


def register_group_handlers(bot):
    bot.set_my_commands(
        [
            types.BotCommand("zov", "Созвать участников"),
            types.BotCommand("zovstop", "Остановить созыв"),
            types.BotCommand("zovusers", "Количество участников"),
            types.BotCommand("unzov", "Не звать 1 час в чате"),
            types.BotCommand("zovhelp", "Помощь"),
            types.BotCommand("zovcommands", "Список команд"),
        ],
        scope=types.BotCommandScopeAllGroupChats(),
    )

    @bot.message_handler(
        chat_types=["group", "supergroup"],
        content_types=[
            "text",
            "photo",
            "video",
            "sticker",
            "voice",
            "document",
            "animation",
            "audio",
            "video_note",
        ],
        func=lambda message: not (
            message.text and message.text.lstrip().startswith("/")
        ),
    )
    def collect_group_message(message):
        if not message.from_user or message.from_user.is_bot:
            return
        chat_id = message.chat.id
        user = message.from_user
        clear_mute_on_message(chat_id, user.id)
        repositories.add_or_update_user(
            chat_id,
            user.id,
            user.username,
            user.first_name or str(user.id),
        )

        raw_text = (message.text or "").strip()
        text = raw_text.lower()
        if text == "участники":
            count_users(bot, message)
        elif text == "зовстоп" or text == "zovstop":
            stop(bot, message)
        elif text == "сбор" or text == "зов":
            convene(bot, message)
        elif text.startswith("сбор"):
            convene(bot, message, raw_text[len("сбор") + 1:].strip() or None)
        elif text.startswith("зов"):
            convene(bot, message, raw_text[len("зов") + 1:].strip() or None)

    @bot.message_handler(
        chat_types=["group", "supergroup"],
        commands=["zov"],
    )
    def zov_command(message):
        parts = (message.text or "").strip().split(maxsplit=1)
        reason = parts[1].strip() if len(parts) > 1 else None
        convene(bot, message, reason)

    @bot.message_handler(
        chat_types=["group", "supergroup"],
        commands=["zovstop"],
    )
    def zovstop_command(message):
        stop(bot, message)

    @bot.message_handler(
        chat_types=["group", "supergroup"],
        commands=["zovusers"],
    )
    def zovusers_command(message):
        count_users(bot, message)

    @bot.message_handler(
        chat_types=["group", "supergroup"],
        commands=["unzov"],
    )
    def unzov_command(message):
        set_per_chat_mute(message.chat.id, message.from_user.id)
        logger.info(
            "Per-chat mute set for user %s in chat %s",
            message.from_user.id,
            message.chat.id,
        )
        try:
            bot.reply_to(
                message,
                "Ладно, не буду звать тебя в течение часа. Написал сообщение — вернёшься пораньше.",
            )
        except Exception:
            logger.exception("Failed to send per-chat mute confirmation")

    @bot.message_handler(
        chat_types=["group", "supergroup"],
        commands=["zovcommands"],
    )
    def commands_in_group(message):
        try:
            bot.reply_to(message, COMMANDS_TEXT)
        except Exception:
            logger.exception("Failed to send group commands list")

    @bot.message_handler(
        chat_types=["group", "supergroup"],
        commands=["unzov_all"],
    )
    def unzov_all_in_group(message):
        try:
            bot.reply_to(
                message,
                "Глобальная пауза настраивается только в личных сообщениях с ботом",
            )
        except Exception:
            logger.exception("Failed to send group global mute error")

    @bot.message_handler(
        chat_types=["group", "supergroup"],
        commands=["zovsettings"],
    )
    def zovsettings_in_group(message):
        try:
            bot.reply_to(
                message,
                "Настройки доступны только в личных сообщениях с ботом.",
            )
        except Exception:
            logger.exception("Failed to send group settings error")

    @bot.message_handler(
        chat_types=["group", "supergroup"],
        commands=["menu"],
    )
    def menu_in_group(message):
        try:
            bot.reply_to(
                message,
                "Меню доступно только в личных сообщениях с ботом.",
            )
        except Exception:
            logger.exception("Failed to send group menu error")

    @bot.message_handler(
        chat_types=["group", "supergroup"],
        content_types=["new_chat_members"],
    )
    def new_chat_members(message):
        for member in message.new_chat_members:
            if member.is_bot:
                try:
                    bot_user_id = bot.get_me().id
                except Exception:
                    logger.exception("Failed to get bot user ID")
                    bot_user_id = None
                if member.id == bot_user_id:
                    try:
                        bot.send_message(
                            message.chat.id,
                            "Привет! Я — Zazyvala. Я собираю всех, кто пишет в чат, "
                            "и могу позвать их командой администратора. Команды: /zov — собрать всех, "
                            "/zovstop — остановить сбор, /zovusers — сколько нас, "
                            "/unzov — не звать меня в течение 1 часа. Настройки и вызов через личные сообщения "
                            "— в переписке со мной: напиши мне /start",
                            disable_web_page_preview=True,
                        )
                    except Exception:
                        logger.exception("Failed to send welcome message")
                continue
            repositories.add_or_update_user(
                message.chat.id,
                member.id,
                member.username,
                member.first_name or str(member.id),
            )
            logger.info(
                "User added from new_chat_members: %s in chat %s",
                member.id,
                message.chat.id,
            )

    @bot.message_handler(
        chat_types=["group", "supergroup"],
        commands=["start"],
    )
    def start_in_group(message):
        try:
            bot.reply_to(
                message,
                "Настройки доступны только в личных сообщениях со мной — напиши мне /start",
            )
        except Exception:
            logger.exception("Failed to send group /start response")

    @bot.message_handler(
        chat_types=["group", "supergroup"],
        content_types=["left_chat_member"],
    )
    def left_chat_member(message):
        member = message.left_chat_member
        if member and not member.is_bot:
            repositories.remove_user(message.chat.id, member.id)


def count_users(bot, message):
    try:
        count = repositories.get_user_count(message.chat.id)
        bot.reply_to(
            message,
            "Участников в базе этой группы: {0}".format(count),
        )
    except Exception:
        logger.exception("Failed to send participant count")


def stop(bot, message):
    chat_id = message.chat.id
    user_id = message.from_user.id
    if not is_admin(bot, chat_id, user_id):
        try:
            bot.reply_to(message, "Созыв доступен только администраторам и владельцу чата")
        except Exception:
            logger.exception("Failed to send stop admin error")
        return

    result = stop_convene(chat_id, bot, user_id)
    if result == "inactive":
        try:
            bot.reply_to(message, "В данный момент созыв не проводится.")
        except Exception:
            logger.exception("Failed to send inactive convene error")
