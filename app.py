import sys
import os
import json
import random
import vlc
from mutagen import File as MutagenFile
from PySide6.QtWidgets import (
    QApplication, QMainWindow, QWidget, QVBoxLayout, QHBoxLayout,
    QPushButton, QListWidget, QListWidgetItem, QSlider, QLabel,
    QFileDialog, QComboBox, QFrame, QCheckBox, QSplitter, QGroupBox
)
from PySide6.QtCore import Qt, QTimer

if getattr(sys, 'frozen', False):
    BASE_DIR = os.path.dirname(sys.executable)
else:
    BASE_DIR = os.path.dirname(os.path.abspath(__file__))

PLAYLIST_FILE = os.path.join(BASE_DIR, "playlist.json")
CONFIG_FILE = os.path.join(BASE_DIR, "eq_config.json")

EQ_BANDS = [
    "60 Hz", "170 Hz", "310 Hz", "600 Hz", "1 kHz",
    "3 kHz", "6 kHz", "12 kHz", "14 kHz", "16 kHz"
]

PRESETS = {
    "Auto: Nendang (V-Shape)": {
        "preamp": 4.5,
        "bands": [7.0, 5.5, 1.5, 0.0, 1.0, 3.0, 4.5, 5.5, 6.0, 5.5]
    },
    "Auto: Deep Bass / DJ": {
        "preamp": 4.0,
        "bands": [8.5, 6.5, 1.0, -1.0, 0.5, 2.5, 4.5, 5.5, 6.0, 5.0]
    },
    "Auto: Vocal & Akustik": {
        "preamp": 5.0,
        "bands": [3.5, 2.5, 1.0, 1.5, 2.5, 3.5, 3.0, 3.5, 3.0, 2.5]
    },
    "Auto: Rock & Metal": {
        "preamp": 4.0,
        "bands": [6.0, 4.0, -1.5, -1.0, 1.5, 4.0, 5.0, 5.5, 5.0, 4.5]
    },
    "Flat (Standar)": {
        "preamp": 0.0,
        "bands": [0.0] * 10
    }
}

SUPPORTED_EXT = (".mp3", ".mp4", ".mkv", ".wav", ".flac", ".m4a", ".avi")
VIDEO_EXT = (".mp4", ".mkv", ".avi")


class DTSMusicPlayer(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("DTS Smart Media Player - MP3 & MP4")
        self.resize(1020, 620)

        # Inisialisasi VLC Engine (Mendukung decode DTS & output ke DTS Windows)
        self.vlc_instance = vlc.Instance("--no-xlib")
        self.player = self.vlc_instance.media_player_new()
        self.equalizer = vlc.AudioEqualizer()

        self.playlist = []
        self.current_index = -1
        self.is_seeking = False

        # Default konfigurasi EQ
        self.config = {
            "auto_eq": True,
            "preset": "Auto: Nendang (V-Shape)",
            "preamp": 4.5,
            "bands": [7.0, 5.5, 1.5, 0.0, 1.0, 3.0, 4.5, 5.5, 6.0, 5.5],
            "volume": 85,
            "shuffle": False
        }

        self.load_config()
        self.setup_ui()
        self.apply_dark_theme()
        self.load_playlist()
        self.apply_eq_to_vlc()

        # Timer untuk update progress bar & deteksi lagu selesai
        self.timer = QTimer(self)
        self.timer.setInterval(400)
        self.timer.timeout.connect(self.update_status)
        self.timer.start()

    def setup_ui(self):
        central = QWidget()
        self.setCentralWidget(central)
        main_layout = QVBoxLayout(central)
        main_layout.setSpacing(10)

        splitter = QSplitter(Qt.Horizontal)

        # === PANEL KIRI: PLAYLIST ===
        left_panel = QWidget()
        left_layout = QVBoxLayout(left_panel)
        left_layout.setContentsMargins(0, 0, 0, 0)

        btn_row = QHBoxLayout()
        self.btn_add_files = QPushButton("+ File")
        self.btn_add_folder = QPushButton("+ Folder")
        self.btn_remove = QPushButton("Hapus")
        self.btn_clear = QPushButton("Bersihkan")

        self.btn_add_files.clicked.connect(self.add_files)
        self.btn_add_folder.clicked.connect(self.add_folder)
        self.btn_remove.clicked.connect(self.remove_selected)
        self.btn_clear.clicked.connect(self.clear_playlist)

        for b in (self.btn_add_files, self.btn_add_folder, self.btn_remove, self.btn_clear):
            btn_row.addWidget(b)

        self.list_widget = QListWidget()
        self.list_widget.itemDoubleClicked.connect(self.on_item_double_clicked)

        left_layout.addLayout(btn_row)
        left_layout.addWidget(self.list_widget)

        # === PANEL KANAN: VIDEO & EQUALIZER ===
        right_panel = QWidget()
        right_layout = QVBoxLayout(right_panel)
        right_layout.setContentsMargins(0, 0, 0, 0)

        # Frame Video (Muncul otomatis saat putar MP4/MKV)
        self.video_frame = QFrame()
        self.video_frame.setStyleSheet("background-color: #0b0d12; border-radius: 8px;")
        self.video_frame.setMinimumHeight(210)
        self.video_frame.hide()
        right_layout.addWidget(self.video_frame)

        # Info Lagu Sedang Diputar
        self.lbl_now_playing = QLabel("Siap Memutar Musik / Video")
        self.lbl_now_playing.setStyleSheet("font-size: 15px; font-weight: bold; color: #38bdf8; padding: 4px;")
        self.lbl_now_playing.setWordWrap(True)
        right_layout.addWidget(self.lbl_now_playing)

        self.lbl_eq_status = QLabel("Mode EQ: Otomatis (Deteksi Karakter Lagu)")
        self.lbl_eq_status.setStyleSheet("font-size: 12px; color: #94a3b8; padding-left: 4px;")
        right_layout.addWidget(self.lbl_eq_status)

        # GroupBox Equalizer
        eq_group = QGroupBox("Smart 10-Band Equalizer & Preamp (DTS Enhancer)")
        eq_layout = QVBoxLayout(eq_group)

        top_eq_bar = QHBoxLayout()
        self.chk_auto_eq = QCheckBox("Otomatis Setting Suara Enak (Smart Auto-EQ)")
        self.chk_auto_eq.setChecked(self.config["auto_eq"])
        self.chk_auto_eq.toggled.connect(self.on_auto_toggled)

        self.cmb_preset = QComboBox()
        self.cmb_preset.addItems(list(PRESETS.keys()))
        if self.config["preset"] in PRESETS:
            self.cmb_preset.setCurrentText(self.config["preset"])
        self.cmb_preset.currentTextChanged.connect(self.on_preset_changed)

        top_eq_bar.addWidget(self.chk_auto_eq)
        top_eq_bar.addStretch()
        top_eq_bar.addWidget(QLabel("Preset:"))
        top_eq_bar.addWidget(self.cmb_preset)
        eq_layout.addLayout(top_eq_bar)

        # Slider Preamp + 10 Band
        sliders_layout = QHBoxLayout()
        self.band_sliders = []
        self.band_value_labels = []

        # Preamp Slider
        preamp_col = QVBoxLayout()
        self.lbl_preamp_val = QLabel(f"{self.config['preamp']:+.1f}")
        self.lbl_preamp_val.setAlignment(Qt.AlignCenter)
        self.sld_preamp = QSlider(Qt.Vertical)
        self.sld_preamp.setRange(-200, 200)  # skala x10 (-20.0 s/d +20.0 dB)
        self.sld_preamp.setValue(int(self.config["preamp"] * 10))
        self.sld_preamp.valueChanged.connect(self.on_manual_slider_changed)
        lbl_p = QLabel("Preamp")
        lbl_p.setAlignment(Qt.AlignCenter)
        lbl_p.setStyleSheet("color: #f59e0b; font-weight: bold;")

        preamp_col.addWidget(self.lbl_preamp_val)
        preamp_col.addWidget(self.sld_preamp, alignment=Qt.AlignHCenter)
        preamp_col.addWidget(lbl_p)
        sliders_layout.addLayout(preamp_col)

        # 10 Band Sliders
        for i, freq in enumerate(EQ_BANDS):
            col = QVBoxLayout()
            val = self.config["bands"][i]
            lbl_val = QLabel(f"{val:+.1f}")
            lbl_val.setAlignment(Qt.AlignCenter)

            sld = QSlider(Qt.Vertical)
            sld.setRange(-200, 200)
            sld.setValue(int(val * 10))
            sld.valueChanged.connect(self.on_manual_slider_changed)

            lbl_freq = QLabel(freq)
            lbl_freq.setAlignment(Qt.AlignCenter)
            lbl_freq.setStyleSheet("font-size: 11px; color: #cbd5e1;")

            col.addWidget(lbl_val)
            col.addWidget(sld, alignment=Qt.AlignHCenter)
            col.addWidget(lbl_freq)
            sliders_layout.addLayout(col)

            self.band_sliders.append(sld)
            self.band_value_labels.append(lbl_val)

        eq_layout.addLayout(sliders_layout)
        right_layout.addWidget(eq_group)

        splitter.addWidget(left_panel)
        splitter.addWidget(right_panel)
        splitter.setSizes([340, 680])
        main_layout.addWidget(splitter, stretch=1)

        # === PANEL BAWAH: SEEK BAR & KONTROL ===
        seek_layout = QHBoxLayout()
        self.lbl_time_cur = QLabel("00:00")
        self.sld_seek = QSlider(Qt.Horizontal)
        self.sld_seek.setRange(0, 1000)
        self.sld_seek.sliderPressed.connect(self.on_seek_start)
        self.sld_seek.sliderReleased.connect(self.on_seek_end)
        self.lbl_time_tot = QLabel("00:00")

        seek_layout.addWidget(self.lbl_time_cur)
        seek_layout.addWidget(self.sld_seek)
        seek_layout.addWidget(self.lbl_time_tot)
        main_layout.addLayout(seek_layout)

        ctrl_layout = QHBoxLayout()
        self.btn_prev = QPushButton("⏮ Prev")
        self.btn_play = QPushButton("▶ Play")
        self.btn_stop = QPushButton("⏹ Stop")
        self.btn_next = QPushButton("⏭ Next")
        self.chk_shuffle = QCheckBox("Acak (Shuffle)")
        self.chk_shuffle.setChecked(self.config["shuffle"])
        self.chk_shuffle.toggled.connect(self.on_shuffle_toggled)

        self.btn_prev.clicked.connect(self.play_prev)
        self.btn_play.clicked.connect(self.toggle_play_pause)
        self.btn_stop.clicked.connect(self.stop_media)
        self.btn_next.clicked.connect(self.play_next)

        self.sld_vol = QSlider(Qt.Horizontal)
        self.sld_vol.setRange(0, 100)
        self.sld_vol.setMaximumWidth(130)
        self.sld_vol.setValue(self.config["volume"])
        self.sld_vol.valueChanged.connect(self.on_volume_changed)
        self.lbl_vol = QLabel(f"Vol: {self.config['volume']}%")

        ctrl_layout.addWidget(self.btn_prev)
        ctrl_layout.addWidget(self.btn_play)
        ctrl_layout.addWidget(self.btn_stop)
        ctrl_layout.addWidget(self.btn_next)
        ctrl_layout.addSpacing(15)
        ctrl_layout.addWidget(self.chk_shuffle)
        ctrl_layout.addStretch()
        ctrl_layout.addWidget(self.lbl_vol)
        ctrl_layout.addWidget(self.sld_vol)
        main_layout.addLayout(ctrl_layout)

        self.update_eq_ui_lock()
        self.player.audio_set_volume(self.config["volume"])

    # === LOGIKA PLAYLIST ===
    def add_files(self):
        files, _ = QFileDialog.getOpenFileNames(
            self, "Pilih File Musik / Video", "",
            "Media Files (*.mp3 *.mp4 *.mkv *.wav *.flac *.m4a *.avi);;All Files (*)"
        )
        if files:
            for f in files:
                if f not in self.playlist:
                    self.playlist.append(f)
            self.refresh_playlist_ui()
            self.save_playlist()

    def add_folder(self):
        folder = QFileDialog.getExistingDirectory(self, "Pilih Folder Musik / Video")
        if folder:
            for root, _, files in os.walk(folder):
                for file in sorted(files):
                    if file.lower().endswith(SUPPORTED_EXT):
                        full_path = os.path.join(root, file)
                        if full_path not in self.playlist:
                            self.playlist.append(full_path)
            self.refresh_playlist_ui()
            self.save_playlist()

    def remove_selected(self):
        row = self.list_widget.currentRow()
        if 0 <= row < len(self.playlist):
            self.playlist.pop(row)
            if row == self.current_index:
                self.stop_media()
                self.current_index = -1
            elif row < self.current_index:
                self.current_index -= 1
            self.refresh_playlist_ui()
            self.save_playlist()

    def clear_playlist(self):
        self.stop_media()
        self.playlist.clear()
        self.current_index = -1
        self.refresh_playlist_ui()
        self.save_playlist()

    def refresh_playlist_ui(self):
        self.list_widget.clear()
        for idx, path in enumerate(self.playlist):
            name = os.path.basename(path)
            prefix = "▶ " if idx == self.current_index else f"{idx + 1}. "
            item = QListWidgetItem(prefix + name)
            item.setToolTip(path)
            self.list_widget.addItem(item)
        if 0 <= self.current_index < self.list_widget.count():
            self.list_widget.setCurrentRow(self.current_index)

    def save_playlist(self):
        with open(PLAYLIST_FILE, "w", encoding="utf-8") as f:
            json.dump(self.playlist, f, indent=2)

    def load_playlist(self):
        if os.path.exists(PLAYLIST_FILE):
            try:
                with open(PLAYLIST_FILE, "r", encoding="utf-8") as f:
                    saved = json.load(f)
                self.playlist = [p for p in saved if os.path.exists(p)]
                self.refresh_playlist_ui()
            except Exception:
                self.playlist = []

    # === LOGIKA PEMUTARAN ===
    def on_item_double_clicked(self, item):
        row = self.list_widget.row(item)
        self.play_index(row)

    def play_index(self, index):
        if not (0 <= index < len(self.playlist)):
            return
        self.current_index = index
        filepath = self.playlist[index]

        # Tampilkan frame video hanya jika file video (MP4/MKV/AVI)
        if filepath.lower().endswith(VIDEO_EXT):
            self.video_frame.show()
            self.player.set_hwnd(int(self.video_frame.winId()))
        else:
            self.video_frame.hide()

        # Jika Auto-EQ aktif, deteksi karakter lagu dan sesuaikan kurva EQ otomatis
        if self.config["auto_eq"]:
            preset_name = self.detect_best_preset(filepath)
            self.apply_preset_values(preset_name, save=False)
            self.lbl_eq_status.setText(f"Mode EQ: Otomatis → {preset_name}")
        else:
            self.lbl_eq_status.setText("Mode EQ: Manual (Kustom)")

        media = self.vlc_instance.media_new(filepath)
        self.player.set_media(media)
        self.player.play()
        self.apply_eq_to_vlc()

        self.lbl_now_playing.setText(os.path.basename(filepath))
        self.btn_play.setText("⏸ Pause")
        self.refresh_playlist_ui()

    def toggle_play_pause(self):
        if self.player.is_playing():
            self.player.pause()
            self.btn_play.setText("▶ Play")
        else:
            if self.current_index == -1 and self.playlist:
                self.play_index(0)
            else:
                self.player.play()
                self.btn_play.setText("⏸ Pause")

    def stop_media(self):
        self.player.stop()
        self.btn_play.setText("▶ Play")
        self.sld_seek.setValue(0)
        self.lbl_time_cur.setText("00:00")

    def play_next(self):
        if not self.playlist:
            return
        if self.config["shuffle"] and len(self.playlist) > 1:
            choices = [i for i in range(len(self.playlist)) if i != self.current_index]
            next_idx = random.choice(choices)
        else:
            next_idx = (self.current_index + 1) % len(self.playlist)
        self.play_index(next_idx)

    def play_prev(self):
        if not self.playlist:
            return
        prev_idx = (self.current_index - 1) % len(self.playlist)
        self.play_index(prev_idx)

    def update_status(self):
        state = self.player.get_state()
        if state == vlc.State.Ended:
            self.play_next()
            return

        if not self.is_seeking and self.player.is_playing():
            length = self.player.get_length()
            cur = self.player.get_time()
            if length > 0:
                pos = int((cur / length) * 1000)
                self.sld_seek.setValue(pos)
                self.lbl_time_cur.setText(self.format_ms(cur))
                self.lbl_time_tot.setText(self.format_ms(length))

    def on_seek_start(self):
        self.is_seeking = True

    def on_seek_end(self):
        length = self.player.get_length()
        if length > 0:
            target = int((self.sld_seek.value() / 1000.0) * length)
            self.player.set_time(target)
        self.is_seeking = False

    def on_volume_changed(self, val):
        self.player.audio_set_volume(val)
        self.lbl_vol.setText(f"Vol: {val}%")
        self.config["volume"] = val
        self.save_config()

    def on_shuffle_toggled(self, checked):
        self.config["shuffle"] = checked
        self.save_config()

    # === SMART AUTO-EQ & MANUAL EQ ===
    def detect_best_preset(self, filepath):
        text_hint = filepath.lower()
        try:
            audio = MutagenFile(filepath, easy=True)
            if audio:
                genre = " ".join(audio.get("genre", [])).lower()
                title = " ".join(audio.get("title", [])).lower()
                text_hint += f" {genre} {title}"
        except Exception:
            pass

        if any(k in text_hint for k in ["dj", "remix", "bass", "edm", "house", "techno", "trap", "hiphop", "hip-hop", "rap", "phonk", "koplo", "dangdut"]):
            return "Auto: Deep Bass / DJ"
        if any(k in text_hint for k in ["acoustic", "akustik", "ballad", "jazz", "piano", "slow", "galau", "vocal", "classical"]):
            return "Auto: Vocal & Akustik"
        if any(k in text_hint for k in ["rock", "metal", "punk", "grunge", "alternative"]):
            return "Auto: Rock & Metal"
        return "Auto: Nendang (V-Shape)"

    def on_auto_toggled(self, checked):
        self.config["auto_eq"] = checked
        self.update_eq_ui_lock()
        if checked and 0 <= self.current_index < len(self.playlist):
            preset_name = self.detect_best_preset(self.playlist[self.current_index])
            self.apply_preset_values(preset_name, save=True)
            self.lbl_eq_status.setText(f"Mode EQ: Otomatis → {preset_name}")
        else:
            self.lbl_eq_status.setText("Mode EQ: Manual (Kustom)" if not checked else "Mode EQ: Otomatis")
            self.save_config()

    def update_eq_ui_lock(self):
        manual_enabled = not self.config["auto_eq"]
        self.sld_preamp.setEnabled(manual_enabled)
        self.cmb_preset.setEnabled(manual_enabled)
        for sld in self.band_sliders:
            sld.setEnabled(manual_enabled)

    def on_preset_changed(self, preset_name):
        if preset_name in PRESETS:
            self.apply_preset_values(preset_name, save=True)

    def apply_preset_values(self, preset_name, save=True):
        data = PRESETS[preset_name]
        self.config["preset"] = preset_name
        self.config["preamp"] = data["preamp"]
        self.config["bands"] = list(data["bands"])

        self.cmb_preset.blockSignals(True)
        self.cmb_preset.setCurrentText(preset_name)
        self.cmb_preset.blockSignals(False)

        self.sld_preamp.blockSignals(True)
        self.sld_preamp.setValue(int(data["preamp"] * 10))
        self.lbl_preamp_val.setText(f"{data['preamp']:+.1f}")
        self.sld_preamp.blockSignals(False)

        for i, val in enumerate(data["bands"]):
            self.band_sliders[i].blockSignals(True)
            self.band_sliders[i].setValue(int(val * 10))
            self.band_value_labels[i].setText(f"{val:+.1f}")
            self.band_sliders[i].blockSignals(False)

        self.apply_eq_to_vlc()
        if save:
            self.save_config()

    def on_manual_slider_changed(self):
        preamp_db = self.sld_preamp.value() / 10.0
        self.lbl_preamp_val.setText(f"{preamp_db:+.1f}")
        self.config["preamp"] = preamp_db

        bands_db = []
        for i, sld in enumerate(self.band_sliders):
            val = sld.value() / 10.0
            self.band_value_labels[i].setText(f"{val:+.1f}")
            bands_db.append(val)

        self.config["bands"] = bands_db
        self.apply_eq_to_vlc()
        self.save_config()

    def apply_eq_to_vlc(self):
        self.equalizer.set_preamp(self.config["preamp"])
        for i, amp in enumerate(self.config["bands"]):
            self.equalizer.set_amp_at_index(amp, i)
        self.player.set_equalizer(self.equalizer)

    def save_config(self):
        with open(CONFIG_FILE, "w", encoding="utf-8") as f:
            json.dump(self.config, f, indent=2)

    def load_config(self):
        if os.path.exists(CONFIG_FILE):
            try:
                with open(CONFIG_FILE, "r", encoding="utf-8") as f:
                    loaded = json.load(f)
                self.config.update(loaded)
            except Exception:
                pass

    @staticmethod
    def format_ms(ms):
        secs = max(0, ms // 1000)
        return f"{secs // 60:02d}:{secs % 60:02d}"

    def apply_dark_theme(self):
        self.setStyleSheet("""
            QMainWindow, QWidget {
                background-color: #0f172a;
                color: #f8fafc;
                font-family: 'Segoe UI', sans-serif;
            }
            QListWidget {
                background-color: #1e293b;
                border: 1px solid #334155;
                border-radius: 6px;
                padding: 4px;
            }
            QListWidget::item {
                padding: 7px;
                border-radius: 4px;
            }
            QListWidget::item:selected {
                background-color: #0284c7;
                color: #ffffff;
            }
            QPushButton {
                background-color: #1e293b;
                border: 1px solid #475569;
                padding: 7px 12px;
                border-radius: 6px;
                font-weight: bold;
            }
            QPushButton:hover {
                background-color: #334155;
                border-color: #38bdf8;
            }
            QGroupBox {
                border: 1px solid #334155;
                border-radius: 8px;
                margin-top: 10px;
                padding-top: 12px;
                font-weight: bold;
                color: #38bdf8;
            }
            QComboBox {
                background-color: #1e293b;
                border: 1px solid #475569;
                padding: 4px 8px;
                border-radius: 4px;
            }
        """)


if __name__ == "__main__":
    app = QApplication(sys.argv)
    window = DTSMusicPlayer()
    window.show()
    sys.exit(app.exec())