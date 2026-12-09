from telebot import types

from zazyvala.services.settings_service import MODE_NAMES


def main_menu_keyboard():
    keyboard = types.InlineKeyboardMarkup(row_width=1)
    keyboard.row(
        types.InlineKeyboardButton(
            "📋 My chats and modes",
            callback_data="menu:chats",
        )
    )
    keyboard.row(
        types.InlineKeyboardButton(
            "😴 Don't call me for 1 hour",
            callback_data="menu:mute",
        )
    )
    keyboard.row(
        types.InlineKeyboardButton(
            "⚙️ Settings",
            callback_data="menu:settings",
        )
    )
    keyboard.row(
        types.InlineKeyboardButton(
            "❓ Help",
            callback_data="menu:help",
        )
    )
    return keyboard


def back_to_menu_keyboard():
    keyboard = types.InlineKeyboardMarkup(row_width=1)
    keyboard.row(
        types.InlineKeyboardButton(
            "⬅️ Back to menu",
            callback_data="menu:back",
        )
    )
    return keyboard


def chat_list_keyboard(user_chats):
    keyboard = types.InlineKeyboardMarkup(row_width=1)
    for chat in user_chats:
        mode_name = MODE_NAMES.get(chat["mode"], "Everywhere")
        suffix = " — {0}".format(mode_name)
        title = chat["title"][: 64 - len(suffix)]
        keyboard.row(
            types.InlineKeyboardButton(
                title + suffix,
                callback_data="menu:chat:{0}".format(chat["chat_id"]),
            )
        )
    keyboard.row(
        types.InlineKeyboardButton(
            "⬅️ Back to menu",
            callback_data="menu:back",
        )
    )
    return keyboard


def chat_detail_keyboard(chat_id):
    keyboard = types.InlineKeyboardMarkup(row_width=1)
    for mode, label in (
        ("both", "Everywhere"),
        ("dm_only", "Only DM"),
        ("chat_only", "Only in chat"),
    ):
        keyboard.row(
            types.InlineKeyboardButton(
                label,
                callback_data="menu:mode:{0}:{1}".format(mode, chat_id),
            )
        )
    keyboard.row(
        types.InlineKeyboardButton(
            "Don't call here for 1 hour",
            callback_data="menu:mute_chat:{0}".format(chat_id),
        )
    )
    keyboard.row(
        types.InlineKeyboardButton(
            "⬅️ Back to chat list",
            callback_data="menu:chats",
        )
    )
    keyboard.row(
        types.InlineKeyboardButton(
            "⬅️ Back to menu",
            callback_data="menu:back",
        )
    )
    return keyboard


def global_mute_confirmation_keyboard():
    keyboard = types.InlineKeyboardMarkup(row_width=1)
    keyboard.row(
        types.InlineKeyboardButton(
            "Yes, pause for 1 hour",
            callback_data="menu:mute_yes",
        )
    )
    keyboard.row(
        types.InlineKeyboardButton(
            "No, back",
            callback_data="menu:back",
        )
    )
    return keyboard


def settings_placeholder_keyboard():
    keyboard = types.InlineKeyboardMarkup(row_width=1)
    keyboard.row(
        types.InlineKeyboardButton(
            "My chats and modes",
            callback_data="menu:chats",
        )
    )
    keyboard.row(
        types.InlineKeyboardButton(
            "⬅️ Back to menu",
            callback_data="menu:back",
        )
    )
    return keyboard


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


def settings_keyboard(user_chats, include_back=False):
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
    if include_back:
        keyboard.row(
            types.InlineKeyboardButton(
                "⬅️ Back to menu",
                callback_data="menu:back",
            )
        )
    return keyboard
