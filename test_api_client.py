import os
from pathlib import Path
import unittest

from aiohttp import web

from api import AquaDXAPI
from config import ServerConfig


class APIClientTests(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        self.cover_requests = 0
        self.generated_cover_created = False
        self.cover_data = (
            Path(__file__).parent / "assets" / "covers" / "001924.png"
        ).read_bytes()
        app = web.Application()
        app.router.add_get("/d/mai2/00/all-music.json", self.music_meta)
        app.router.add_post("/aqua/api/v2/game/mai2/user-summary", self.user_summary)
        app.router.add_get("/d/mai2/music/{filename}", self.cover)
        app.router.add_get("/large", self.large_response)
        self.runner = web.AppRunner(app)
        await self.runner.setup()
        self.site = web.TCPSite(self.runner, "127.0.0.1", 0)
        await self.site.start()
        port = self.site._server.sockets[0].getsockname()[1]
        self.base_url = f"http://127.0.0.1:{port}"
        self.api = AquaDXAPI(
            ServerConfig(
                provider="test",
                api_url=f"{self.base_url}/aqua",
                data_url=f"{self.base_url}/d",
                web_url=self.base_url,
            )
        )
        await self.api.start()

    async def asyncTearDown(self):
        await self.api.close()
        await self.runner.cleanup()
        if self.generated_cover_created:
            if os.path.exists(self.generated_cover_path):
                os.unlink(self.generated_cover_path)

    async def music_meta(self, request):
        return web.json_response({"11924": {"name": "Test song"}})

    async def user_summary(self, request):
        return web.json_response({"name": "Test player"})

    async def cover(self, request):
        self.cover_requests += 1
        return web.Response(body=self.cover_data, content_type="image/png")

    async def large_response(self, request):
        return web.Response(body=b"0123456789")

    async def test_reuses_session_for_api_requests(self):
        session = self.api._session

        await self.api.load_music_meta()
        summary = await self.api.get_user_summary("Test player")

        self.assertEqual(self.api.music_meta["11924"]["name"], "Test song")
        self.assertEqual(summary["name"], "Test player")
        self.assertIs(self.api._session, session)

    async def test_session_can_be_recreated_after_close(self):
        first_session = self.api._session

        await self.api.close()
        await self.api.start()

        self.assertTrue(first_session.closed)
        self.assertIsNot(self.api._session, first_session)

    async def test_limits_download_size(self):
        data = await self.api.get_bytes(f"{self.base_url}/large", max_bytes=4)

        self.assertIsNone(data)

    async def test_cover_is_cached_and_reused(self):
        music_id = 900001
        self.generated_cover_path = os.path.join(
            os.path.dirname(__file__),
            "assets",
            "covers",
            self.api.cover_filename(music_id),
        )
        if os.path.exists(self.generated_cover_path):
            self.skipTest("The temporary test cover path is already occupied")

        first_path = await self.api.get_cover_path(music_id)
        self.generated_cover_created = bool(first_path and os.path.exists(first_path))
        second_path = await self.api.get_cover_path(music_id)

        self.assertEqual(first_path, second_path)
        self.assertEqual(self.cover_requests, 1)
        with open(first_path, "rb") as cover:
            self.assertEqual(cover.read(8), b"\x89PNG\r\n\x1a\n")


if __name__ == "__main__":
    unittest.main()
