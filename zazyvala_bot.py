import os 
import json
import sys 
import telebot 
from dotenv import load_dotenv 
from telebot import types 

load_dotenv() 

TOKEN = os.getenv("TOKEN") 
if not TOKEN: 
    print("ОШИБКА: TOKEN не найден в .env!") 
    sys.exit(1) 
    
bot = telebot.TeleBot(TOKEN) 

# Создаем список команд в меню Telegram

def set_my_commands():
    commands = [
        types.BotCommand("start_convocation", "Запустить бота"),
        types.BotCommand("help_convocation", "Доступные команды"),
        types.BotCommand("convene_convocation", "Созвать участников"),
        types.BotCommand("users_convocation", "Количество участников в базе")
    ]    
    bot.set_my_commands(commands)

set_my_commands()

# База данных JSON

db_file = "users.json"

def load_db():
    if os.path.exists(db_file):
        try:
            with open(db_file, "r", encoding="utf-8") as f:
                data = json.load(f)
                return {
                    int(chat_id): {
                        int(user_id): mention
                        for user_id, mention in users.items()
                    }
                    for chat_id, users in data.items()
                }
        except (json.JSONDecodeError, ValueError):
            return {}
    return {}

def save_db():
    data = {
        str(chat_id): {
            str(user_id): mention
            for user_id, mention in users.items()
        }
        for chat_id, users in chat_users.items()
    }
    with open(db_file, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=4)

chat_users = load_db()

# Обработка команды help

@bot.message_handler(chat_types=["group", "supergroup"], commands=["help_convocation"]) 
def help_cmd(message): 
    help_text = """ 
<blockquote>Вот список доступных команд:</blockquote> 

<pre>/convene_convocation или Сбор - для созыва всех участников</pre> 
<pre>/help_convocation - список всех команд</pre>
<pre>/users_convocation или Участники - количество участников в базе</pre> 
    """ 

    bot.send_message(
        message.chat.id,
        help_text,
        parse_mode="HTML"
    )

@bot.message_handler(chat_types=["group", "supergroup"], commands=["convene_convocation"])
def convene_users(message):
    mentions_dict = chat_users.get(message.chat.id, {})
    if not mentions_dict:
        bot.send_message(message.chat.id, "Пользователи еще не были добавлены в базу!")
        return

    mentions_list = list(mentions_dict.values())
    step = 5
    
    for i in range(0, len(mentions_list), step):
        chunk = mentions_list[i:i + step]
        text = "📣 <b>Созыв участников:</b>\n" + " ".join(chunk)
        bot.send_message(message.chat.id, text, parse_mode="HTML")

@bot.message_handler(chat_types=["group", "supergroup"], commands=["users_convocation"])
def count_users(message):
    mentions_dict = chat_users.get(message.chat.id, {})
    bot.send_message(
        message.chat.id, 
        f"<i>Участников в базе группы:</i> <b>{len(mentions_dict)}</b>", 
        parse_mode="HTML"
    )

# Приветственное сообщение бота при добавлении в группу

@bot.message_handler(chat_types=["group", "supergroup"], content_types=["new_chat_members"]) 
def hello(message): 
    bot_info = bot.get_me() 
    for member in message.new_chat_members: 
        if member.id == bot_info.id: 
            hello_text = """ 
Привет! <i>Я — бот для созыва участников группы.</i> 

Напишите <b>/helpConvocationBot</b>, чтобы узнать список моих команд. 
            """ 
            bot.send_message( 
                message.chat.id, 
                hello_text, 
                parse_mode="HTML" 
            ) 
            break 

# Обработка текстовых сообщений и команд без слэша

@bot.message_handler(chat_types=["group", "supergroup"], func=lambda msg: True) 
def user_mention(message):
    if not message.text: 
        return
    
    chat_id = message.chat.id
    user = message.from_user
    
    if not user.is_bot:
        if chat_id not in chat_users:
            chat_users[chat_id] = {}
        
        if user.username:
            mention = f"@{user.username}"
        else:
            first_name = (
                user.first_name.replace("&", "&amp;")
                .replace("<", "&lt;")
                .replace(">", "&gt;")
            )
            mention = f"<a href='tg://user?id={user.id}'>{first_name}</a>"
        
        previous_mention = chat_users[chat_id].get(user.id) 
        if previous_mention != mention:
            chat_users[chat_id][user.id] = mention
            save_db()
        
    command = message.text.lower().strip()
    
    if command == "сбор":
        convene_users(message)
    elif command == "участники":
        count_users(message)

# Обработка сообщений в личке 

@bot.message_handler(chat_types=["private"], commands=["start_convocation", "start"])
def process_private_messages(message):
    bot.send_message(
        message.chat.id, 
        "Привет! Я бот для созыва участников в группе. Добавь меня в чат, чтобы я начал собирать список!"
    )

@bot.message_handler(chat_types=["private"], func=lambda msg: True)
def sorry_msg(message):
    commands = ["/convene_convocation", "/help_convocation", "/users_convocation"]
    
    if message.text in commands:
        bot.reply_to(message, "Эта команда не работает в личных сообщениях!")
    else:    
        bot.reply_to(message, "Пока что я не реагирую на сообщения в личке!")

# Запуск бота

print("Скрипт стартует...")
print("Запускаем infinity_polling()...")
bot.infinity_polling(skip_pending=True)