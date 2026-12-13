import time
from ffpyplayer.player import MediaPlayer

song = r"C:\Users\soumy\Music\08 - Michael Jackson - Smooth Criminal.flac"

player = MediaPlayer(
    song,
   ff_opts={"af": "volume=0.7,equalizer=f=100:t=q:w=1:g=2,alimiter=limit=0.95"},
)

print("Playing for 5 seconds with bass boost...")
start = time.time()

while time.time() - start < 5:
    player.get_frame()
    time.sleep(0.05)

player.close_player()
print("Check finished")