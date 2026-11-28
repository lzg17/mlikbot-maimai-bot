import asyncio

async def main():
    from api import AquaDXAPI

    api = AquaDXAPI()
    try:
        await api.load_music_meta()

        # Simulate how main.py does it:
        music_id = 11924
        song_info = api.get_song_info(music_id)

        print("Song Info:")
        print(song_info)
    finally:
        await api.close()

if __name__ == "__main__":
    asyncio.run(main())
