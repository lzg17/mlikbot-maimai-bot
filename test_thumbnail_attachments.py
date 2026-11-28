import unittest
from pathlib import Path
from unittest.mock import patch

import main


class FakeAPI:
    async def get_user_summary(self, username):
        if username == "recent-user":
            return {
                "name": "Recent",
                "recent": [
                    {
                        "musicId": 11924,
                        "achievement": 1005000,
                        "level": 3,
                        "trackNo": 1,
                        "userPlayDate": "2026-01-02 03:04:05",
                        "loginDate": "2026-01-02",
                    }
                ],
            }
        return {
            "name": "Profile",
            "aquaUser": {"profilePicture": "avatar.png"},
            "ratingComposition": {"best35": None, "best15": None},
            "ranks": [],
            "serverRank": 1,
            "totalScore": 10,
            "rating": 20,
            "plays": 3,
            "totalPlayTime": 60,
        }

    async def get_cover_path(self, music_id):
        return str(Path(__file__).parent / "assets" / "covers" / "001924.png")

    async def get_bytes(self, url, max_bytes=8 * 1024 * 1024):
        path = Path(__file__).parent / "assets" / "covers" / "001924.png"
        return path.read_bytes()

    def cover_url(self, music_id):
        return "https://example.invalid/cover.png"

    def get_song_info(self, music_id):
        return {"name": "Song", "notes": [{"lv": 12}] * 5}

    def profile_picture_url(self, filename):
        return "https://example.invalid/avatar.png"

    def default_profile_picture_url(self):
        return "https://example.invalid/default.png"

    def profile_url(self, username):
        return "https://example.invalid/profile"


class FakeMessage:
    async def edit(self, **kwargs):
        self.edited = kwargs


class FakeContext:
    author = type("Author", (), {"id": 42})()

    def __init__(self):
        self.sent = []
        self.message = FakeMessage()

    async def send(self, *args, **kwargs):
        self.sent.append((args, kwargs))
        return self.message

    async def defer(self):
        pass


class ThumbnailAttachmentTests(unittest.IsolatedAsyncioTestCase):
    async def test_recent_uses_cached_cover_attachment(self):
        context = FakeContext()
        with patch("main.api", FakeAPI()):
            await main.recent_score.callback(context, "recent-user")

        edit = context.message.edited
        self.assertEqual(edit["embeds"][0].thumbnail.url, "attachment://recent_cover_0.png")
        self.assertEqual(len(edit["attachments"]), 1)
        edit["attachments"][0].close()

    async def test_profile_uses_uploaded_picture_attachment(self):
        context = FakeContext()
        with patch("main.api", FakeAPI()):
            await main.profile.callback(context, "profile-user")

        sent = context.sent[-1][1]
        self.assertEqual(sent["embed"].thumbnail.url, "attachment://profile_picture.png")
        self.assertEqual(sent["file"].filename, "profile_picture.png")
        sent["file"].close()


if __name__ == "__main__":
    unittest.main()
