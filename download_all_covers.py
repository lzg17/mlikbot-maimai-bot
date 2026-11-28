import asyncio
import logging
import os

from api import AquaDXAPI
from gen_top import get_cover_path


logging.basicConfig(level=logging.INFO)
api = AquaDXAPI()


async def download_all():
    try:
        await api.load_music_meta()
        music_meta = api.music_meta
        if not music_meta:
            logging.error("No music metadata was loaded; no covers were downloaded.")
            return

        total = len(music_meta)
        downloaded = 0
        skipped = 0
        failed = 0
        cache_dir = os.path.join(os.path.dirname(os.path.abspath(__file__)), "assets", "covers")

        for index, music_id in enumerate(music_meta):
            filepath = os.path.join(cache_dir, api.cover_filename(music_id))
            existed = os.path.isfile(filepath)
            cover_path = await get_cover_path(music_id, api)

            if cover_path:
                if existed:
                    skipped += 1
                else:
                    downloaded += 1
            else:
                failed += 1

            if not existed:
                await asyncio.sleep(0.05)

            if (index + 1) % 100 == 0:
                logging.info("Progress: %s/%s", index + 1, total)

        logging.info(
            "Finished! Downloaded: %s, Skipped (already exist): %s, Failed: %s",
            downloaded,
            skipped,
            failed,
        )
    finally:
        await api.close()


if __name__ == "__main__":
    asyncio.run(download_all())
