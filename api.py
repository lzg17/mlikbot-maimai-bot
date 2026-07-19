import aiohttp
import logging
from urllib.parse import urlparse
from config import AQUADX_URL

class AquaDXAPI:
    def __init__(self):
        self.base_url = AQUADX_URL
        self.music_meta = {}

    async def load_music_meta(self):
        """Loads the music metadata from the server."""
        # Extract the base domain (scheme + netloc) safely
        parsed = urlparse(self.base_url)
        base_domain = f"{parsed.scheme}://{parsed.netloc}"
        
        url = f"{base_domain}/d/mai2/00/all-music.json"
        logging.info(f"Loading music meta from: {url}")

        async with aiohttp.ClientSession() as session:
            async with session.get(url) as response:
                if response.status == 200:
                    self.music_meta = await response.json()
                    logging.info(f"Loaded {len(self.music_meta)} songs metadata.")
                else:
                    logging.error(f"Failed to load music metadata: {response.status}")

    async def get_recent(self, username: str):
        """Fetches recent scores for a user."""
        url = f"{self.base_url}/api/v2/game/mai2/recent"
        async with aiohttp.ClientSession() as session:
            async with session.post(url, params={'username': username}) as response:
                if response.status == 200:
                    return await response.json()
                else:
                    logging.error(f"Error fetching recent scores: {response.status}")
                    return None

    async def get_user_rating(self, username: str):
        """Fetches user rating (top plays) for a user."""
        url = f"{self.base_url}/api/v2/game/mai2/user-rating"
        async with aiohttp.ClientSession() as session:
            async with session.post(url, params={'username': username}) as response:
                if response.status == 200:
                    return await response.json()
                else:
                    logging.error(f"Error fetching user rating: {response.status}")
                    return None

    async def get_user_summary(self, username: str):
        """Fetches user summary including recent plays and rating composition."""
        url = f"{self.base_url}/api/v2/game/mai2/user-summary"
        async with aiohttp.ClientSession() as session:
            async with session.post(url, params={'username': username}) as response:
                if response.status == 200:
                    return await response.json()
                else:
                    logging.error(f"Error fetching user summary: {response.status}")
                    return None

    def get_song_info(self, music_id: int):
        """Retrieves song info from loaded metadata."""
        # The metadata keys are strings, so convert ID to string
        return self.music_meta.get(str(music_id))
