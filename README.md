# Zazyvala

Telegram bot for convening participants in groups.

## Requirements

- Python 3.11+
- Bot token from @BotFather

## Telegram setup

1. Create a bot with @BotFather and obtain its token.
2. Disable Privacy Mode with `/setprivacy -> Disable`.
   This is mandatory: otherwise the bot will not see ordinary group messages.
3. Add the bot to the target group.

## Installation

1. Copy `.env.example` to `.env`.
2. Set `BOT_TOKEN` in `.env`.
3. Install dependencies:

   `venv\Scripts\python.exe -m pip install -r requirements.txt`

4. Start:

   From the project root: `venv\Scripts\python.exe zazyvala\main.py`

   Direct execution from the package directory also works:
   `cd zazyvala`
   `..\venv\Scripts\python.exe main.py`

The SQLite database `users.db` is created automatically.

## Commands

- `/zov [reason]` - convene
- `/zovstop` - stop convene
- `/zovusers` - participant count
- `/unzov` - mute for 1 hour in the current chat
- `/unzov_all` - global mute from DM
- `/zovsettings` - settings in DM
- `/zovhelp` - help

Text commands in groups: `sbor`, `zovstop`, `uchastniki`.
