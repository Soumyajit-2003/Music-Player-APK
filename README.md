# Music Player

A desktop music player built with Python, Kivy, FFpyPlayer, and Mutagen.

## Features

- **Audio Playback**: Supports `.mp3`, `.flac`, `.wav`, and `.m4a` files with play/pause, previous/next, seek bar, volume slider, shuffle, and repeat-one controls.
- **3-Band Equalizer**: Live Bass (`100 Hz`), Mid (`1 kHz`), and Treble (`10 kHz`) adjustments (`-12` to `+12 dB`) with presets (*Flat*, *Bass Boost*, *Treble*, *Rock*, *Pop*, *Vocal*) via FFmpeg filters (`ffpyplayer`).
- **Library & Playlists**: Folder scanner, live search filtering, sorting (*Name*, *Artist*, *Album*, *Date*), favorites, recently played tracks, queue viewer, and custom playlists saved as JSON.
- **Metadata & Cover Art**: Reads track title, artist, album, release date, audio format details, and embedded album artwork using `mutagen`.
- **Sleep Timer**: Stop playback after `5`, `15`, `30`, `45`, `60` minutes, a custom duration, or at the end of the current track.
- **Now Playing & Themes**: Dedicated Now Playing popup with cover art and Dark/Light theme toggle.

## Project Structure

- `main.py` — Application entry point (`MusicPlayerApp`) and playback/library logic
- `spotify_ui.py` — Main desktop layout, sidebar, song list, and bottom mini-player
- `audio_engine.py` — `EqualizerSound` wrapper around `SoundFFPy` / `ffpyplayer`
- `dialogs.py` — Popups for folder selection, sorting, equalizer, sleep timer, and playlists
- `metadata_utils.py` — Tag parsing, audio format details, and album cover loading
- `storage_manager.py` — JSON persistence helpers for settings, favorites, recents, and playlists
- `style.kv` — Kivy widget styling rules
- `requirements.txt` — Python package dependencies

## Setup & Run

1. **Create and activate a virtual environment** (Python 3.12–3.14):

   ```powershell
   python -m venv .venv
   .\.venv\Scripts\Activate.ps1
   ```

2. **Install dependencies**:

   ```powershell
   python -m pip install --upgrade pip setuptools wheel
   pip install -r requirements.txt
   ```

3. **Run the application**:

   ```powershell
   python main.py
   ```
