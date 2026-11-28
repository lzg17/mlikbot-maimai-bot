import asyncio
import aiohttp
import json
import logging
import os
import tempfile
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
        self._session = None
        self._cover_locks = {}

    @staticmethod
    def cover_filename(music_id: int) -> str:
        music_id = int(music_id)
        if music_id < 0:
            raise ValueError("music_id must be non-negative")
        file_id = music_id - 10000 if music_id >= 10000 else music_id
        return f"{file_id:06d}.png"

    async def start(self):
        """Create the shared HTTP session once the bot's event loop is running."""
        if self._session is None or self._session.closed:
            timeout = aiohttp.ClientTimeout(total=15, connect=5, sock_read=10)
            connector = aiohttp.TCPConnector(
                limit=40,
                limit_per_host=10,
                ttl_dns_cache=300,
            )
            self._session = aiohttp.ClientSession(
                timeout=timeout,
                connector=connector,
            )

    async def close(self):
        if self._session is not None and not self._session.closed:
            await self._session.close()

    async def _get_session(self):
        if self._session is None or self._session.closed:
            await self.start()
        return self._session

    @staticmethod
    async def _read_limited(response, max_bytes: int) -> Optional[bytes]:
        content_length = response.headers.get("Content-Length")
        if content_length:
            try:
                if int(content_length) > max_bytes:
                    logging.warning("Response exceeded the %s byte limit", max_bytes)
                    return None
            except ValueError:
                logging.warning("Ignoring invalid Content-Length header: %r", content_length)

        data = bytearray()
        async for chunk in response.content.iter_chunked(64 * 1024):
            if len(data) + len(chunk) > max_bytes:
                logging.warning("Response exceeded the %s byte limit", max_bytes)
                return None
            data.extend(chunk)
        return bytes(data)

    async def _request_json(self, method: str, url: str, **kwargs):
        session = await self._get_session()
        try:
            async with session.request(method, url, **kwargs) as response:
                if response.status != 200:
                    logging.warning("Request to %s failed: HTTP %s", url, response.status)
                    return None
                data = await self._read_limited(response, 8 * 1024 * 1024)
                if data is None:
                    return None
                try:
                    return json.loads(data.decode(response.charset or "utf-8"))
                except (UnicodeDecodeError, json.JSONDecodeError) as exc:
                    logging.warning("Invalid JSON response from %s: %s", url, exc)
                    return None
        except (aiohttp.ClientError, asyncio.TimeoutError) as exc:
            logging.warning("Request to %s failed: %s", url, exc)
            return None

    async def get_bytes(self, url: str, max_bytes: int = 8 * 1024 * 1024):
        """Fetch a bounded response body, retrying one transient network/server error."""
        session = await self._get_session()
        for attempt in range(2):
            try:
                async with session.get(url) as response:
                    if response.status in (500, 502, 503, 504) and attempt == 0:
                        continue
                    if response.status != 200:
                        logging.warning("Image request to %s failed: HTTP %s", url, response.status)
                        return None
                    return await self._read_limited(response, max_bytes)
            except (aiohttp.ClientError, asyncio.TimeoutError) as exc:
                if attempt == 0:
                    continue
                logging.warning("Image request to %s failed: %s", url, exc)
        return None

    async def get_cover_path(self, music_id: int):
        """Return a cached cover path, downloading it atomically when absent."""
        filename = self.cover_filename(music_id)
        cache_dir = os.path.join(os.path.dirname(os.path.abspath(__file__)), "assets", "covers")
        os.makedirs(cache_dir, exist_ok=True)
        filepath = os.path.join(cache_dir, filename)

        lock = self._cover_locks.setdefault(filename, asyncio.Lock())
        async with lock:
            if os.path.isfile(filepath):
                try:
                    with open(filepath, "rb") as cover:
                        if cover.read(8) == b"\x89PNG\r\n\x1a\n":
                            return filepath
                except OSError as exc:
                    logging.warning("Could not read cached cover %s: %s", filepath, exc)

            data = await self.get_bytes(self.cover_url(music_id))
            if not data or not data.startswith(b"\x89PNG\r\n\x1a\n"):
                logging.warning("Invalid or unavailable PNG cover for music ID %s", music_id)
                return None

            temporary_path = None
            try:
                with tempfile.NamedTemporaryFile(
                    mode="wb",
                    dir=cache_dir,
                    prefix=f".{filename}.",
                    suffix=".tmp",
                    delete=False,
                ) as temporary_file:
                    temporary_path = temporary_file.name
                    temporary_file.write(data)
                os.replace(temporary_path, filepath)
                return filepath
            except OSError as exc:
                logging.warning("Could not cache cover for music ID %s: %s", music_id, exc)
                if temporary_path and os.path.exists(temporary_path):
                    try:
                        os.unlink(temporary_path)
                    except OSError as cleanup_exc:
                        logging.warning("Could not remove temporary cover %s: %s", temporary_path, cleanup_exc)
                return None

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
        music_meta = await self._request_json("GET", url)
        if isinstance(music_meta, dict):
            self.music_meta = music_meta
            logging.info("Loaded %s songs metadata.", len(self.music_meta))
        elif music_meta is not None:
            logging.error("Music metadata response was not a JSON object")

    async def get_recent(self, username: str):
        """Fetches recent scores for a user."""
        url = f"{self.base_url}/api/v2/game/mai2/recent"
        return await self._request_json("POST", url, params={"username": username})

    async def get_user_rating(self, username: str):
        """Fetches user rating (top plays) for a user."""
        url = f"{self.base_url}/api/v2/game/mai2/user-rating"
        return await self._request_json("POST", url, params={"username": username})

    async def get_user_summary(self, username: str):
        """Fetches user summary including recent plays and rating composition."""
        url = f"{self.base_url}/api/v2/game/mai2/user-summary"
        return await self._request_json("POST", url, params={"username": username})

    def get_song_info(self, music_id: int):
        """Retrieves song info from loaded metadata."""
        # The metadata keys are strings, so convert ID to string
        return self.music_meta.get(str(music_id))
