import os
from dataclasses import dataclass
from typing import Mapping, Optional
from urllib.parse import urlparse

from dotenv import load_dotenv

load_dotenv()


@dataclass(frozen=True)
class ServerConfig:
    """URLs used by an AquaDX-compatible maimai server."""

    provider: str
    api_url: str
    data_url: str
    web_url: str


SERVER_PRESETS = {
    "aquadx": ServerConfig(
        provider="aquadx",
        api_url="https://aquadx.net/aqua",
        data_url="https://aquadx.net/d",
        web_url="https://aquadx.net",
    ),
    "munet": ServerConfig(
        provider="munet",
        api_url="https://portal.mumur.net",
        data_url="https://portal.mumur.net/d",
        web_url="https://portal.mumur.net",
    ),
}


def _without_trailing_slash(url: str) -> str:
    return url.rstrip("/")


def _origin(url: str) -> str:
    parsed = urlparse(url)
    if not parsed.scheme or not parsed.netloc:
        raise ValueError(f"Server URL must be absolute: {url!r}")
    return f"{parsed.scheme}://{parsed.netloc}"


def build_server_config(env: Optional[Mapping[str, str]] = None) -> ServerConfig:
    """Build provider configuration from environment variables.

    AQUADX_URL remains supported as a legacy alias for MAIMAI_API_URL.
    """

    values = os.environ if env is None else env
    provider = values.get("MAIMAI_SERVER", "aquadx").strip().lower()
    if provider not in SERVER_PRESETS:
        choices = ", ".join(sorted(SERVER_PRESETS))
        raise ValueError(f"Unsupported MAIMAI_SERVER {provider!r}; choose one of: {choices}")

    preset = SERVER_PRESETS[provider]
    api_override = values.get("MAIMAI_API_URL")
    if not api_override and provider == "aquadx":
        api_override = values.get("AQUADX_URL")
    api_url = _without_trailing_slash(api_override or preset.api_url)

    # Custom/self-hosted API URLs normally serve their website and data from
    # the same origin. Each URL can still be overridden independently.
    default_origin = _origin(api_url) if api_override else None
    web_url = _without_trailing_slash(
        values.get("MAIMAI_WEB_URL") or default_origin or preset.web_url
    )
    data_url = _without_trailing_slash(
        values.get("MAIMAI_DATA_URL")
        or (f"{default_origin}/d" if default_origin else preset.data_url)
    )

    return ServerConfig(
        provider=provider,
        api_url=api_url,
        data_url=data_url,
        web_url=web_url,
    )


DISCORD_TOKEN = os.getenv("DISCORD_TOKEN")
SERVER_CONFIG = build_server_config()

# Kept for imports used by older deployments and third-party scripts.
AQUADX_URL = SERVER_CONFIG.api_url
