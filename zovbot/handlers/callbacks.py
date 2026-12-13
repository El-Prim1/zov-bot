import logging
import time

from zovbot.database import repositories
from zovbot.keyboards import (
    back_to_menu_keyboard,
    chat_detail_keyboard,
    chat_list_keyboard,
    global_mute_confirmation_keyboard,
    main_menu_keyboard,
    chats_menu_keyboard,
    settings_placeholder_keyboard,
)
from zovbot.services.mute_service import set_per_chat_mute, set_global_mute
from zovbot.services.settings_service import (
    MODE_NAMES,
    SETTINGS_TEXT,
    build_chats_menu_text,
    build_main_menu_text,
    get_user_chat_with_title,
    get_user_chats_with_titles,
)


logger = logging.getLogger("zazyvala")
HELP_CONTACT_TEXT = (
   "Нашли ошибку? Есть идея? Пишите разработчику: @sk1nheady. "
    "Постараюсь ответить как можно скорее."
)


def _parse_chat_id(value):
    try:
        return int(value)
    except ValueError:
        return None


def register_callbacks(bot):
    @bot.callback_query_handler(func=lambda call: call.data.startswith("menu:"))
    def menu_callback(call):
        try:
            if call.message.chat.type != "private":
                bot.answer_callback_query(
                    call.id,
                    "Меню доступно только в личных сообщениях",
                    show_alert=True,
                )
                return

            parts = call.data.split(":")
            action = parts[1]
            user_id = call.from_user.id
            message_id = call.message.message_id
            chat_id = call.message.chat.id
            answer_text = ""

            if action == "back":
                text = build_main_menu_text()
                keyboard = main_menu_keyboard()
            elif action == "chats":
                text = build_chats_menu_text(user_id, bot)
                keyboard = chats_menu_keyboard(user_id, bot)
            elif action == "chat" and len(parts) == 3:
                selected_chat_id = _parse_chat_id(parts[2])
                selected_chat = (
                    get_user_chat_with_title(user_id, selected_chat_id, bot)
                    if selected_chat_id is not None
                    else None
                )
                if selected_chat is None:
                    chats = get_user_chats_with_titles(user_id, bot)
                    text = "Выбери чат:" if chats else "У тебя еще нет чатов."
                    keyboard = chat_list_keyboard(chats)
                    answer_text = "Чат не найден."
                else:
                    text = "{0} / Текущий: {1}".format(
                        selected_chat["title"],
                        MODE_NAMES.get(selected_chat["mode"], "Везде"),
                    )
                    keyboard = chat_detail_keyboard(selected_chat_id)
            elif action == "mode" and len(parts) == 4:
                _, _, mode, selected_chat_id_text = parts
                selected_chat_id = _parse_chat_id(selected_chat_id_text)
                selected_chat = (
                    get_user_chat_with_title(user_id, selected_chat_id, bot)
                    if selected_chat_id is not None
                    else None
                )
                if mode not in MODE_NAMES or selected_chat is None:
                    bot.answer_callback_query(call.id, "Чат или режим не найден")
                    return
                repositories.set_user_mode(selected_chat_id, user_id, mode)
                text = build_chats_menu_text(user_id, bot)
                keyboard = chats_menu_keyboard(user_id, bot)
                answer_text = "Установлен новый режим."
            elif action == "mute_chat" and len(parts) == 3:
                selected_chat_id = _parse_chat_id(parts[2])
                selected_chat = (
                    get_user_chat_with_title(user_id, selected_chat_id, bot)
                    if selected_chat_id is not None
                    else None
                )
                if selected_chat is None:
                    bot.answer_callback_query(call.id, "Чат не найден")
                    return
                set_per_chat_mute(selected_chat_id, user_id)
                text = "{0} / Текущий: {1}\nНе звать здесь 1 час.".format(
                    selected_chat["title"],
                    MODE_NAMES.get(selected_chat["mode"], "Везде"),
                )
                keyboard = chat_detail_keyboard(selected_chat_id)
                answer_text = "Не буду звать тебя здесь 1 час"
            elif action == "mute":
                text = "Сделать паузу на 1 час повсюду?"
                keyboard = global_mute_confirmation_keyboard()
            elif action == "mute_yes":
                set_global_mute(user_id)
                text = (
                    "Окей, на 1 час — полная тишина везде. "
                    "Если захотите вернуться раньше — напишите в любой чат."
                )
                keyboard = back_to_menu_keyboard()
            elif action == "settings":
                text = SETTINGS_TEXT
                keyboard = settings_placeholder_keyboard()
            elif action == "help":
                text = HELP_CONTACT_TEXT
                keyboard = back_to_menu_keyboard()
            else:
                bot.answer_callback_query(call.id, "Неизвестное действие")
                return

            bot.answer_callback_query(call.id, answer_text)
            bot.edit_message_text(
                text,
                chat_id=chat_id,
                message_id=message_id,
                reply_markup=keyboard,
                disable_web_page_preview=True,
            )
        except Exception:
            logger.exception("Failed to handle menu callback")

    @bot.callback_query_handler(func=lambda call: call.data.startswith("mode:"))
    def mode_callback(call):
        try:
            _, mode, chat_id_text = call.data.split(":", 2)
            chat_id = int(chat_id_text)
            user_id = call.from_user.id
            if mode not in MODE_NAMES:
                bot.answer_callback_query(call.id, "Неизвестный режим")
                return
            repositories.set_user_mode(chat_id, user_id, mode)
            bot.answer_callback_query(
                call.id,
                "Установлен новый режим.",
            )
            bot.edit_message_text(
                call.message.text
                + "\n\nТекущий режим для чата: {0}.".format(MODE_NAMES[mode]),
                chat_id=call.message.chat.id,
                message_id=call.message.message_id,
                reply_markup=call.message.reply_markup,
                disable_web_page_preview=True,
            )
            logger.info(
                "Inline mode pressed: user %s chat %s mode %s",
                user_id,
                chat_id,
                mode,
            )
        except Exception:
            logger.exception("Failed to handle mode callback")

    @bot.callback_query_handler(func=lambda call: call.data.startswith("mute:"))
    def mute_callback(call):
        try:
            parts = call.data.split(":", 2)
            if len(parts) != 3:
                bot.answer_callback_query(call.id, "Неверный формат команды")
                return
            _, duration, chat_id_text = parts
            try:
                chat_id = int(chat_id_text)
            except ValueError:
                bot.answer_callback_query(call.id, "Неверный ID чата")
                return
            user_id = call.from_user.id
            set_per_chat_mute(chat_id, user_id)
            bot.answer_callback_query(
                call.id,
                "Не буду звать тебя 1 час",
            )
            bot.edit_message_text(
                call.message.text
                + "\nВ этом чате ты отключен на 1 час.",
                chat_id=call.message.chat.id,
                message_id=call.message.message_id,
                reply_markup=call.message.reply_markup,
                disable_web_page_preview=True,
            )
            logger.info("Inline mute pressed: user %s chat %s", user_id, chat_id)
        except Exception:
            logger.exception("Failed to handle mute callback")

    @bot.callback_query_handler(func=lambda call: call.data == "global_mute")
    def global_mute_callback(call):
        try:
            set_global_mute(call.from_user.id)
            bot.answer_callback_query(
                call.id,
                "Не буду звать тебя нигде 1 час",
            )
            bot.edit_message_text(
                call.message.text
                + "\nВы отключены на 1 час везде.",
                chat_id=call.message.chat.id,
                message_id=call.message.message_id,
                reply_markup=call.message.reply_markup,
                disable_web_page_preview=True,
            )
            logger.info("Global mute pressed: user %s", call.from_user.id)
        except Exception:
            logger.exception("Failed to handle global mute callback")
