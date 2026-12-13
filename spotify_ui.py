"""Spotify-inspired Kivy layout for MusicPlayerApp.

Copy this file into the Music Player APK project folder, then connect it
from MusicPlayerApp.build() as described in the chat.
"""

from pathlib import Path

from kivy.metrics import dp
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.button import Button
from kivy.uix.label import Label
from kivy.uix.scrollview import ScrollView
from kivy.uix.slider import Slider
from kivy.uix.textinput import TextInput
from kivy.uix.image import Image

from metadata_utils import load_cover_texture


BG = (0.055, 0.065, 0.075, 1)
PANEL = (0.09, 0.105, 0.12, 1)
PANEL_LIGHT = (0.13, 0.15, 0.17, 1)
ACCENT = (0.12, 0.82, 0.38, 1)
TEXT = (0.94, 0.95, 0.96, 1)
MUTED = (0.62, 0.66, 0.69, 1)


def _button(text, callback=None, *, height=dp(40), width=None, accent=False):
    button = Button(
        text=text,
        size_hint_y=None,
        height=height,
        color=BG if accent else TEXT,
        background_normal="",
        background_down="",
        background_color=ACCENT if accent else PANEL_LIGHT,
        font_size="14sp",
    )
    button.spotify_accent = accent
    if width is not None:
        button.size_hint_x = None
        button.width = width
    if callback:
        button.bind(on_press=callback)
    return button


def _label(text, *, size=14, color=TEXT, bold=False, height=None):
    label = Label(
        text=text,
        color=color,
        bold=bold,
        font_size=f"{size}sp",
        halign="left",
        valign="middle",
        size_hint_y=None,
        height=height or dp(28),
    )
    label.spotify_brand = color == ACCENT
    label.spotify_muted = color == MUTED
    label.bind(size=lambda widget, _size: setattr(widget, "text_size", (widget.width, None)))
    return label


def _section_title(text):
    return _label(text, size=19, bold=True, height=dp(36))


def _home_view(app, *_):
    app.showing_favorites = False
    app.showing_recent_only = False
    app.showing_playlist_only = False
    app.favorites_filter_button.text = "Favorites"
    app.recent_button.text = "Recently Played"
    app.playlist_view_button.text = "Playlists"
    app.filter_songs(app.search_input, app.search_input.text)


def build_spotify_ui(app):
    """Build the new library layout and attach existing app callbacks."""
    root = BoxLayout(orientation="vertical", spacing=0, padding=0)
    app.root_layout = root

    # Main area: navigation on the left, library content on the right.
    body = BoxLayout(orientation="horizontal", spacing=0)
    sidebar = BoxLayout(
        orientation="vertical",
        size_hint_x=None,
        width=dp(205),
        padding=(dp(14), dp(16), dp(12), dp(12)),
        spacing=dp(8),
    )
    sidebar.canvas.before.clear()
    with sidebar.canvas.before:
        from kivy.graphics import Color, Rectangle
        Color(*BG)
        sidebar._background = Rectangle(pos=sidebar.pos, size=sidebar.size)
    sidebar.bind(
        pos=lambda widget, value: setattr(widget._background, "pos", value),
        size=lambda widget, value: setattr(widget._background, "size", value),
    )

    brand = _label("MUSIC PLAYER", size=18, color=ACCENT, bold=True, height=dp(48))
    sidebar.add_widget(brand)
    sidebar.add_widget(_label("YOUR MUSIC", size=10, color=MUTED, height=dp(22)))

    app.favorites_filter_button = _button(
        "♡   Favorites", app.toggle_favorites_view
    )
    app.recent_button = _button(
        "◷   Recently Played", app.toggle_recent_view
    )
    app.playlist_view_button = _button(
        "♫   Playlists", app.toggle_playlist_view
    )

    sidebar.add_widget(_button("Home", lambda *_: _home_view(app), accent=True))
    sidebar.add_widget(_button("▦   Your Library", lambda *_: _home_view(app)))
    sidebar.add_widget(_button("⌕   Search", lambda *_: setattr(app.search_input, "focus", True)))
    sidebar.add_widget(app.favorites_filter_button)
    sidebar.add_widget(app.recent_button)
    sidebar.add_widget(app.playlist_view_button)

    sidebar.add_widget(_label("PLAYLISTS", size=10, color=MUTED, height=dp(24)))
    app.playlist_name_input = TextInput(
        hint_text="New playlist name",
        multiline=False,
        size_hint_y=None,
        height=dp(40),
        padding=(dp(9), dp(9)),
        background_normal="",
        background_active="",
        background_color=PANEL_LIGHT,
        foreground_color=TEXT,
        hint_text_color=MUTED,
    )
    sidebar.add_widget(app.playlist_name_input)
    sidebar.add_widget(_button("＋  Create playlist", app.create_playlist, accent=True))
    sidebar.add_widget(_button("Open a playlist", app.toggle_playlist_view))
    sidebar.add_widget(_label("Your local music stays on this device", size=10, color=MUTED, height=dp(38)))

    main = BoxLayout(orientation="vertical", padding=(dp(20), dp(12)), spacing=dp(10))

    topbar = BoxLayout(size_hint_y=None, height=dp(48), spacing=dp(10))
    app.search_input = TextInput(
        hint_text="Search songs, artists, albums...",
        multiline=False,
        size_hint_x=1,
        background_normal="",
        background_active="",
        background_color=PANEL_LIGHT,
        foreground_color=TEXT,
        hint_text_color=MUTED,
        padding=(dp(14), dp(12)),
    )
    app.search_input.bind(text=app.filter_songs)
    topbar.add_widget(app.search_input)
    topbar.add_widget(_button("Choose Music Folder", app.open_folder_picker, width=dp(175)))
    main.add_widget(topbar)

    heading = BoxLayout(size_hint_y=None, height=dp(64), spacing=dp(8))
    heading.add_widget(_section_title("Good evening"))
    app.theme_button = _button("Theme: Dark", app.toggle_theme, width=dp(125))
    heading.add_widget(app.theme_button)
    main.add_widget(heading)

    tools = BoxLayout(size_hint_y=None, height=dp(42), spacing=dp(7))
    app.sort_button = _button("Sort: Name", app.open_sort_options)
    app.eq_button = _button("Equalizer", app.open_equalizer_popup)
    app.sleep_timer_button = _button("Sleep Timer: Off", app.open_sleep_timer_popup)
    tools.add_widget(app.sort_button)
    tools.add_widget(app.eq_button)
    tools.add_widget(app.sleep_timer_button)
    tools.add_widget(_button("Now Playing", app.open_now_playing))
    tools.add_widget(_button("Queue", app.open_queue))
    main.add_widget(tools)

    main.add_widget(
        _label("Choose a music folder to load your songs", size=12, color=MUTED, height=dp(26))
    )

    main.add_widget(_section_title("Recently played"))
    recent_row = BoxLayout(
        size_hint_y=None,
        height=dp(142),
        spacing=dp(10),
    )
    recent_paths = [
        Path(path) for path in app.recent_songs
        if Path(path).is_file()
    ][:6]

    if recent_paths:
        for song_path in recent_paths:
            card = BoxLayout(
                orientation="vertical",
                size_hint_x=None,
                width=dp(125),
                spacing=dp(3),
                padding=dp(6),
            )
            card.canvas.before.clear()
            with card.canvas.before:
                from kivy.graphics import Color, Rectangle
                Color(*PANEL)
                card._background = Rectangle(pos=card.pos, size=card.size)
            card.bind(
                pos=lambda widget, value: setattr(widget._background, "pos", value),
                size=lambda widget, value: setattr(widget._background, "size", value),
            )

            texture = load_cover_texture(song_path)
            if texture:
                card.add_widget(
                    Image(
                        texture=texture,
                        size_hint=(1, None),
                        height=dp(78),
                        fit_mode="cover",
                    )
                )
            else:
                card.add_widget(
                    _label("♪", size=25, color=ACCENT, height=dp(78))
                )

            title, artist, _album = app.get_track_details(song_path)
            card.add_widget(_label(title, size=11, bold=True, height=dp(20)))
            card.add_widget(_label(artist, size=10, color=MUTED, height=dp(18)))
            card.bind(
                on_touch_down=lambda widget, touch, path=song_path:
                    app.play_song(path) if widget.collide_point(*touch.pos) else False
            )
            recent_row.add_widget(card)
    else:
        recent_row.add_widget(
            _label("Your played tracks will appear here", size=12, color=MUTED)
        )

    main.add_widget(recent_row)

    main.add_widget(_section_title("Your songs"))
    app.file_list = BoxLayout(
        orientation="vertical",
        size_hint_y=None,
        spacing=dp(4),
    )
    app.file_list.bind(minimum_height=app.file_list.setter("height"))
    song_scroll = ScrollView(do_scroll_x=False)
    song_scroll.add_widget(app.file_list)
    main.add_widget(song_scroll)

    body.add_widget(sidebar)
    body.add_widget(main)
    root.add_widget(body)

    # Fixed mini-player at the bottom of the window.
    mini = BoxLayout(
        orientation="horizontal",
        size_hint_y=None,
        height=dp(104),
        padding=(dp(12), dp(8)),
        spacing=dp(12),
    )
    mini.canvas.before.clear()
    with mini.canvas.before:
        from kivy.graphics import Color, Rectangle
        Color(*PANEL)
        mini._background = Rectangle(pos=mini.pos, size=mini.size)
    mini.bind(
        pos=lambda widget, value: setattr(widget._background, "pos", value),
        size=lambda widget, value: setattr(widget._background, "size", value),
    )

    app.cover_area = BoxLayout(size_hint_x=None, width=dp(72))
    app.cover_area.add_widget(_label("♪", size=28, color=ACCENT))
    mini.add_widget(app.cover_area)

    track_info = BoxLayout(orientation="vertical", spacing=dp(2))
    app.status = _label("No track playing", size=13, bold=True, height=dp(30))
    app.audio_info_label = _label("Choose a song from your library", size=11, color=MUTED, height=dp(24))
    track_info.add_widget(app.status)
    track_info.add_widget(app.audio_info_label)
    mini.add_widget(track_info)

    player_center = BoxLayout(orientation="vertical", spacing=dp(2))
    controls = BoxLayout(size_hint_y=None, height=dp(38), spacing=dp(5))
    app.shuffle_button = _button("Shuffle: Off", app.toggle_shuffle)
    app.repeat_button = _button("Repeat: Off", app.toggle_repeat_one)
    prev_button = _button("|◀", app.play_previous, width=dp(56))
    app.play_pause_button = _button("Play", app.toggle_play_pause, width=dp(74), accent=True)
    next_button = _button("▶|", app.play_next, width=dp(56))
    controls.add_widget(app.shuffle_button)
    controls.add_widget(prev_button)
    controls.add_widget(app.play_pause_button)
    controls.add_widget(next_button)
    controls.add_widget(app.repeat_button)
    player_center.add_widget(controls)

    progress = BoxLayout(size_hint_y=None, height=dp(24), spacing=dp(8))
    app.time_label = _label("00:00 / 00:00", size=10, color=MUTED, height=dp(22))
    app.time_label.size_hint_x = None
    app.time_label.width = dp(100)
    app.progress_slider = Slider(min=0, max=1, value=0)
    app.progress_slider.bind(value=app.seek_song)
    progress.add_widget(app.time_label)
    progress.add_widget(app.progress_slider)
    player_center.add_widget(progress)
    mini.add_widget(player_center)

    volume_box = BoxLayout(orientation="vertical", size_hint_x=None, width=dp(125), spacing=dp(2))
    app.volume_label = _label("Volume: 70%", size=10, color=MUTED, height=dp(22))
    volume_slider = Slider(min=0, max=100, value=70)
    volume_slider.bind(value=app.change_volume)
    volume_box.add_widget(app.volume_label)
    volume_box.add_widget(volume_slider)
    mini.add_widget(volume_box)
    mini.add_widget(_button("Queue", app.open_queue, width=dp(78)))

    root.add_widget(mini)
    return root
