from telebot import types

from zazyvala.services.settings_service import MODE_NAMES


def main_menu_keyboard():
    keyboard = types.InlineKeyboardMarkup(row_width=1)
    keyboard.row(
        types.InlineKeyboardButton(
            "📋 Мои чаты и режимы",
            callback_data="menu:chats",
        )
    )
    keyboard.row(
        types.InlineKeyboardButton(
            "😴 Глобальный мьют",
            callback_data="menu:mute",
        )
    )
    keyboard.row(
        types.InlineKeyboardButton(
            "⚙️ Настройки",
            callback_data="menu:settings",
        )
    )
    keyboard.row(
        types.InlineKeyboardButton(
            "❓ Помощь",
            callback_data="menu:help",
        )
    )
    return keyboard


def back_to_menu_keyboard():
    keyboard = types.InlineKeyboardMarkup(row_width=1)
    keyboard.row(
        types.InlineKeyboardButton(
            "⬅️ Назад в меню",
            callback_data="menu:back",
        )
    )
    return keyboard


def chat_list_keyboard(user_chats):
    keyboard = types.InlineKeyboardMarkup(row_width=1)
    for chat in user_chats:
        mode_name = MODE_NAMES.get(chat["mode"], "Везде")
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
            "⬅️ Назад в меню",
            callback_data="menu:back",
        )
    )
    return keyboard


def chats_menu_keyboard(user_id, bot):
    from zazyvala.services.settings_service import get_user_chats_with_titles

    user_chats = get_user_chats_with_titles(user_id, bot)
    keyboard = types.InlineKeyboardMarkup(row_width=3)
    for chat in user_chats:
        chat_id = chat["chat_id"]
        mode_name = MODE_NAMES.get(chat["mode"], "Везде")
        title = chat["title"][: 64 - len(mode_name) - 11]
        keyboard.row(
            types.InlineKeyboardButton(
                "{0} — Режим: {1}".format(title, mode_name),
                callback_data="menu:chat:{0}".format(chat_id),
            )
        )
        keyboard.row(
            types.InlineKeyboardButton(
                "Везде",
                callback_data="menu:mode:both:{0}".format(chat_id),
            ),
            types.InlineKeyboardButton(
                "Только ЛС",
                callback_data="menu:mode:dm_only:{0}".format(chat_id),
            ),
            types.InlineKeyboardButton(
                "Только в чате",
                callback_data="menu:mode:chat_only:{0}".format(chat_id),
            ),
        )
    keyboard.row(
        types.InlineKeyboardButton(
            "😴 Не звать меня 1 час",
            callback_data="menu:mute",
        )
    )
    keyboard.row(
        types.InlineKeyboardButton(
            "⚙️ Настройки",
            callback_data="menu:settings",
        )
    )
    keyboard.row(
        types.InlineKeyboardButton(
            "❓ Помощь",
            callback_data="menu:help",
        )
    )
    return keyboard


def chat_detail_keyboard(chat_id):
    keyboard = types.InlineKeyboardMarkup(row_width=1)
    for mode, label in (
        ("both", "Везде"),
        ("dm_only", "Только в личных сообщениях"),
        ("chat_only", "Только в чате"),
    ):
        keyboard.row(
            types.InlineKeyboardButton(
                label,
                callback_data="menu:mode:{0}:{1}".format(mode, chat_id),
            )
        )
    keyboard.row(
        types.InlineKeyboardButton(
            "Не звать здесь 1 час",
            callback_data="menu:mute_chat:{0}".format(chat_id),
        )
    )
    keyboard.row(
        types.InlineKeyboardButton(
            "⬅️ Назад к списку чатов",
            callback_data="menu:chats",
        )
    )
    keyboard.row(
        types.InlineKeyboardButton(
            "⬅️ Назад в меню",
            callback_data="menu:back",
        )
    )
    return keyboard


def global_mute_confirmation_keyboard():
    keyboard = types.InlineKeyboardMarkup(row_width=1)
    keyboard.row(
        types.InlineKeyboardButton(
            "Да, поставить паузу на 1 час",
            callback_data="menu:mute_yes",
        )
    )
    keyboard.row(
        types.InlineKeyboardButton(
            "Нет, назад",
            callback_data="menu:back",
        )
    )
    return keyboard


def settings_placeholder_keyboard():
    keyboard = types.InlineKeyboardMarkup(row_width=1)
    keyboard.row(
        types.InlineKeyboardButton(
            "Мои чаты и режимы",
            callback_data="menu:chats",
        )
    )
    keyboard.row(
        types.InlineKeyboardButton(
            "⬅️ Назад в меню",
            callback_data="menu:back",
        )
    )
    return keyboard


def convene_dm_keyboard(chat_id):
    keyboard = types.InlineKeyboardMarkup(row_width=2)
    keyboard.add(
        types.InlineKeyboardButton(
            "🔕 Только в личных сообщениях",
            callback_data="mode:dm_only:{0}".format(chat_id),
        ),
        types.InlineKeyboardButton(
            "💬 Только в чате",
            callback_data="mode:chat_only:{0}".format(chat_id),
        ),
    )
    keyboard.add(
        types.InlineKeyboardButton(
            "😴 Не звать 1 час",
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
                "Везде",
                callback_data="mode:both:{0}".format(chat_id),
            ),
            types.InlineKeyboardButton(
                "Только в личных сообщениях",
                callback_data="mode:dm_only:{0}".format(chat_id),
            ),
            types.InlineKeyboardButton(
                "Только в чате",
                callback_data="mode:chat_only:{0}".format(chat_id),
            ),
        )
    keyboard.row(
        types.InlineKeyboardButton(
            "😴 Не звать нигде 1 час",
            callback_data="global_mute",
        )
    )
    if include_back:
        keyboard.row(
            types.InlineKeyboardButton(
                "⬅️ Назад в меню",
                callback_data="menu:back",
            )
        )
    return keyboard
