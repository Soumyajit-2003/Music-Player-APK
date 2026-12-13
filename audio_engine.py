import os
import time

os.environ["KIVY_AUDIO"] = "ffpyplayer"

from ffpyplayer.player import MediaPlayer
from kivy.core.audio.audio_ffpyplayer import SoundFFPy


class EqualizerSound(SoundFFPy):
    def __init__(self, **kwargs):
        self.eq_filter = kwargs.pop(
            "eq_filter", "equalizer=f=100:t=q:w=1:g=2,alimiter=limit=0.95"
        )
        super().__init__(**kwargs)

    def load(self):
        self.unload()

        ff_opts = {
            "vn": True,
            "sn": True,
            "af": getattr(
                self,
                "eq_filter",
                "equalizer=f=100:t=q:w=1:g=2,alimiter=limit=0.95",
            ),
        }

        self._ffplayer = MediaPlayer(
            self.source,
            callback=self._player_callback,
            loglevel="info",
            ff_opts=ff_opts,
        )

        player = self._ffplayer
        player.set_volume(self.volume)
        player.toggle_pause()
        self._state = "paused"

        start = time.perf_counter()
        while (
            player.get_metadata()["duration"] is None
            and not self.quitted
            and time.perf_counter() - start < 10
        ):
            time.sleep(0.005)
