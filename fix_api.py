import os

MAIN_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "main.py")

with open(MAIN_PATH, "r", encoding="utf-8") as f:
    content = f.read()

# Add tasks import to discord.ext
if 'from discord.ext import commands, tasks' not in content:
    content = content.replace('from discord.ext import commands', 'from discord.ext import commands, tasks')

old_on_ready = '''@bot.event
async def on_ready():
    logging.info(f'Logged in as {bot.user.name}')
    await api.load_music_meta()
    try:
        synced = await bot.tree.sync()
        logging.info(f"Synced {len(synced)} command(s)")
    except Exception as e:
        logging.error(f"Failed to sync commands: {e}")'''

new_on_ready = '''@bot.event
async def on_ready():
    logging.info(f'Logged in as {bot.user.name}')
    await api.load_music_meta()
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
    await api.load_music_meta()'''

if old_on_ready in content:
    content = content.replace(old_on_ready, new_on_ready)
    with open(MAIN_PATH, "w", encoding="utf-8") as f:
        f.write(content)
    print("Added background task to main.py successfully")
else:
    print("Could not find on_ready block")

