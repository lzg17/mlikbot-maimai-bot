import asyncio
from api import AquaDXAPI

async def main():
    api = AquaDXAPI()
    await api.load_music_meta()
    
    # Simulate how main.py does it:
    music_id = 11924 # integer usually comes back from aquadx api
    song_info = api.get_song_info(music_id)
    
    print("Song Info:")
    print(song_info)

asyncio.run(main())
