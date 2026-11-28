# mlikbot maimai bot

A Discord bot for viewing maimai DX profiles, recent plays, and best scores from
an AquaDX-compatible server.

## Supported servers

- AquaDX (default)
- Munet
- Custom or self-hosted AquaDX-compatible servers

Munet is based on AquaDX and exposes the same maimai API response format. The
bot keeps the API, static-data, and website URLs separate because deployments
can serve them from different paths or hosts.

## Setup

1. Create a Discord bot and enable the Message Content intent if you want to
   use prefix commands in addition to slash commands.
2. Copy `.env.example` to `.env`.
3. Set `DISCORD_TOKEN`.
4. Select your server:

   ```dotenv
   # AquaDX
   MAIMAI_SERVER=aquadx
   ```

   ```dotenv
   # Munet
   MAIMAI_SERVER=munet
   ```

5. Install dependencies and start the bot:

   ```sh
   python -m pip install -r requirements.txt
   python main.py
   ```

   The bot reuses a bounded HTTP session and caches validated cover images locally.
   Available recent-play and profile thumbnails are uploaded as message attachments,
   avoiding dependence on Discord fetching the image host after the response is sent.

## URL overrides

The built-in Munet preset uses `https://portal.mumur.net`. Custom deployments
can override any URL independently:

```dotenv
MAIMAI_API_URL=https://example.com/aqua
MAIMAI_DATA_URL=https://example.com/d
MAIMAI_WEB_URL=https://example.com
```

When `MAIMAI_SERVER=aquadx`, `AQUADX_URL` is still accepted as a legacy alias
for `MAIMAI_API_URL`. It is ignored by the Munet preset so an older `.env` file
cannot accidentally route Munet commands back to AquaDX.

## Commands

- `/link <username>` links a Discord user to a server username.
- `/recent [username]` shows the most recent credit.
- `/rs [username]` is an alias for `/recent`.
- `/top [username]` generates the best-50 image.
- `/profile [username]` displays the profile summary.

## Tests

After installing the requirements, run the offline tests with:

```sh
python -m unittest discover -v
```

`test_parse.py` is a separate live metadata smoke test and makes an outbound
request when run directly.
