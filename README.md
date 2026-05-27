# UKUns Downloader

A lightweight YouTube downloader for Windows with a clean GUI. Built on top of [yt-dlp](https://github.com/yt-dlp/yt-dlp) with a custom tkinter interface.

**Made by Stoicc.\_ & Shimanto**

---

## Features

- Download YouTube videos as **MP4** in up to **4K / 1080p / 720p / 480p / 360p**
- Extract audio as **MP3** or **M4A**
- **Playlist** tab for bulk playlist downloads
- **History** tab — last 100 downloads saved locally
- Live progress bar fed directly from yt-dlp output
- Cancel button stops the download immediately
- Desktop & Start Menu shortcuts created automatically on install

---

## Requirements

Everything is installed automatically by `install.bat`:

| Dependency | Purpose |
|---|---|
| Python 3.11+ | Runtime |
| yt-dlp | Download engine |
| ffmpeg | Video + audio merging |

> **Windows only.**

---

## Installation

1. Place `install.bat` and `UKUns_Downloader.py` in the same folder.
2. Right-click `install.bat` → **Run as Administrator** (recommended).
3. The installer will:
   - Check / install Python 3.11
   - Create a virtual environment (`venv\`)
   - Install yt-dlp into the venv
   - Download and configure ffmpeg
   - Create a **Desktop** shortcut and a **Start Menu** entry
4. The app launches automatically when installation finishes.

---

## Usage

Launch from the **Desktop shortcut** or **Start Menu**, or run manually:

```bat
# Using the venv (after install.bat)
venv\Scripts\pythonw.exe UKUns_Downloader.py

# Plain Python (if yt-dlp and ffmpeg are already in PATH)
python UKUns_Downloader.py

# Fallback launcher
run_app.bat
```

### Downloading a video

1. Paste a YouTube URL into the **YouTube URL** field (or click **Paste**).
2. Choose a **Format** — Video (MP4), Audio (MP3), or Audio (M4A).
3. Choose a **Quality** — Best, 4K, 1080p, 720p, 480p, or 360p.
4. Click **Browse** to pick a save folder.
5. Click **Download**. The progress bar updates in real time.
6. Click **Cancel** at any time to stop.

### Downloading a playlist

Switch to the **Playlist** tab and follow the same steps with a YouTube playlist URL.

### Viewing history

Switch to the **History** tab to see your last 100 downloads (stored in `~/.ukuns_history.json`).

---

## Uninstallation

```bat
venv\uninstall.bat
```

This removes the virtual environment and deletes the Desktop and Start Menu shortcuts.

---

## How It Works

`UKUns_Downloader.py` is a single-file tkinter application.

- **UI** — `UKUnsApp(tk.Tk)` builds a custom title bar, tab bar, and gradient content area. Three tabs (Video, Playlist, History) swap in and out with `.place()`.
- **Gradient** — `GradientFrame(tk.Canvas)` draws a top-to-bottom gradient using filled rectangles. Row widgets inherit the gradient color at their vertical position so the background shows through.
- **Downloads** — each download runs in a `daemon=True` thread via `subprocess.Popen` calling `yt-dlp`. stdout is parsed line-by-line for `[download]` progress updates.
- **Cancel** — a `threading.Event` (`_cancel_flag`) is checked each line; when set, `proc.terminate()` is called.
- **History** — saved to `~/.ukuns_history.json`, capped at 100 entries.

---

## License

This project is for personal use. yt-dlp and ffmpeg are subject to their own licenses.
