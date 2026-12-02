import logging
import time

from zazyvala.database import repositories
from zazyvala.services.mute_service import set_per_chat_mute, set_global_mute


logger = logging.getLogger("zazyvala")
MODE_NAMES = {
    "both": "Everywhere",
    "dm_only": "Only DM",
    "chat_only": "Only in chat",
}


def register_callbacks(bot):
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
