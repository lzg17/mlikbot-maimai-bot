import os
from dotenv import load_dotenv

load_dotenv()

DISCORD_TOKEN = os.getenv('DISCORD_TOKEN')
AQUADX_URL = os.getenv('AQUADX_URL', 'https://aquadx.net/aqua')
