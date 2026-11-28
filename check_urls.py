import asyncio

import aiohttp


BASE_URL = "https://mimixd.app/images/render/pic/"


async def check_url(session, semaphore, filename):
    async with semaphore:
        try:
            async with session.head(f"{BASE_URL}{filename}") as response:
                if response.status == 200:
                    print(f"FOUND: {BASE_URL}{filename}", flush=True)
        except (aiohttp.ClientError, asyncio.TimeoutError) as exc:
            print(f"Failed to check {filename}: {exc}", flush=True)


async def main():
    print("Checking numeric URLs...", flush=True)
    timeout = aiohttp.ClientTimeout(total=3)
    semaphore = asyncio.Semaphore(10)
    filenames = (
        filename
        for number in range(30)
        for filename in (
            f"{number}.png",
            f"{number:02d}.png",
            f"rank_{number}.png",
            f"rank_{number:02d}.png",
            f"icon_rank_{number:02d}.png",
        )
    )

    async with aiohttp.ClientSession(timeout=timeout) as session:
        await asyncio.gather(
            *(check_url(session, semaphore, filename) for filename in filenames)
        )
    print("Done.", flush=True)


if __name__ == "__main__":
    asyncio.run(main())
