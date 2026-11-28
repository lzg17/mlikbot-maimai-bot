import sys
import types
import unittest

# Allow these configuration-only tests to run in lightweight environments
# before the runtime dependencies have been installed.
if "dotenv" not in sys.modules:
    try:
        import dotenv  # noqa: F401
    except ModuleNotFoundError:
        sys.modules["dotenv"] = types.SimpleNamespace(load_dotenv=lambda: None)

if "aiohttp" not in sys.modules:
    try:
        import aiohttp  # noqa: F401
    except ModuleNotFoundError:
        sys.modules["aiohttp"] = types.SimpleNamespace()

from api import AquaDXAPI
from config import build_server_config


class ServerConfigTests(unittest.TestCase):
    def test_aquadx_is_the_default(self):
        config = build_server_config({})

        self.assertEqual(config.provider, "aquadx")
        self.assertEqual(config.api_url, "https://aquadx.net/aqua")
        self.assertEqual(config.data_url, "https://aquadx.net/d")
        self.assertEqual(config.web_url, "https://aquadx.net")

    def test_munet_preset(self):
        config = build_server_config({"MAIMAI_SERVER": "munet"})

        self.assertEqual(config.provider, "munet")
        self.assertEqual(config.api_url, "https://portal.mumur.net")
        self.assertEqual(config.data_url, "https://portal.mumur.net/d")
        self.assertEqual(config.web_url, "https://portal.mumur.net")

    def test_custom_api_uses_its_origin_for_web_and_data(self):
        config = build_server_config(
            {"MAIMAI_API_URL": "https://mai.example.test/aqua/"}
        )

        self.assertEqual(config.api_url, "https://mai.example.test/aqua")
        self.assertEqual(config.data_url, "https://mai.example.test/d")
        self.assertEqual(config.web_url, "https://mai.example.test")

    def test_urls_can_be_overridden_independently(self):
        config = build_server_config(
            {
                "MAIMAI_SERVER": "munet",
                "MAIMAI_DATA_URL": "https://data.example.test/static/",
                "MAIMAI_WEB_URL": "https://profiles.example.test/",
            }
        )

        self.assertEqual(config.api_url, "https://portal.mumur.net")
        self.assertEqual(config.data_url, "https://data.example.test/static")
        self.assertEqual(config.web_url, "https://profiles.example.test")

    def test_legacy_aquadx_url_override_still_works(self):
        config = build_server_config(
            {"AQUADX_URL": "http://localhost:8080/aqua/"}
        )

        self.assertEqual(config.api_url, "http://localhost:8080/aqua")
        self.assertEqual(config.data_url, "http://localhost:8080/d")
        self.assertEqual(config.web_url, "http://localhost:8080")

    def test_munet_ignores_legacy_aquadx_override(self):
        config = build_server_config(
            {
                "MAIMAI_SERVER": "munet",
                "AQUADX_URL": "https://old-aquadx.example.test/aqua",
            }
        )

        self.assertEqual(config.api_url, "https://portal.mumur.net")

    def test_unknown_provider_is_rejected(self):
        with self.assertRaisesRegex(ValueError, "Unsupported MAIMAI_SERVER"):
            build_server_config({"MAIMAI_SERVER": "unknown"})


class ProviderUrlTests(unittest.TestCase):
    def test_munet_api_and_asset_routes(self):
        api = AquaDXAPI(build_server_config({"MAIMAI_SERVER": "munet"}))

        self.assertEqual(
            api.music_meta_url(),
            "https://portal.mumur.net/d/mai2/00/all-music.json",
        )
        self.assertEqual(
            api.cover_url(11924),
            "https://portal.mumur.net/d/mai2/music/001924.png",
        )
        self.assertEqual(
            api.profile_url("Test User"),
            "https://portal.mumur.net/u/Test%20User/mai2",
        )
        self.assertEqual(
            api.profile_picture_url("portrait name.png"),
            "https://portal.mumur.net/uploads/net/portrait/portrait%20name.png",
        )

    def test_cover_filename_maps_standard_and_dx_ids(self):
        self.assertEqual(AquaDXAPI.cover_filename(1924), "001924.png")
        self.assertEqual(AquaDXAPI.cover_filename(11924), "001924.png")
        self.assertEqual(AquaDXAPI.cover_filename("11924"), "001924.png")
        self.assertEqual(AquaDXAPI.cover_filename(20000), "010000.png")

    def test_cover_filename_rejects_negative_ids(self):
        with self.assertRaises(ValueError):
            AquaDXAPI.cover_filename(-1)


if __name__ == "__main__":
    unittest.main()
