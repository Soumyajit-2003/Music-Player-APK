from pathlib import Path
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.button import Button
from kivy.uix.filechooser import FileChooserListView
from kivy.uix.label import Label
from kivy.uix.popup import Popup
from kivy.uix.scrollview import ScrollView
from kivy.uix.slider import Slider
from kivy.uix.textinput import TextInput


def open_folder_picker(app):
    chooser = FileChooserListView(
        path=str(Path.home()),
        dirselect=True,
    )

    buttons = BoxLayout(size_hint_y=None, height=50, spacing=10)
    select_button = Button(text="Select This Folder")
    cancel_button = Button(text="Cancel")
    buttons.add_widget(select_button)
    buttons.add_widget(cancel_button)

    content = BoxLayout(orientation="vertical", spacing=10, padding=10)
    content.add_widget(chooser)
    content.add_widget(buttons)

    popup = Popup(
        title="Choose your music folder",
        content=content,
        size_hint=(0.9, 0.9),
    )

    select_button.bind(
        on_press=lambda *_: app.scan_folder(
            chooser.selection[0] if chooser.selection else chooser.path,
            popup,
        )
    )
    cancel_button.bind(on_press=popup.dismiss)
    popup.open()


def open_sort_options(app):
    options = ["Name", "Artist", "Album", "Date"]

    content = BoxLayout(
        orientation="vertical",
        spacing=8,
        padding=10,
        size_hint_y=None,
    )
    content.bind(minimum_height=content.setter("height"))

    popup = Popup(
        title="Sort songs by",
        size_hint=(0.7, 0.6),
    )

    for option in options:
        button = Button(text=option, size_hint_y=None, height=45)
        button.bind(
            on_press=lambda _, selected=option: app.select_sort_mode(selected, popup)
        )
        content.add_widget(button)

    scroll = ScrollView()
    scroll.add_widget(content)
    popup.content = scroll
    popup.open()


def open_equalizer_popup(app):
    content = BoxLayout(orientation="vertical", spacing=10, padding=12)

    toggle_btn = Button(
        text=f"Equalizer: {'ON' if app.eq_enabled else 'OFF'}",
        size_hint_y=None,
        height=45,
    )

    def toggle_eq(_):
        app.eq_enabled = not app.eq_enabled
        toggle_btn.text = f"Equalizer: {'ON' if app.eq_enabled else 'OFF'}"
        app.trigger_live_eq_update()

    toggle_btn.bind(on_press=toggle_eq)
    content.add_widget(toggle_btn)

    preset_label = Label(text="Presets", size_hint_y=None, height=25, bold=True)
    content.add_widget(preset_label)

    presets_box = BoxLayout(size_hint_y=None, height=40, spacing=6)
    presets = {
        "Flat": (0.0, 0.0, 0.0),
        "Bass Boost": (6.0, 1.0, 2.0),
        "Treble": (1.0, 2.0, 7.0),
        "Rock": (5.0, -1.0, 4.0),
        "Pop": (3.0, 3.0, 2.0),
        "Vocal": (-2.0, 5.0, 1.0),
    }

    bass_label = Label(
        text=f"Bass (100Hz): {app.eq_bass:+.1f} dB", size_hint_y=None, height=25
    )
    mid_label = Label(
        text=f"Mid (1kHz): {app.eq_mid:+.1f} dB", size_hint_y=None, height=25
    )
    treble_label = Label(
        text=f"Treble (10kHz): {app.eq_treble:+.1f} dB", size_hint_y=None, height=25
    )

    bass_slider = Slider(
        min=-12, max=12, value=app.eq_bass, step=0.5, size_hint_y=None, height=35
    )
    mid_slider = Slider(
        min=-12, max=12, value=app.eq_mid, step=0.5, size_hint_y=None, height=35
    )
    treble_slider = Slider(
        min=-12, max=12, value=app.eq_treble, step=0.5, size_hint_y=None, height=35
    )

    def apply_preset(gains):
        b, m, t = gains
        app.eq_bass = b
        app.eq_mid = m
        app.eq_treble = t
        bass_slider.value = b
        mid_slider.value = m
        treble_slider.value = t
        bass_label.text = f"Bass (100Hz): {b:+.1f} dB"
        mid_label.text = f"Mid (1kHz): {m:+.1f} dB"
        treble_label.text = f"Treble (10kHz): {t:+.1f} dB"
        app.trigger_live_eq_update()

    for p_name, p_gains in presets.items():
        btn = Button(text=p_name, font_size="12sp")
        btn.bind(on_press=lambda _, g=p_gains: apply_preset(g))
        presets_box.add_widget(btn)

    content.add_widget(presets_box)

    content.add_widget(bass_label)

    def on_bass_change(_, val):
        app.eq_bass = val
        bass_label.text = f"Bass (100Hz): {val:+.1f} dB"
        app.trigger_live_eq_update()

    bass_slider.bind(value=on_bass_change)
    content.add_widget(bass_slider)

    content.add_widget(mid_label)

    def on_mid_change(_, val):
        app.eq_mid = val
        mid_label.text = f"Mid (1kHz): {val:+.1f} dB"
        app.trigger_live_eq_update()

    mid_slider.bind(value=on_mid_change)
    content.add_widget(mid_slider)

    content.add_widget(treble_label)

    def on_treble_change(_, val):
        app.eq_treble = val
        treble_label.text = f"Treble (10kHz): {val:+.1f} dB"
        app.trigger_live_eq_update()

    treble_slider.bind(value=on_treble_change)
    content.add_widget(treble_slider)

    close_btn = Button(text="Close", size_hint_y=None, height=40)
    content.add_widget(close_btn)

    popup = Popup(
        title="Equalizer Controls (Bass, Mid, Treble)",
        content=content,
        size_hint=(0.9, 0.85),
    )
    close_btn.bind(on_press=popup.dismiss)
    popup.open()


def open_sleep_timer_popup(app):
    content = BoxLayout(orientation="vertical", spacing=10, padding=12)

    if app.sleep_timer_active:
        if app.sleep_timer_end_of_track:
            status_str = "Timer Active: Will stop at end of track"
        else:
            mins = int(app.sleep_timer_seconds) // 60
            secs = int(app.sleep_timer_seconds) % 60
            status_str = f"Timer Active: {mins:02d}:{secs:02d} remaining"
    else:
        status_str = "Sleep timer is OFF"

    timer_status_label = Label(
        text=status_str,
        size_hint_y=None,
        height=30,
        bold=True,
    )
    content.add_widget(timer_status_label)

    presets_label = Label(text="Quick Presets", size_hint_y=None, height=25)
    content.add_widget(presets_label)

    presets_box = BoxLayout(size_hint_y=None, height=40, spacing=6)
    preset_options = [5, 15, 30, 45, 60]
    for m in preset_options:
        btn = Button(text=f"{m}m", font_size="12sp")
        btn.bind(
            on_press=lambda _, mins=m: (
                app.set_sleep_timer(minutes=mins),
                popup.dismiss(),
            )
        )
        presets_box.add_widget(btn)

    content.add_widget(presets_box)

    eot_btn = Button(
        text="End of Current Track",
        size_hint_y=None,
        height=40,
    )
    eot_btn.bind(
        on_press=lambda _: (
            app.set_sleep_timer(end_of_track=True),
            popup.dismiss(),
        )
    )
    content.add_widget(eot_btn)

    custom_row = BoxLayout(size_hint_y=None, height=40, spacing=6)
    custom_input = TextInput(
        hint_text="Minutes (e.g. 20)",
        multiline=False,
        input_filter="int",
    )
    custom_btn = Button(text="Set Custom", size_hint_x=None, width=110)

    def apply_custom(_):
        val_str = custom_input.text.strip()
        if val_str.isdigit() and int(val_str) > 0:
            app.set_sleep_timer(minutes=int(val_str))
            popup.dismiss()
        else:
            timer_status_label.text = "Enter a valid positive number"

    custom_btn.bind(on_press=apply_custom)
    custom_row.add_widget(custom_input)
    custom_row.add_widget(custom_btn)
    content.add_widget(custom_row)

    turn_off_btn = Button(
        text="Turn Off Sleep Timer",
        size_hint_y=None,
        height=40,
    )

    def turn_off(_):
        app.cancel_sleep_timer()
        app.status.text = "Sleep timer turned off"
        popup.dismiss()

    turn_off_btn.bind(on_press=turn_off)
    content.add_widget(turn_off_btn)

    close_btn = Button(text="Close", size_hint_y=None, height=40)
    content.add_widget(close_btn)

    popup = Popup(
        title="Sleep Timer Settings",
        content=content,
        size_hint=(0.85, 0.75),
    )
    close_btn.bind(on_press=popup.dismiss)
    popup.open()


def open_playlist_chooser(app):
    if not app.playlists:
        app.status.text = "Create a playlist first"
        return

    content = BoxLayout(
        orientation="vertical",
        spacing=8,
        padding=10,
        size_hint_y=None,
    )
    content.bind(minimum_height=content.setter("height"))

    popup = Popup(title="Choose a playlist", size_hint=(0.8, 0.7))

    for name in sorted(app.playlists):
        button = Button(text=name, size_hint_y=None, height=45)
        button.bind(
            on_press=lambda _, playlist_name=name: app.open_selected_playlist(
                playlist_name, popup
            )
        )
        content.add_widget(button)

    scroll = ScrollView()
    scroll.add_widget(content)
    popup.content = scroll
    popup.open()


def open_playlist_picker(app, path):
    if not app.playlists:
        app.status.text = "Create a playlist first"
        return

    content = BoxLayout(
        orientation="vertical",
        spacing=8,
        padding=10,
        size_hint_y=None,
    )
    content.bind(minimum_height=content.setter("height"))

    popup = Popup(
        title=f"Choose a playlist for {path.name}",
        size_hint=(0.8, 0.7),
    )

    for name in sorted(app.playlists):
        button = Button(text=name, size_hint_y=None, height=45)
        button.bind(
            on_press=lambda _, playlist_name=name: app.add_song_to_named_playlist(
                path, playlist_name, popup
            )
        )
        content.add_widget(button)

    scroll = ScrollView()
    scroll.add_widget(content)
    popup.content = scroll
    popup.open()
