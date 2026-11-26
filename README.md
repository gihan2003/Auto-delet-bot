# Telegram Channel Auto-Delete Bot

This bot schedules new posts in any channel where it is an administrator to be deleted after the configured delay.

## Files
- `main.py` - bot code
- `requirements.txt` - Python dependency
- `Procfile` - Railway worker command

## Environment variables
- `BOT_TOKEN` (required): token from @BotFather
- `DELETE_AFTER_SECONDS` (optional): seconds until deletion; default `86400` (24 hours)
- `DB_PATH` (optional): database path; default `/data/bot.db`

Examples:
- 1 hour: `3600`
- 6 hours: `21600`
- 12 hours: `43200`
- 24 hours: `86400`
- 7 days: `604800`

## Setup
1. Add the bot as administrator to each target channel.
2. Enable the **Delete Messages** admin permission.
3. Deploy this repository as a Railway worker.
4. Add a Railway Volume mounted at `/data` so scheduled jobs survive restarts.
5. Set `BOT_TOKEN` and `DELETE_AFTER_SECONDS` in Railway Variables.
6. Deploy and check the worker logs.

Only new channel posts received after the bot is running are scheduled. The bot needs to remain an admin with delete permission.
