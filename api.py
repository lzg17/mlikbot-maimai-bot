import aiohttp
import logging
from typing import Optional
from urllib.parse import quote

from config import SERVER_CONFIG, ServerConfig

class AquaDXAPI:
    """Client for the API shared by AquaDX and Munet."""

    def __init__(self, server_config: Optional[ServerConfig] = None):
        self.server_config = server_config or SERVER_CONFIG
        # Kept for callers that used this attribute before provider support.
        self.base_url = self.server_config.api_url
        self.music_meta = {}

    @staticmethod
    def cover_filename(music_id: int) -> str:
        return f"00{str(music_id).zfill(6)[2:]}.png"

    def music_meta_url(self) -> str:
        return f"{self.server_config.data_url}/mai2/00/all-music.json"

    def cover_url(self, music_id: int) -> str:
        return f"{self.server_config.data_url}/mai2/music/{self.cover_filename(music_id)}"

    def profile_url(self, username: str) -> str:
        return f"{self.server_config.web_url}/u/{quote(username, safe='')}/mai2"

    def profile_picture_url(self, filename: str) -> str:
        filename = quote(filename, safe="")
        return f"{self.server_config.api_url}/uploads/net/portrait/{filename}"

    def default_profile_picture_url(self) -> str:
        return f"{self.server_config.web_url}/assets/imgs/no_profile.png"

    async def load_music_meta(self):
        """Loads the music metadata from the server."""
        url = self.music_meta_url()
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
