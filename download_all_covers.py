import asyncio
import aiohttp
import os
import json
import logging
from urllib.parse import urlparse
from config import AQUADX_URL

logging.basicConfig(level=logging.INFO)
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
CACHE_DIR = os.path.join(BASE_DIR, "assets", "covers")
os.makedirs(CACHE_DIR, exist_ok=True)

async def download_all():
    # Load music meta
    parsed = urlparse(AQUADX_URL)
    base_domain = f"{parsed.scheme}://{parsed.netloc}"
    url = f"{base_domain}/d/mai2/00/all-music.json"
    
    logging.info(f"Fetching metadata from {url}")
    async with aiohttp.ClientSession() as session:
        async with session.get(url) as response:
            if response.status != 200:
                logging.error("Failed to load metadata")
                return
            music_meta = await response.json()
    
    total = len(music_meta)
    logging.info(f"Found {total} songs. Starting download...")
    
    downloaded = 0
    skipped = 0
    failed = 0
    
    async with aiohttp.ClientSession() as session:
        for music_id in music_meta.keys():
            padded_id = f"00{str(music_id).zfill(6)[2:]}"
            filename = f"{padded_id}.png"
            filepath = os.path.join(CACHE_DIR, filename)
            img_url = f"https://aquadx.net/d/mai2/music/{filename}"
            
            if os.path.exists(filepath):
                skipped += 1
                continue
                
            try:
                async with session.get(img_url, timeout=10) as resp:
                    if resp.status == 200:
                        data = await resp.read()
                        with open(filepath, 'wb') as f:
                            f.write(data)
                        downloaded += 1
                    else:
                        failed += 1
            except Exception as e:
                failed += 1
                
            # Sleep slightly to avoid spamming the server and getting blocked
            await asyncio.sleep(0.05)
            
            if (downloaded + skipped + failed) % 100 == 0:
                logging.info(f"Progress: {downloaded+skipped+failed}/{total}")

    logging.info(f"Finished! Downloaded: {downloaded}, Skipped (already exist): {skipped}, Failed: {failed}")

if __name__ == '__main__':
    asyncio.run(download_all())
