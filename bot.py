import os
import json
import asyncio
import aiohttp
import xml.etree.ElementTree as ET
import discord
from discord import app_commands
from discord.ui import View, Button
from dotenv import load_dotenv
from discord.utils import utcnow
import hashlib
import time

# Load environment variables
load_dotenv()
TOKEN = os.getenv("DISCORD_BOT_TOKEN")
GUILD_ID = int(os.getenv("GUILD_ID"))
notify_channel_env = os.getenv("NOTIFY_CHANNEL_ID")
NOTIFY_CHANNEL_ID = int(notify_channel_env) if notify_channel_env else None
RSS_URL = "https://wosgiftcodes.com/rss.php"
POLL_INTERVAL = 300  # seconds (5 minutes)

# Discord intents
intents = discord.Intents.default()
intents.message_content = True
client = discord.Client(intents=intents)
tree = app_commands.CommandTree(client)

# --- Persistent JSON storage ---
PLAYER_IDS_FILE = "player_ids.json"
CODES_HISTORY_FILE = "codes_history.json"

def load_json_file(filename):
    if os.path.exists(filename):
        with open(filename, "r") as f:
            try:
                return json.load(f)
            except json.JSONDecodeError:
                return {}
    return {}

player_ids = load_json_file(PLAYER_IDS_FILE)
codes_history = load_json_file(CODES_HISTORY_FILE)

def save_player_ids():
    with open(PLAYER_IDS_FILE, "w") as f:
        json.dump(player_ids, f, indent=2)

def save_codes_history():
    with open(CODES_HISTORY_FILE, "w") as f:
        json.dump(codes_history, f, indent=2)

# --- Fetch codes from RSS feed ---
async def fetch_active_codes():
    try:
        async with aiohttp.ClientSession() as session:
            async with session.get(RSS_URL) as response:
                if response.status != 200:
                    return []
                xml_data = await response.text()
                root = ET.fromstring(xml_data)
                codes = []
                for item in root.findall(".//item"):
                    title = item.find("title")
                    if title is not None and title.text:
                        code = title.text.strip()
                        if len(code) >= 5:
                            codes.append(code)
                return codes
    except Exception as e:
        print(f"[RSS ERROR] {e}")
        return []

# --- Fetch player info from open API ---
async def fetch_player_info(playerid):
    try:
        # Dummy secret from what was provided
        secret = 'tB87#kPtkxqOS2'
        fid = playerid
        current_time = int(time.time() * 1000)
        form = f"fid={fid}&time={current_time}"
        sign = hashlib.md5((form + secret).encode()).hexdigest()
        form = f"sign={sign}&{form}"
        async with aiohttp.ClientSession() as session:
            async with session.post(
                "https://wos-giftcode-api.centurygame.com/api/player",
                data=form,
                headers={"Content-Type": "application/x-www-form-urlencoded"}
            ) as r:
                if r.status != 200:
                    return {}
                data = await r.json()
                if data.get("code") != 0:
                    return {}
                return data.get("data", {})
    except Exception as e:
        print(f"[PLAYER API ERROR] {e}")
        return {}

# --- Automatic notification of new codes ---
async def notify_new_codes():
    await client.wait_until_ready()
    if NOTIFY_CHANNEL_ID is None:
        print("[INFO] No notification channel set, skipping automatic notifications.")
        return
    channel = client.get_channel(NOTIFY_CHANNEL_ID)
    if not channel:
        print("[ERROR] Notification channel not found.")
        return

    while True:
        codes = await fetch_active_codes()
        new_codes = [c for c in codes if c not in codes_history]
        if new_codes:
            for code in new_codes:
                codes_history[code] = {"first_seen": utcnow().isoformat(), "claimed_by": []}
                save_codes_history()
            # Notify channel
            code_list = "\n".join([f"`{c}`" for c in new_codes])
            await channel.send(f"📢 **New Gift Codes Detected:**\n{code_list}")
        await asyncio.sleep(POLL_INTERVAL)

# --- Discord Events ---
@client.event
async def on_ready():
    await tree.sync(guild=discord.Object(id=GUILD_ID))
    print(f"✅ Slash commands synced to guild {GUILD_ID}")
    print(f"✅ Logged in as {client.user}")
    client.loop.create_task(notify_new_codes())

# --- Player ID validation ---
def is_valid_playerid(pid: str):
    return pid.isdigit() and 5 <= len(pid) <= 12

# --- Commands ---
@tree.command(
    name="registerplayerid",
    description="Register your Whiteout Survival Player ID",
    guild=discord.Object(id=GUILD_ID),
)
async def registerplayerid(interaction: discord.Interaction, playerid: str):
    if not is_valid_playerid(playerid):
        await interaction.response.send_message(
            "❌ Invalid Player ID. It must be numeric and 5-12 digits.", ephemeral=True
        )
        return
    player_ids[str(interaction.user.id)] = playerid
    save_player_ids()
    await interaction.response.send_message(
        f"✅ Your Player ID has been registered: `{playerid}`", ephemeral=True
    )

async def activecodes_handler(interaction: discord.Interaction):
    await interaction.response.defer(thinking=True, ephemeral=True)
    codes = await fetch_active_codes()
    if not codes:
        await interaction.followup.send("⚠️ Could not fetch active codes.", ephemeral=True)
        return

    user_id = str(interaction.user.id)
    playerid = player_ids.get(user_id)
    nickname = interaction.user.display_name

    # Fetch additional info if registered
    player_data = await fetch_player_info(playerid) if playerid else {}
    furnace_level = player_data.get("stove_lv_content") if player_data else "N/A"
    avatar_url = player_data.get("avatar_image") if player_data else None
    player_name = player_data.get("nickname") if player_data else "Unknown"

    # Build embed
    embed = discord.Embed(title=f"👋 Hello {player_name}!", color=0x00ff00)
    if avatar_url:
        embed.set_thumbnail(url=avatar_url)

    # Player info
    player_info_text = f"Furnace Level: `{furnace_level}`\nPlayer ID: `{playerid if playerid else 'N/A'}`"
    embed.add_field(name="👤 Player Info", value=player_info_text, inline=False)

    # Active codes
    embed.add_field(
        name="🎁 Active Gift Codes",
        value="\n".join([f"`{c}`" for c in codes]),
        inline=False
    )

    # Optional redeem button
    redeem_url = "https://wos-giftcode.centurygame.com/"
    if playerid:
        redeem_url += f"?playerId={playerid}"
    redeem_button = Button(label="Redeem Codes", style=discord.ButtonStyle.link, url=redeem_url)
    view = View()
    view.add_item(redeem_button)

    await interaction.followup.send(embed=embed, view=view, ephemeral=True)

# Register aliases
tree.command(name="activecodes", description="Show all active gift codes", guild=discord.Object(id=GUILD_ID))(activecodes_handler)
tree.command(name="codes", description="Alias for activecodes", guild=discord.Object(id=GUILD_ID))(activecodes_handler)
tree.command(name="giftcodes", description="Alias for activecodes", guild=discord.Object(id=GUILD_ID))(activecodes_handler)
tree.command(name="myid", description="Check your registered Player ID", guild=discord.Object(id=GUILD_ID))(activecodes_handler)

# --- Run bot ---
client.run(TOKEN)
