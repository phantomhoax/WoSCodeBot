# WoSCodeBot

A Discord bot for Whiteout Survival gift codes.  
Tracks and displays active codes, registers Player IDs, and provides easy-to-copy code blocks with optional redeem links.

---

## Features

- Register your Player ID with `/registerplayerid <yourid>`
- View active gift codes with `/activecodes`, `/codes`, or `/giftcodes`
- Automatic monitoring of RSS feed for new codes
- Personalized messages with player info (nickname, furnace level, avatar)
- Ephemeral responses for privacy
- Persistent storage for Player IDs and code history
- Redeem button linking directly to the official redemption site

---

## Installation

Follow these steps to set up and run WoSCodeBot locally:

1. **Clone the repository**
```bash
git clone https://github.com/yourusername/woscodebot.git
cd woscodebot
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt

Create a .env file in the project root:
DISCORD_BOT_TOKEN=your_discord_bot_token
GUILD_ID=your_guild_id
NOTIFY_CHANNEL_ID=optional_channel_id_for_auto_notifications

python bot.py
