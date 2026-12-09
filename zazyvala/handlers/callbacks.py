import logging
import time

from zazyvala.database import repositories
from zazyvala.keyboards import (
    back_to_menu_keyboard,
    chat_detail_keyboard,
    chat_list_keyboard,
    global_mute_confirmation_keyboard,
    main_menu_keyboard,
    settings_placeholder_keyboard,
)
from zazyvala.services.mute_service import set_per_chat_mute, set_global_mute
from zazyvala.services.settings_service import (
    MODE_NAMES,
    build_main_menu_text,
    get_user_chat_with_title,
    get_user_chats_with_titles,
)


logger = logging.getLogger("zazyvala")
HELP_CONTACT_TEXT = (
    "Found a bug? Have an idea? Write to developer: @sk1nheady. "
    "I will try to answer as soon as possible."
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
                    "Menu is only in DM with the bot",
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
                text = build_main_menu_text(user_id)
                keyboard = main_menu_keyboard()
            elif action == "chats":
                chats = get_user_chats_with_titles(user_id, bot)
                text = "Choose a chat:" if chats else "You have no chats yet."
                keyboard = chat_list_keyboard(chats)
            elif action == "chat" and len(parts) == 3:
                selected_chat_id = _parse_chat_id(parts[2])
                selected_chat = (
                    get_user_chat_with_title(user_id, selected_chat_id, bot)
                    if selected_chat_id is not None
                    else None
                )
                if selected_chat is None:
                    chats = get_user_chats_with_titles(user_id, bot)
                    text = "Choose a chat:" if chats else "You have no chats yet."
                    keyboard = chat_list_keyboard(chats)
                    answer_text = "Chat not found"
                else:
                    text = "{0} / Current: {1}".format(
                        selected_chat["title"],
                        MODE_NAMES.get(selected_chat["mode"], "Everywhere"),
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
                    bot.answer_callback_query(call.id, "Chat or mode not found")
                    return
                repositories.set_user_mode(selected_chat_id, user_id, mode)
                selected_chat["mode"] = mode
                text = "{0} / Current: {1}".format(
                    selected_chat["title"],
                    MODE_NAMES[mode],
                )
                keyboard = chat_detail_keyboard(selected_chat_id)
                answer_text = "Done: mode changed"
            elif action == "mute_chat" and len(parts) == 3:
                selected_chat_id = _parse_chat_id(parts[2])
                selected_chat = (
                    get_user_chat_with_title(user_id, selected_chat_id, bot)
                    if selected_chat_id is not None
                    else None
                )
                if selected_chat is None:
                    bot.answer_callback_query(call.id, "Chat not found")
                    return
                set_per_chat_mute(selected_chat_id, user_id)
                text = "{0} / Current: {1}\nMuted here for 1 hour.".format(
                    selected_chat["title"],
                    MODE_NAMES.get(selected_chat["mode"], "Everywhere"),
                )
                keyboard = chat_detail_keyboard(selected_chat_id)
                answer_text = "Won't call you here for 1 hour"
            elif action == "mute":
                text = "Pause for 1 hour everywhere?"
                keyboard = global_mute_confirmation_keyboard()
            elif action == "mute_yes":
                set_global_mute(user_id)
                text = (
                    "Ok, silent for 1 hour everywhere. "
                    "Write in any chat to come back earlier."
                )
                keyboard = back_to_menu_keyboard()
            elif action == "settings":
                text = "For now only chat modes are here."
                keyboard = settings_placeholder_keyboard()
            elif action == "help":
                text = HELP_CONTACT_TEXT
                keyboard = back_to_menu_keyboard()
            else:
                bot.answer_callback_query(call.id, "Unknown menu action")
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
            repositories.set_user_mode(chat_id, user_id, mode)
            bot.answer_callback_query(
                call.id,
                "Done: mode changed",
            )
            bot.edit_message_text(
                call.message.text
                + "\n\nCurrent mode for this chat: {0}.".format(MODE_NAMES[mode]),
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
            _, duration, chat_id_text = call.data.split(":", 2)
            chat_id = int(chat_id_text)
            user_id = call.from_user.id
            set_per_chat_mute(chat_id, user_id)
            bot.answer_callback_query(
                call.id,
                "Done: won't call you for 1 hour",
            )
            bot.edit_message_text(
                call.message.text
                + "\n\nMuted for 1 hour in this chat.",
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
                "Done: won't call you anywhere for 1 hour",
            )
            bot.edit_message_text(
                call.message.text
                + "\n\nMuted everywhere for 1 hour.",
                chat_id=call.message.chat.id,
                message_id=call.message.message_id,
                reply_markup=call.message.reply_markup,
                disable_web_page_preview=True,
            )
            logger.info("Global mute pressed: user %s", call.from_user.id)
        except Exception:
            logger.exception("Failed to handle global mute callback")
