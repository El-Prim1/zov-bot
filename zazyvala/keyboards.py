from telebot import types


def convene_dm_keyboard(chat_id):
    keyboard = types.InlineKeyboardMarkup(row_width=2)
    keyboard.add(
        types.InlineKeyboardButton(
            "🔕 Only DM",
            callback_data="mode:dm_only:{0}".format(chat_id),
        ),
        types.InlineKeyboardButton(
            "💬 Only in chat",
            callback_data="mode:chat_only:{0}".format(chat_id),
        ),
    )
    keyboard.add(
        types.InlineKeyboardButton(
            "😴 Unzov 1 hour",
            callback_data="mute:1h:{0}".format(chat_id),
        )
    )
    return keyboard


def settings_keyboard(user_chats):
    keyboard = types.InlineKeyboardMarkup(row_width=3)
    for chat in user_chats:
        chat_id = chat["chat_id"]
        mode = chat["mode"]
        keyboard.row(
            types.InlineKeyboardButton(
                "Everywhere",
                callback_data="mode:both:{0}".format(chat_id),
            ),
            types.InlineKeyboardButton(
                "Only DM",
                callback_data="mode:dm_only:{0}".format(chat_id),
            ),
            types.InlineKeyboardButton(
                "Only chat",
                callback_data="mode:chat_only:{0}".format(chat_id),
            ),
        )
    keyboard.row(
        types.InlineKeyboardButton(
            "😴 Don't call anywhere for 1 hour",
            callback_data="global_mute",
        )
    )
    return keyboard
