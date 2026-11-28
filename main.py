import discord
from discord.ext import commands, tasks
from discord import app_commands
import logging
import json
import os
import tempfile
from config import DISCORD_TOKEN
from api import AquaDXAPI
from datetime import datetime
from scoring import (
    calculate_average_accuracy,
    calculate_dx_rating,
    get_difficulty_color,
    get_multiplier,
    normalize_score_source,
    RANK_EMOJIS,
    COMBO_EMOJIS,
)
from gen_top import generate_top_image, get_cover_path, get_image_from_url
import io

BASE_DIR = os.path.dirname(os.path.abspath(__file__))

# Configure logging
logging.basicConfig(level=logging.INFO)

# Bot setup
intents = discord.Intents.default()
intents.message_content = True

# API Wrapper instance
api = AquaDXAPI()


class MaimaiBot(commands.Bot):
    async def setup_hook(self):
        await api.start()

    async def close(self):
        try:
            await api.close()
        finally:
            await super().close()


bot = MaimaiBot(command_prefix='%', intents=intents)
bot.remove_command("help")

# Load users.json
USERS_FILE = os.path.join(BASE_DIR, "users.json")
users_db = {}

def load_users():
    global users_db
    if os.path.exists(USERS_FILE):
        with open(USERS_FILE, "r", encoding="utf-8") as f:
            loaded_users = json.load(f)
        if not isinstance(loaded_users, dict):
            raise ValueError(f"{USERS_FILE} must contain a JSON object")
        users_db = loaded_users

def save_users():
    temporary_path = None
    try:
        with tempfile.NamedTemporaryFile(
            mode="w",
            encoding="utf-8",
            dir=BASE_DIR,
            prefix=".users.",
            suffix=".tmp",
            delete=False,
        ) as f:
            temporary_path = f.name
            json.dump(users_db, f, indent=4)
        os.replace(temporary_path, USERS_FILE)
    finally:
        if temporary_path and os.path.exists(temporary_path):
            os.unlink(temporary_path)

load_users()

def get_linked_username(discord_id):
    return users_db.get(str(discord_id))

def link_user(discord_id, username):
    users_db[str(discord_id)] = username
    save_users()

@bot.event
async def on_ready():
    logging.info(f'Logged in as {bot.user.name}')
    await api.load_music_meta()
    
    # 1. This checks if the background loop is already going.
    # If it isn't, it starts the invisible timer as soon as the bot boots!
    if not refresh_music_meta.is_running():
        refresh_music_meta.start()
        
    try:
        synced = await bot.tree.sync()
        logging.info(f"Synced {len(synced)} command(s)")
    except Exception as e:
        logging.error(f"Failed to sync commands: {e}")

@tasks.loop(hours=1)
async def refresh_music_meta():
    """Refreshes the music metadata from AquaDX every hour."""
    logging.info("Auto-refreshing music metadata...")
    await api.load_music_meta()

@bot.hybrid_command(name='link')
@app_commands.allowed_installs(guilds=True, users=True)
@app_commands.allowed_contexts(guilds=True, dms=True, private_channels=True)
async def link_account(ctx, username: str):
    """Links your Discord account to a game username."""
    link_user(ctx.author.id, username)
    await ctx.send(f"Successfully linked your Discord account to **{username}**.")

@bot.hybrid_command(name='recent')
@app_commands.allowed_installs(guilds=True, users=True)
@app_commands.allowed_contexts(guilds=True, dms=True, private_channels=True)
async def recent_score(ctx, username: str = None):
    """Fetches the most recent credit (last 3 songs) for a user."""
    if username is None:
        username = get_linked_username(ctx.author.id)
        if not username:
            await ctx.send("Please provide a username or link your account using `!link <username>`.")
            return

    msg = await ctx.send(f"Fetching recent credit for **{username}**...")
    
    summary = await api.get_user_summary(username)
    
    if not summary:
        await msg.edit(content=f"Could not fetch user summary for `{username}`.")
        return

    recent_plays = summary.get('recent') or []
    if not recent_plays:
        await msg.edit(content=f"No play history found for `{username}`.")
        return

    # Group by loginDate
    first_play = recent_plays[0]
    login_date = first_play.get('loginDate')
    
    # Filter plays with the same loginDate
    credit_plays = [p for p in recent_plays if p.get('loginDate') == login_date]
    
    # Sort by userPlayDate descending (latest first)
    credit_plays.sort(key=lambda x: x.get('userPlayDate', ''), reverse=True)
    
    # Take top 3
    credit_plays = credit_plays[:3]

    embeds = []
    cover_files = []
    
    for index, play in enumerate(credit_plays):
        try:
            music_id = int(play.get('musicId'))
            achievement = float(play.get('achievement', 0)) / 10000.0
        except (TypeError, ValueError):
            logging.warning("Skipping malformed recent-play entry: %r", play)
            continue
        _, rank = get_multiplier(achievement)
        
        # Calculate Max DX Score
        tap = play.get('tapCriticalPerfect', 0) + play.get('tapPerfect', 0) + play.get('tapGreat', 0) + play.get('tapGood', 0) + play.get('tapMiss', 0)
        hold = play.get('holdCriticalPerfect', 0) + play.get('holdPerfect', 0) + play.get('holdGreat', 0) + play.get('holdGood', 0) + play.get('holdMiss', 0)
        slide = play.get('slideCriticalPerfect', 0) + play.get('slidePerfect', 0) + play.get('slideGreat', 0) + play.get('slideGood', 0) + play.get('slideMiss', 0)
        touch = play.get('touchCriticalPerfect', 0) + play.get('touchPerfect', 0) + play.get('touchGreat', 0) + play.get('touchGood', 0) + play.get('touchMiss', 0)
        break_note = play.get('breakCriticalPerfect', 0) + play.get('breakPerfect', 0) + play.get('breakGreat', 0) + play.get('breakGood', 0) + play.get('breakMiss', 0)
        
        total_notes = tap + hold + slide + touch + break_note
        max_dx_score = (total_notes * 3) + (break_note * 2)
        
        dx_score = play.get('deluxscore', 0)
        
        song_info = api.get_song_info(music_id)
        song_title = song_info.get('name', f'Unknown Song ({music_id})') if song_info else f'Unknown Song ({music_id})'
        
        # Difficulty Level
        try:
            level_index = int(play.get('level'))
        except (TypeError, ValueError):
            level_index = -1
        level_labels = ["BASIC", "ADVANCED", "EXPERT", "MASTER", "Re:MASTER"]
        level_label = level_labels[level_index] if 0 <= level_index < len(level_labels) else "UNKNOWN"
        
        # Internal Level (from meta)
        internal_lv = "?"
        internal_lv_val = 0.0
        if song_info and 'notes' in song_info:
            notes = song_info['notes']
            if 0 <= level_index < len(notes):
                val = notes[level_index].get('lv', '?')
                internal_lv = f"{val}"
                try:
                    internal_lv_val = float(val)
                except (TypeError, ValueError):
                    internal_lv_val = 0.0

        try:
            track_no = int(play.get('trackNo') or 0)
        except (TypeError, ValueError):
            track_no = 0
        play_date = str(play.get('userPlayDate') or '')
        try:
            dt = datetime.strptime(play_date.split('.')[0], "%Y-%m-%d %H:%M:%S")
            formatted_date = dt.strftime("%m/%d/%Y %H:%M")
        except (TypeError, ValueError):
            formatted_date = play_date

        # Calculate Play Rating
        play_rating, _ = calculate_dx_rating(internal_lv_val, achievement)
        
        rank_emoji = RANK_EMOJIS.get(rank, rank)
        
        # Create Embed
        color = get_difficulty_color(level_index)
        embed = discord.Embed(color=color)
        
        embed.set_author(name=f"TRACK {track_no:02d}")
        embed.title = f"{song_title} - {level_label} ({internal_lv})"
        
        description = f"{rank_emoji} ▸**{achievement:.4f}%** {COMBO_EMOJIS.get(play.get('comboStatus'), '')}\n"
        description += f"<:dxscore:1442967919641231440> ▸**{dx_score:,}** / **{max_dx_score:,}**"
        
        embed.description = description
        
        chart_type_url = "https://mimixd.app/images/render/pic/music_dx.png" if int(music_id) >= 10000 else "https://mimixd.app/images/render/pic/music_standard.png"
        embed.set_footer(text=f"Rating: {play_rating} • {formatted_date}", icon_url=chart_type_url)
        
        cover_path = await get_cover_path(music_id, api)
        if cover_path:
            filename = f"recent_cover_{index}.png"
            cover_files.append(discord.File(cover_path, filename=filename))
            embed.set_thumbnail(url=f"attachment://{filename}")
        else:
            embed.set_thumbnail(url=api.cover_url(music_id))
            
        embeds.append(embed)

    await msg.edit(
        content=f"**{summary.get('name', username)}** recent maimai credit:",
        embeds=embeds,
        attachments=cover_files,
    )

@bot.hybrid_command(name='rs')
@app_commands.allowed_installs(guilds=True, users=True)
@app_commands.allowed_contexts(guilds=True, dms=True, private_channels=True)
async def rs(ctx, username: str = None):
    """Alias for recent"""
    await recent_score.callback(ctx, username)

@bot.hybrid_command(name='top')
@app_commands.allowed_installs(guilds=True, users=True)
@app_commands.allowed_contexts(guilds=True, dms=True, private_channels=True)
async def top_plays(ctx, username: str = None):
    """Fetches top plays (rating) for a user."""
    if username is None:
        username = get_linked_username(ctx.author.id)
        if not username:
            await ctx.send("Please provide a username or link your account using `!link <username>`.")
            return

    msg = await ctx.send(f"Generating top plays image for **{username}**... This might take a moment.")
    
    summary = await api.get_user_summary(username)
    user_rating = await api.get_user_rating(username)
    
    if not summary:
        await msg.edit(content=f"Could not fetch user summary for `{username}`.")
        return

    rating_comp = summary.get('ratingComposition') or {}
    best35_raw = rating_comp.get('best35', '')
    best15_raw = rating_comp.get('best15', '')

    best35 = normalize_score_source(best35_raw)
    best15 = normalize_score_source(best15_raw)

    if not best35:
        await msg.edit(content="No top plays found.")
        return

    # Generate Image
    try:
        image_buffer, stats = await generate_top_image(username, summary, best35, best15, api, user_rating)
        file = discord.File(fp=image_buffer, filename=f"top_{username}.png")
        
        name = summary.get('name', username)
        content = f"**{name}** Top 50 scores:\n"
        content += f"**New Charts**: {stats['new_total']} - **Old Charts**: {stats['old_total']} - **Total Rating**: {stats['total_rating']} - **Average**: {stats['average']}"
        
        await msg.edit(content=content, attachments=[file])
    except Exception as e:
        logging.error(f"Error generating top image: {e}")
        await msg.edit(content=f"An error occurred while generating the image: {e}")

@bot.hybrid_command(name='profile')
@app_commands.allowed_installs(guilds=True, users=True)
@app_commands.allowed_contexts(guilds=True, dms=True, private_channels=True)
async def profile(ctx, username: str = None):
    """Displays the user's profile summary."""
    await ctx.defer()
    if username is None:
        username = get_linked_username(ctx.author.id)
        if not username:
            await ctx.send("Please provide a username or link your account using `!link <username>`.")
            return

    summary = await api.get_user_summary(username)
    
    if not summary:
        await ctx.send(f"Could not fetch user summary for `{username}`.")
        return

    # Extract Data
    name = summary.get('name', username)
    aqua_user = summary.get('aquaUser', {})
    country = aqua_user.get('country', '') if aqua_user else ''
    profile_picture = aqua_user.get('profilePicture')
    
    server_rank = summary.get('serverRank', 'N/A')
    dx_score = summary.get('totalScore', 0) # Assuming totalScore is DX Score
    rating = summary.get('rating', 0)
    
    # Calculate Average Accuracy (Top 50)
    rating_comp = summary.get('ratingComposition') or {}
    b35 = rating_comp.get('best35')
    b15 = rating_comp.get('best15')
    
    avg_acc = calculate_average_accuracy(b35, b15)
    
    # Playcount & Hours
    plays = summary.get('plays', 0)
    play_time_min = summary.get('totalPlayTime', 0)
    hours = play_time_min // 60
    
    # Ranks
    ranks_data = summary.get('ranks') or []
    ranks_map = {r['name']: r['count'] for r in ranks_data}
    
    # Iterate in specific order
    rank_order = ['SSS+', 'SSS', 'SS+', 'SS', 'S+', 'S', 'AAA', 'AA', 'A', 'BBB', 'BB', 'B', 'C', 'D']
    ranks_parts = []
    for rank_name in rank_order:
        count = ranks_map.get(rank_name, 0)
        if count > 0:
            emoji = RANK_EMOJIS.get(rank_name, rank_name)
            ranks_parts.append(f"{emoji} `{count}`")
            
    ranks_str = " ".join(ranks_parts)
            
    # Create Embed
    embed = discord.Embed(color=0x2b2d31) # Dark theme color
    
    # Construct a profile URL for the selected server provider.
    profile_url = api.profile_url(username)

    # Set Author with Flag Icon if available
    author_kwargs = {
        "name": f"maimai stats for {name}",
        "url": profile_url
    }
    if country:
        flag_url = f"https://osu.ppy.sh/images/flags/{country.upper()}.png"
        author_kwargs["icon_url"] = flag_url
    embed.set_author(**author_kwargs)
    
    if profile_picture:
        pfp_url = api.profile_picture_url(profile_picture)
    else:
        pfp_url = api.default_profile_picture_url()
        
    profile_image = await get_image_from_url(pfp_url, api)
    profile_file = None
    if profile_image:
        image_buffer = io.BytesIO()
        profile_image.save(image_buffer, format="PNG")
        image_buffer.seek(0)
        profile_file = discord.File(image_buffer, filename="profile_picture.png")
        embed.set_thumbnail(url="attachment://profile_picture.png")
    
    description = f"▸ **Server Rank:** #{server_rank}\n"
    description += f"▸ **DX Score:** {dx_score:,}\n"
    description += f"▸ **DX Rating:** {rating}\n"
    description += f"▸ **Avg. Accuracy (Top 50):** {avg_acc:.4f}%\n"
    description += f"▸ **Playcount:** {plays:,} ({hours} hrs)\n"
    
    if ranks_str:
        description += f"▸ **Ranks:** {ranks_str}\n"
    
    embed.description = description
    embed.set_footer(text="stupid aquadx bot entirely built off copilot", icon_url="https://zxuu.s-ul.eu/j4LfMIdZ")
        
    if profile_file:
        await ctx.send(embed=embed, file=profile_file)
    else:
        await ctx.send(embed=embed)

if __name__ == '__main__':
    if not DISCORD_TOKEN or DISCORD_TOKEN == 'your_token_here':
        print("Please set your DISCORD_TOKEN in the .env file.")
    else:
        bot.run(DISCORD_TOKEN)
