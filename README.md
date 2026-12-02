# 🎵 DTS Smart Media Player (MP3 & MP4)

Aplikasi pemutar musik dan video desktop berbasis Python (`PySide6` + `libVLC`) dengan manajemen playlist permanen, dukungan penuh codec audio **DTS**, serta **Smart 10-Band Equalizer + Preamp** otomatis maupun manual.

---

## ✨ Fitur Utama

- **Playlist Permanen (`playlist.json`):** Tambah file satuan atau satu folder sekaligus. Daftar lagu otomatis tersimpan dan langsung dimuat kembali saat aplikasi dibuka.
- **Dukungan Multi-Format & Video MP4:** Mendukung `.mp3`, `.mp4`, `.mkv`, `.wav`, `.flac`, `.m4a`, dan `.avi`. Layar video terintegrasi otomatis muncul saat memutar file video dan tersembunyi saat memutar audio.
- **Native DTS Audio Decoding:** Menggunakan *engine* `libVLC` untuk memutar trek audio ber-codec DTS tanpa bisu dan meneruskannya ke driver **DTS Audio Processing** Windows.
- **Smart Auto-EQ & Manual 10-Band Equalizer:**
  - **Mode Otomatis:** Membaca metadata/genre/nama file lagu dan menyesuaikan kurva EQ secara otomatis (*Nendang V-Shape*, *Deep Bass / DJ*, *Vocal & Akustik*, *Rock & Metal*).
  - **Mode Manual:** Bebas mengatur slider Preamp (`-20 dB` s/d `+20 dB`) dan 10 band frekuensi (`60 Hz` – `16 kHz`), tersimpan otomatis di `eq_config.json`.
- **Kontrol Pemutaran Lengkap:** Play/Pause, Stop, Next, Previous, Shuffle, Seek Bar waktu, dan pengaturan Volume.

---

## 📋 Prasyarat Sistem (Wajib)

1. **Sistem Operasi:** Windows 10 / Windows 11 (64-bit).
2. **Python 3.10 atau lebih baru.**
3. **VLC Media Player (64-bit):** Wajib terinstal di Windows (unduh dari [videolan.org](https://www.videolan.org/vlc/)), karena aplikasi mengambil library dekoder audio/video dan DTS langsung dari instalasi VLC.

---

## 🚀 Cara Instalasi, Menjalankan & Build `.exe`

1. **Download atau Clone Repository:**
   ```powershell
   git clone [https://github.com/username-anda/nama-repo.git](https://github.com/username-anda/nama-repo.git)
   cd nama-repo
   ```
   *(Atau klik tombol **Code → Download ZIP** di halaman repository ini lalu ekstrak foldernya).*

2. **Instal Library Python yang Dibutuhkan, Jalankan Aplikasi, atau Build ke `.exe`:**
   Buka PowerShell atau Command Prompt di dalam folder project, lalu jalankan perintah sesuai kebutuhan:
   ```powershell
   # 1. Instal semua library wajib
   py -m pip install -r requirements.txt

   # 2. Jalankan langsung lewat Python (playlist.json & eq_config.json otomatis dibuat)
   py app.py

   # 3. (Opsional) Compile menjadi file .exe mandiri tanpa terminal
   py -m pip install pyinstaller
   py -m PyInstaller --noconsole --onefile --name "DTS_Smart_Player" app.py
   ```
   *(Jika menjalankan langkah build `.exe`, ambil file **`DTS_Smart_Player.exe`** di dalam folder `dist/`. Pastikan VLC Media Player 64-bit tetap terinstal di PC yang menjalankan aplikasi ini).*

---

## 📁 Struktur File Project

```text
├── app.py              # Kode utama aplikasi & UI
├── requirements.txt    # Daftar dependensi library Python
├── .gitignore          # Daftar file lokal & hasil build yang diabaikan Git
└── README.md           # Dokumentasi project
```