import html
import logging

logger = logging.getLogger("zazyvala")


def format_mention(user):
    username = user.get("username") if isinstance(user, dict) else user.username
    user_id = user.get("user_id") if isinstance(user, dict) else user.id
    first_name = user.get("first_name") if isinstance(user, dict) else user.first_name

    if username:
        return "@" + str(username)

    safe_name = html.escape(str(first_name or ""))
    return "<a href='tg://user?id={0}'>{1}</a>".format(user_id, safe_name)


def is_admin(bot, chat_id, user_id):
    try:
        member = bot.get_chat_member(chat_id, user_id)
        return member.status in ("administrator", "creator")
    except Exception as exc:
        logger.warning(
            "Failed to check admin status for user %s in chat %s: %s",
            user_id,
            chat_id,
            exc,
        )
        return False


def build_convene_text(reason, mentions):
    mentions_text = " ".join(mentions)
    if reason:
        return "{0}\n{1}".format(reason, mentions_text)
    return mentions_text
