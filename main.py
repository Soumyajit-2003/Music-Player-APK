import os
import random
from pathlib import Path

from kivy.app import App
from kivy.clock import Clock
from kivy.core.window import Window
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.button import Button
from kivy.uix.label import Label
from kivy.uix.popup import Popup
from kivy.uix.scrollview import ScrollView
from kivy.uix.slider import Slider
from kivy.uix.textinput import TextInput

from audio_engine import EqualizerSound
from dialogs import (
    open_equalizer_popup,
    open_folder_picker,
    open_playlist_chooser,
    open_playlist_picker,
    open_sleep_timer_popup,
    open_sort_options,
)
from metadata_utils import (
    get_audio_format_details,
    get_track_date,
    get_track_details,
    load_cover_texture,
)
from kivy.lang import Builder
from storage_manager import load_json_file, save_json_file
from spotify_ui import build_spotify_ui


class MusicPlayerApp(App):
    def build(self):
        try:
            Builder.load_file("style.kv")
        except Exception:
            pass

        self.settings_path = Path(self.user_data_dir) / "settings.json"
        self.saved_folder = self.load_saved_folder()
        self.favorites_path = Path(self.user_data_dir) / "favorites.json"
        self.favorites = set(self.load_favorites())
        self.showing_favorites = False
        self.recent_path = Path(self.user_data_dir) / "recently_played.json"
        self.recent_songs = self.load_recent_songs()
        self.showing_recent_only = False
        self.sort_mode = "name"
        self.dark_mode = True
        self.playlists_path = Path(self.user_data_dir) / "playlists.json"
        self.playlists = self.load_playlists()
        self.active_playlist = None
        self.showing_playlist_only = False

        self.music_files = []
        self.current_index = -1
        self.shuffle_enabled = False
        self.repeat_one = False
        self.current_sound = None
        self.track_active = False
        self.is_paused = False
        self.paused_position = 0
        self.volume_level = 0.7
        self.updating_progress = False
        self.eq_enabled = True
        self.eq_bass = 2.0
        self.eq_mid = 0.0
        self.eq_treble = 0.0
        self.sleep_timer_active = False
        self.sleep_timer_end_of_track = False
        self.sleep_timer_seconds = 0

        self.root_layout = build_spotify_ui(self)

        Clock.schedule_interval(self.update_playback, 0.25)

        if self.saved_folder and Path(self.saved_folder).is_dir():
            self.scan_folder(self.saved_folder)

        self.apply_theme()
        return self.root_layout

    def open_now_playing(self, *_):
        if not self.music_files:
            self.status.text = "Choose a music folder first"
            return

        if not (0 <= self.current_index < len(self.music_files)):
            queue = self.get_play_queue()
            if not queue:
                self.status.text = "No songs are available to play"
                return
            self.play_song(queue[0])

        song_path = self.music_files[self.current_index]
        title, artist, album = self.get_track_details(song_path)

        content = BoxLayout(
            orientation="vertical",
            spacing=12,
            padding=16,
        )

        texture = load_cover_texture(song_path)
        if texture:
            from kivy.uix.image import Image

            content.add_widget(
                Image(
                    texture=texture,
                    size_hint=(1, 0.65),
                    allow_stretch=True,
                    keep_ratio=True,
                )
            )
        else:
            content.add_widget(
                Label(text="No cover art", size_hint=(1, 0.65))
            )

        content.add_widget(
            Label(text=title, font_size="24sp", bold=True, size_hint_y=None, height=40)
        )
        content.add_widget(
            Label(text=artist, font_size="18sp", size_hint_y=None, height=32)
        )
        content.add_widget(
            Label(text=album, font_size="15sp", size_hint_y=None, height=28)
        )

        controls = BoxLayout(size_hint_y=None, height=55, spacing=8)
        previous_button = Button(text="Previous")
        play_pause_button = Button(
            text="Resume" if self.is_paused else "Pause"
        )
        next_button = Button(text="Next")

        controls.add_widget(previous_button)
        controls.add_widget(play_pause_button)
        controls.add_widget(next_button)
        content.add_widget(controls)

        close_button = Button(text="Close", size_hint_y=None, height=45)
        content.add_widget(close_button)

        popup = Popup(
            title="Now Playing",
            content=content,
            size_hint=(1, 1),
            auto_dismiss=False,
        )

        def play_previous(_):
            popup.dismiss()
            self.play_previous()
            Clock.schedule_once(lambda _dt: self.open_now_playing(), 0.2)

        def play_next(_):
            popup.dismiss()
            self.play_next()
            Clock.schedule_once(lambda _dt: self.open_now_playing(), 0.2)

        def toggle_playback(_):
            self.toggle_play_pause()
            play_pause_button.text = "Resume" if self.is_paused else "Pause"

        previous_button.bind(on_press=play_previous)
        next_button.bind(on_press=play_next)
        play_pause_button.bind(on_press=toggle_playback)
        close_button.bind(on_press=popup.dismiss)

        popup.open()

    def open_queue(self, *_):
        songs = self.get_play_queue()

        content = BoxLayout(
            orientation="vertical",
            spacing=8,
            padding=10,
        )

        song_list = BoxLayout(
            orientation="vertical",
            size_hint_y=None,
            spacing=5,
        )
        song_list.bind(minimum_height=song_list.setter("height"))

        if not songs:
            song_list.add_widget(
                Label(text="The queue is empty", size_hint_y=None, height=45)
            )
        else:
            current_path = None
            if 0 <= self.current_index < len(self.music_files):
                current_path = self.music_files[self.current_index]

            for number, song_path in enumerate(songs, start=1):
                title, artist, album = self.get_track_details(song_path)
                marker = "▶ " if song_path == current_path else ""
                song_button = Button(
                    text=f"{marker}{number}. {title}\n{artist} — {album}",
                    size_hint_y=None,
                    height=60,
                    halign="left",
                    valign="middle",
                )
                song_button.bind(size=song_button.setter("text_size"))
                song_button.bind(
                    on_press=lambda _, path=song_path: self.play_from_queue(path, popup)
                )
                song_list.add_widget(song_button)

        scroll = ScrollView()
        scroll.add_widget(song_list)
        content.add_widget(scroll)

        close_button = Button(text="Close", size_hint_y=None, height=45)
        content.add_widget(close_button)

        popup = Popup(
            title="Queue",
            content=content,
            size_hint=(0.9, 0.85),
        )
        close_button.bind(on_press=popup.dismiss)
        popup.open()

    def play_from_queue(self, song_path, popup):
        popup.dismiss()
        self.play_song(song_path)


    # Storage wrappers
    def load_saved_folder(self):
        data = load_json_file(self.settings_path, {})
        return data.get("music_folder") if isinstance(data, dict) else None

    def save_music_folder(self, folder):
        if not save_json_file(self.settings_path, {"music_folder": str(folder)}):
            self.status.text = "Could not save folder setting"

    def load_favorites(self):
        data = load_json_file(self.favorites_path, [])
        return data if isinstance(data, list) else []

    def save_favorites(self):
        if not save_json_file(self.favorites_path, sorted(self.favorites)):
            self.status.text = "Could not save favorites"

    def load_recent_songs(self):
        data = load_json_file(self.recent_path, [])
        return data if isinstance(data, list) else []

    def save_recent_songs(self):
        if not save_json_file(self.recent_path, self.recent_songs, indent=2):
            self.status.text = "Could not save recent songs"

    def load_playlists(self):
        data = load_json_file(self.playlists_path, {})
        return data if isinstance(data, dict) else {}

    def save_playlists(self):
        if not save_json_file(self.playlists_path, self.playlists, indent=2):
            self.status.text = "Could not save playlists"

    # Dialog popup triggers
    def open_folder_picker(self, *_):
        open_folder_picker(self)

    def open_sort_options(self, *_):
        open_sort_options(self)

    def open_equalizer_popup(self, *_):
        open_equalizer_popup(self)

    def open_sleep_timer_popup(self, *_):
        open_sleep_timer_popup(self)

    def open_playlist_picker(self, path):
        open_playlist_picker(self, path)

    # Metadata wrappers
    def get_track_details(self, path):
        return get_track_details(path)

    def get_track_date(self, path):
        return get_track_date(path)

    def get_audio_format_details(self, path):
        return get_audio_format_details(path)

    def show_cover(self, path):
        self.cover_area.clear_widgets()
        texture = load_cover_texture(path)
        if texture:
            from kivy.uix.image import Image

            self.cover_area.add_widget(
                Image(
                    texture=texture,
                    size_hint=(1, 1),
                    allow_stretch=True,
                    keep_ratio=True,
                )
            )
        else:
            self.cover_area.add_widget(Label(text="No Cover", font_size="10sp"))

    # Equalizer logic
    def get_eq_filter_string(self):
        if not getattr(self, "eq_enabled", True):
            return "anull"
        bass = getattr(self, "eq_bass", 0.0)
        mid = getattr(self, "eq_mid", 0.0)
        treble = getattr(self, "eq_treble", 0.0)
        return f"equalizer=f=100:t=q:w=1:g={bass:.1f},equalizer=f=1000:t=q:w=1:g={mid:.1f},equalizer=f=10000:t=q:w=1:g={treble:.1f},alimiter=limit=0.95"

    def trigger_live_eq_update(self):
        Clock.unschedule(self.apply_live_equalizer)
        Clock.schedule_once(self.apply_live_equalizer, 0.2)

    def apply_live_equalizer(self, *_args):
        if self.current_sound and self.track_active and self.current_index >= 0:
            try:
                current_pos = self.current_sound.get_pos()
                was_paused = self.is_paused
                song_path = self.music_files[self.current_index]

                self.current_sound.stop()
                sound = EqualizerSound(
                    source=str(song_path),
                    eq_filter=self.get_eq_filter_string(),
                )
                self.current_sound = sound
                self.current_sound.volume = self.volume_level

                if not was_paused:
                    self.current_sound.play()
                self.current_sound.seek(current_pos)
            except Exception as err:
                print("EQ live update error:", err)

    # Sleep timer logic
    def set_sleep_timer(self, minutes=None, end_of_track=False):
        if end_of_track:
            self.sleep_timer_active = True
            self.sleep_timer_end_of_track = True
            self.sleep_timer_seconds = 0
            self.sleep_timer_button.text = "Sleep Timer (End of Track)"
            self.status.text = "Sleep timer set: Stop at end of current track"
        elif minutes is not None and minutes > 0:
            self.sleep_timer_active = True
            self.sleep_timer_end_of_track = False
            self.sleep_timer_seconds = float(minutes * 60)
            mins = int(self.sleep_timer_seconds) // 60
            secs = int(self.sleep_timer_seconds) % 60
            self.sleep_timer_button.text = f"Sleep Timer ({mins:02d}:{secs:02d})"
            self.status.text = f"Sleep timer set for {minutes} minute(s)"
        else:
            self.cancel_sleep_timer()

    def cancel_sleep_timer(self):
        self.sleep_timer_active = False
        self.sleep_timer_end_of_track = False
        self.sleep_timer_seconds = 0
        if hasattr(self, "sleep_timer_button"):
            self.sleep_timer_button.text = "Sleep Timer: Off"

    # Playlists & favorites
    def filter_songs(self, _input, query):
        query = query.strip().casefold()
        matching_songs = []
        for path in self.get_play_queue():
            if self.showing_favorites and str(path) not in self.favorites:
                continue

            details = " ".join(self.get_track_details(path)).casefold()
            if query in path.name.casefold() or query in details:
                matching_songs.append(path)

        matching_songs = self.sort_songs(matching_songs)
        self.display_songs(matching_songs)

    def select_sort_mode(self, mode, popup):
        self.sort_mode = mode.lower()
        self.sort_button.text = f"Sort: {mode}"
        popup.dismiss()
        self.filter_songs(self.search_input, self.search_input.text)

    def toggle_theme(self, *_):
        self.dark_mode = not self.dark_mode
        self.theme_button.text = (
            "Theme: Dark" if self.dark_mode else "Theme: Light"
        )
        self.apply_theme()

    def apply_theme(self):
        if self.dark_mode:
            Window.clearcolor = (0.07, 0.08, 0.11, 1)
            foreground = (0.95, 0.96, 0.98, 1)
            button_background = (0.16, 0.19, 0.25, 1)
            input_background = (0.11, 0.13, 0.17, 1)
            input_foreground = (1, 1, 1, 1)
        else:
            Window.clearcolor = (0.92, 0.94, 0.96, 1)
            foreground = (0.1, 0.12, 0.16, 1)
            button_background = (0.82, 0.85, 0.9, 1)
            input_background = (1, 1, 1, 1)
            input_foreground = (0.1, 0.1, 0.1, 1)

        for widget in self.root_layout.walk():
            if isinstance(widget, TextInput):
                widget.background_color = input_background
                widget.foreground_color = input_foreground
                widget.hint_text_color = (0.45, 0.45, 0.45, 1)

            elif isinstance(widget, Button):
                if getattr(widget, "spotify_accent", False):
                    widget.background_color = (
                        (0.12, 0.82, 0.38, 1)
                        if self.dark_mode
                        else (0.12, 0.58, 0.30, 1)
                    )
                    widget.color = (0.03, 0.06, 0.04, 1)
                else:
                    widget.background_color = button_background
                    widget.color = foreground

            elif isinstance(widget, Label):
                if widget == getattr(self, "audio_info_label", None):
                    widget.color = (
                        (0.35, 0.75, 1.0, 1)
                        if self.dark_mode
                        else (0.1, 0.4, 0.85, 1)
                    )
                elif getattr(widget, "spotify_brand", False):
                    widget.color = (
                        (0.12, 0.82, 0.38, 1)
                        if self.dark_mode
                        else (0.12, 0.58, 0.30, 1)
                    )
                elif getattr(widget, "spotify_muted", False):
                    widget.color = (
                        (0.62, 0.66, 0.69, 1)
                        if self.dark_mode
                        else (0.38, 0.41, 0.44, 1)
                    )
                else:
                    widget.color = foreground

    def sort_songs(self, songs):
        if self.sort_mode == "artist":
            return sorted(
                songs,
                key=lambda path: self.get_track_details(path)[1].casefold(),
            )
        if self.sort_mode == "album":
            return sorted(
                songs,
                key=lambda path: self.get_track_details(path)[2].casefold(),
            )
        if self.sort_mode == "date":
            return sorted(
                songs,
                key=lambda path: self.get_track_date(path) or "9999",
            )
        return sorted(
            songs,
            key=lambda path: self.get_track_details(path)[0].casefold(),
        )

    def get_play_queue(self):
        if self.showing_recent_only:
            return [
                Path(song_path)
                for song_path in self.recent_songs
                if Path(song_path).is_file()
            ]

        if self.showing_playlist_only and self.active_playlist:
            return [
                Path(song_path)
                for song_path in self.playlists.get(self.active_playlist, [])
                if Path(song_path).is_file()
            ]

        return self.music_files

    def toggle_playlist_view(self, *_):
        if self.showing_playlist_only:
            self.showing_playlist_only = False
            self.playlist_view_button.text = "Playlists"
            self.filter_songs(self.search_input, self.search_input.text)
            return

        open_playlist_chooser(self)

    def open_selected_playlist(self, name, popup):
        self.active_playlist = name
        self.showing_playlist_only = True
        self.playlist_view_button.text = f"Playlist: {name}"
        popup.dismiss()
        self.filter_songs(self.search_input, self.search_input.text)
        self.status.text = f"Showing playlist: {name}"

    def display_songs(self, songs):
        self.file_list.clear_widgets()

        for path in songs:
            title, artist, album = self.get_track_details(path)

            row = BoxLayout(size_hint_y=None, height=65, spacing=8)

            song_button = Button(
                text=f"  {title}\n  {artist} — {album}",
                halign="left",
                valign="middle",
            )
            song_button.bind(size=song_button.setter("text_size"))
            song_button.bind(
                on_press=lambda _, song_path=path: self.play_song(song_path)
            )

            favorite_button = Button(
                text="Saved" if str(path) in self.favorites else "Favorite",
                size_hint_x=None,
                width=85,
            )
            favorite_button.bind(
                on_press=lambda _, song_path=path: self.toggle_favorite(song_path)
            )

            if self.showing_playlist_only and self.active_playlist:
                add_button = Button(text="- Remove", size_hint_x=None, width=80)
                add_button.bind(
                    on_press=lambda _, song_path=path: self.remove_song_from_playlist(
                        song_path
                    )
                )
            else:
                add_button = Button(text="+ Add", size_hint_x=None, width=70)
                add_button.bind(
                    on_press=lambda _, song_path=path: self.open_playlist_picker(
                        song_path
                    )
                )

            row.add_widget(song_button)
            row.add_widget(favorite_button)
            row.add_widget(add_button)
            self.file_list.add_widget(row)

        self.apply_theme()

    def add_song_to_playlist(self, path):
        if not self.active_playlist:
            self.status.text = "Create or select a playlist first"
            return

        songs = self.playlists.setdefault(self.active_playlist, [])
        song_path = str(path)

        if song_path in songs:
            self.status.text = "That song is already in this playlist"
            return

        songs.append(song_path)
        self.save_playlists()
        self.status.text = f"Added {path.name} to {self.active_playlist}"

    def add_song_to_named_playlist(self, path, playlist_name, popup):
        songs = self.playlists.setdefault(playlist_name, [])
        song_path = str(path)

        if song_path in songs:
            self.status.text = f"That song is already in {playlist_name}"
        else:
            songs.append(song_path)
            self.save_playlists()
            self.status.text = f"Added {path.name} to {playlist_name}"

        popup.dismiss()

        if self.showing_playlist_only and self.active_playlist == playlist_name:
            self.filter_songs(self.search_input, self.search_input.text)

    def remove_song_from_playlist(self, path):
        if not self.active_playlist:
            return

        songs = self.playlists.get(self.active_playlist, [])
        song_path = str(path)

        if song_path in songs:
            songs.remove(song_path)
            self.save_playlists()
            self.status.text = f"Removed {path.name} from {self.active_playlist}"
            self.filter_songs(self.search_input, self.search_input.text)

    def toggle_recent_view(self, *_):
        self.showing_recent_only = not self.showing_recent_only

        if self.showing_recent_only:
            self.showing_playlist_only = False
            self.showing_favorites = False
            self.recent_button.text = "All Songs"
            self.playlist_view_button.text = "Playlists"
            self.favorites_filter_button.text = "Favorites"
        else:
            self.recent_button.text = "Recent"

        self.filter_songs(self.search_input, self.search_input.text)

    def create_playlist(self, *_):
        name = self.playlist_name_input.text.strip()

        if not name:
            self.status.text = "Enter a playlist name first"
            return

        if name not in self.playlists:
            self.playlists[name] = []

        self.active_playlist = name
        self.save_playlists()
        self.playlist_name_input.text = ""
        self.status.text = f"Playlist selected: {name}"

    def toggle_favorite(self, path):
        path_text = str(path)

        if path_text in self.favorites:
            self.favorites.remove(path_text)
        else:
            self.favorites.add(path_text)

        self.save_favorites()
        self.filter_songs(self.search_input, self.search_input.text)

    def toggle_favorites_view(self, *_):
        self.showing_favorites = not self.showing_favorites

        if self.showing_favorites:
            self.favorites_filter_button.text = "All Songs"
        else:
            self.favorites_filter_button.text = "Favorites"

        self.filter_songs(self.search_input, self.search_input.text)

    def scan_folder(self, folder, popup=None):
        if popup:
            popup.dismiss()

        folder = Path(folder)
        if folder.is_file():
            folder = folder.parent

        if not folder.is_dir():
            self.status.text = "That folder could not be found. Choose it again."
            return

        self.saved_folder = str(folder)
        self.save_music_folder(folder)
        self.file_list.clear_widgets()

        try:
            self.music_files = sorted(
                [
                    path for path in folder.iterdir()
                    if path.is_file()
                    and path.suffix.lower() in {".mp3", ".flac", ".wav", ".m4a"}
                ],
                key=lambda path: path.name.lower(),
            )
        except OSError as error:
            self.status.text = f"Could not read this folder: {error}"
            return

        self.current_index = -1
        self.status.text = f"Found {len(self.music_files)} music file(s) in {folder}"

        self.filter_songs(self.search_input, self.search_input.text)

    def play_song(self, song_path):
        if self.current_sound:
            self.current_sound.stop()

        try:
            sound = EqualizerSound(
                source=str(song_path),
                eq_filter=self.get_eq_filter_string(),
            )

            if sound is None:
                self.status.text = f"Could not load {song_path.name}"
                return

            sound.volume = self.volume_level
            sound.play()

            self.current_sound = sound
            self.show_cover(song_path)
            self.current_index = self.music_files.index(Path(song_path))

            song_text = str(Path(song_path))
            self.recent_songs = [song_text] + [
                item for item in self.recent_songs if item != song_text
            ]
            self.recent_songs = self.recent_songs[:50]
            self.save_recent_songs()

            self.track_active = True
            self.is_paused = False
            self.paused_position = 0

            duration = max(sound.length, 1)
            self.updating_progress = True
            self.progress_slider.max = duration
            self.progress_slider.value = 0
            self.updating_progress = False

            if hasattr(self, "audio_info_label"):
                self.audio_info_label.text = self.get_audio_format_details(song_path)

            if hasattr(self, "play_pause_button"):
                self.play_pause_button.text = "Pause"

            self.status.text = f"Playing: {song_path.name}"
        except Exception as error:
            self.status.text = f"Could not play {song_path.name}: {error}"

    def toggle_play_pause(self, *_):
        if self.track_active:
            if self.is_paused:
                self.resume_song()
            else:
                self.pause_song()
            return

        queue = self.get_play_queue()
        if queue:
            if 0 <= self.current_index < len(self.music_files):
                self.play_song(self.music_files[self.current_index])
            else:
                self.play_song(queue[0])

    def pause_song(self, *_):
        if self.current_sound and self.current_sound.state == "play":
            self.paused_position = self.current_sound.get_pos()
            self.current_sound.stop()
            self.is_paused = True
            self.status.text = "Paused"
            self.play_pause_button.text = "Play"

    def resume_song(self, *_):
        if self.current_sound and self.is_paused:
            sound = self.current_sound
            position = self.paused_position
            sound.play()
            Clock.schedule_once(lambda _dt: sound.seek(position), 0.15)
            self.is_paused = False
            self.status.text = "Playing"
            self.play_pause_button.text = "Pause"

    def stop_song(self, *_):
        if self.current_sound:
            self.current_sound.stop()

        self.track_active = False
        self.is_paused = False
        self.paused_position = 0
        self.updating_progress = True
        self.progress_slider.value = 0
        self.updating_progress = False
        self.time_label.text = "00:00 / 00:00"
        self.status.text = "Stopped"
        if hasattr(self, "audio_info_label"):
            self.audio_info_label.text = "No track playing"
        if hasattr(self, "play_pause_button"):
            self.play_pause_button.text = "Play"

    def play_previous(self, *_):
        queue = self.get_play_queue()
        if not queue:
            return

        current_path = None
        if 0 <= self.current_index < len(self.music_files):
            current_path = self.music_files[self.current_index]

        try:
            position = queue.index(current_path)
        except ValueError:
            position = 0

        self.play_song(queue[(position - 1) % len(queue)])

    def play_next(self, *_):
        queue = self.get_play_queue()
        if not queue:
            return

        current_path = None
        if 0 <= self.current_index < len(self.music_files):
            current_path = self.music_files[self.current_index]

        if self.shuffle_enabled and len(queue) > 1:
            choices = [path for path in queue if path != current_path]
            self.play_song(random.choice(choices))
            return

        try:
            position = queue.index(current_path)
        except ValueError:
            position = -1

        self.play_song(queue[(position + 1) % len(queue)])

    def toggle_shuffle(self, *_):
        self.shuffle_enabled = not self.shuffle_enabled
        state = "On" if self.shuffle_enabled else "Off"
        self.shuffle_button.text = f"Shuffle: {state}"

    def toggle_repeat_one(self, *_):
        self.repeat_one = not self.repeat_one
        state = "On" if self.repeat_one else "Off"
        self.repeat_button.text = f"Repeat: {state}"

    def change_volume(self, _slider, value):
        self.volume_level = value / 100
        self.volume_label.text = f"Volume: {int(value)}%"
        if self.current_sound:
            self.current_sound.volume = self.volume_level

    def seek_song(self, _slider, value):
        if (
            not self.updating_progress
            and self.current_sound
            and self.current_sound.state == "play"
        ):
            try:
                self.current_sound.seek(value)
            except Exception as error:
                self.status.text = f"Could not seek in this song: {error}"

    def update_playback(self, _dt):
        if self.sleep_timer_active and not self.sleep_timer_end_of_track:
            self.sleep_timer_seconds -= _dt
            if self.sleep_timer_seconds <= 0:
                self.stop_song()
                self.cancel_sleep_timer()
                self.status.text = "Sleep timer finished. Playback stopped."
                return
            else:
                mins = int(self.sleep_timer_seconds) // 60
                secs = int(self.sleep_timer_seconds) % 60
                self.sleep_timer_button.text = f"Sleep Timer ({mins:02d}:{secs:02d})"

        if not self.current_sound or not self.track_active:
            return

        if self.is_paused:
            return

        if self.current_sound.state == "stop":
            self.track_active = False

            if self.sleep_timer_active and self.sleep_timer_end_of_track:
                self.cancel_sleep_timer()
                self.status.text = "Sleep timer finished (End of track). Playback stopped."
                return

            if self.repeat_one and self.current_index >= 0:
                self.play_song(self.music_files[self.current_index])
            else:
                self.play_next()

            return
 
        position = max(0, self.current_sound.get_pos())
        duration = max(0, self.current_sound.length)

        self.updating_progress = True
        self.progress_slider.max = max(duration, 1)
        self.progress_slider.value = min(position, duration)
        self.updating_progress = False

        self.time_label.text = (
            f"{self.format_time(position)} / {self.format_time(duration)}"
        )

    @staticmethod
    def format_time(seconds):
        seconds = max(0, int(seconds))
        return f"{seconds // 60:02}:{seconds % 60:02}"


if __name__ == "__main__":
    MusicPlayerApp().run()
