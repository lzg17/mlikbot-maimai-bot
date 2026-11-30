# mlikbot — maimai DX Scores in Discord

maimai DX players can look up and share their scores directly in Discord
without leaving the conversation to open their server's web portal. The bot
reads profiles and scores from an AquaDX-compatible API, groups recent plays
into a credit, and renders the rating breakdown as a shareable best-50 image.

[Demo screenshot](#demo-screenshot) · [How it works](#how-it-works) · [Setup](#setup) · [Commands](#commands) · [Tests](#tests)

## Demo screenshot

<p align="center">
  <a href="https://youtu.be/fUP9GqkEPS4">
    <img src="https://i.ytimg.com/vi/fUP9GqkEPS4/hqdefault.jpg" alt="Watch the narrated mlikbot demo on YouTube" width="480">
    <br>
    ▶ Play the narrated demo on YouTube
  </a>
</p>

![Discord screenshot showing three recent-credit score cards from /rs and a best-50 score grid from /top](assets/demo.png)

*/rs shows the latest credit and /top renders the best-50 score grid with its rating breakdown.*

## How it works

The Python bot uses discord.py to handle commands, aiohttp to fetch player data,
and Pillow to draw the best-50 image. It turns the provider’s score data into a
single image with individual plays and a rating breakdown that players can
share in Discord.

## Thumbnail reliability

The bot reuses a bounded HTTP session and caches validated cover images locally.
It uploads available recent-play cover art and profile thumbnails as Discord
attachments, so the embeds still display their thumbnails if Discord cannot
reach the original image host.

## Supported servers

- AquaDX (default)
- Munet
- Custom or self-hosted AquaDX-compatible servers

Munet is based on AquaDX and exposes the same maimai API response format. The
bot keeps the API, static-data, and website URLs separate because deployments
can serve them from different paths or hosts.

## Setup

Use Python 3.11, the version verified with the offline test suite.

1. Create an application in the [Discord Developer Portal](https://discord.com/developers/applications).
   On the **Bot** page, copy the bot token and enable **Message Content Intent**
   under **Privileged Gateway Intents**. The current bot requests this intent
   at startup to support message-based commands.
2. On the **Installation** page, enable **Guild Install** and select the
   **Discord Provided Link**. Under **Default Install Settings**, add the
   `bot` and `applications.commands` scopes for **Guild Install**. Grant the
   bot **View Channels**, **Send Messages**, **Embed Links**, and **Attach Files**.
   Open the install link and add the bot to a server you can manage.
   For personal slash-command installation, also enable **User Install** and
   add its `applications.commands` scope. See [Discord's installation guide](https://docs.discord.com/developers/quick-start/getting-started).
3. Copy `.env.example` to `.env` and set `DISCORD_TOKEN` to the bot token.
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

   The bot syncs its slash commands when it connects to Discord.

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

The same commands are available with the `%` message prefix, for example
`%recent` and `%link <username>`.

## First use

1. Run `/link <username>` with your server username in Discord's `username` field.
2. Run `/recent` for your latest credit or `/top` for your best-50 image.
3. For a direct lookup, run `/recent username:example_player`, replacing
   `example_player` with the server username you want to look up.

## Tests

After installing the requirements, run the offline tests with:

```sh
python -m unittest discover -v
```

`test_parse.py` is a separate live metadata smoke test and makes an outbound
request when run directly.
