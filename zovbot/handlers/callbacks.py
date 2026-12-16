import logging
import time

from zovbot.database import repositories
from zovbot.keyboards import (
    back_to_menu_keyboard,
    chat_detail_keyboard,
    global_mute_confirmation_keyboard,
    main_menu_keyboard,
    chats_menu_keyboard,
    settings_placeholder_keyboard,
)
from zovbot.services.mute_service import (
    send_global_mute_confirmation,
    set_per_chat_mute,
    set_global_mute,
)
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


def _render_chats_menu(user_id, bot, page=0):
    chats = get_user_chats_with_titles(user_id, bot)
    return build_chats_menu_text(chats, page), chats_menu_keyboard(chats, page)


def _chat_settings_text(chat, note=None):
    text = "{0}: {1}".format(
        chat["title"],
        MODE_NAMES.get(chat["mode"], "Везде"),
    )
    if note:
        text += "\n" + note
    return text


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
            elif action in ("chats", "page"):
                page = 0
                if action == "page" and len(parts) == 3:
                    try:
                        page = int(parts[2])
                    except ValueError:
                        bot.answer_callback_query(call.id, "Неверный номер страницы")
                        return
                text, keyboard = _render_chats_menu(user_id, bot, page)
            elif action == "chat" and len(parts) == 3:
                selected_chat_id = _parse_chat_id(parts[2])
                selected_chat = (
                    get_user_chat_with_title(user_id, selected_chat_id, bot)
                    if selected_chat_id is not None
                    else None
                )
                if selected_chat is None:
                    text, keyboard = _render_chats_menu(user_id, bot)
                    answer_text = "Чат не найден."
                else:
                    text = _chat_settings_text(selected_chat)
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
                updated_chat = get_user_chat_with_title(user_id, selected_chat_id, bot)
                text = _chat_settings_text(updated_chat)
                keyboard = chat_detail_keyboard(selected_chat_id)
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
                text = _chat_settings_text(selected_chat, "Не звать здесь 1 час.")
                keyboard = chat_detail_keyboard(selected_chat_id)
                answer_text = "Не буду звать тебя здесь 1 час"
            elif action == "mute":
                text = "Сделать паузу на 1 час повсюду?"
                keyboard = global_mute_confirmation_keyboard()
            elif action == "mute_yes":
                muted_until = set_global_mute(user_id)
                send_global_mute_confirmation(bot, user_id, muted_until)
                text = "Глобальный мьют включён."
                keyboard = back_to_menu_keyboard()
                answer_text = "Глобальный мьют включён на 1 час"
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
            muted_until = set_global_mute(call.from_user.id)
            send_global_mute_confirmation(bot, call.from_user.id, muted_until)
            bot.answer_callback_query(
                call.id,
                "Глобальный мьют включён на 1 час",
            )
            bot.edit_message_text(
                call.message.text
                + "\nГлобальный мьют включён.",
                chat_id=call.message.chat.id,
                message_id=call.message.message_id,
                reply_markup=call.message.reply_markup,
                disable_web_page_preview=True,
            )
            logger.info("Global mute pressed: user %s", call.from_user.id)
        except Exception:
            logger.exception("Failed to handle global mute callback")
