# UKUns Downloader

YouTube downloader GUI built on yt-dlp. Windows only.

## Install

1. Put `install.bat` and `UKUns_Downloader.py` in same folder
2. Right-click `install.bat` → Run as Administrator (recommended)
3. Installer will auto-install: Python 3.11, pip, yt-dlp, ffmpeg
4. Desktop + Start Menu shortcut created automatically
5. Click "Launch now?" or use shortcut

## Features

- **Video / Audio tab** — paste any YouTube URL, pick format (MP4 / MP3 / M4A), pick quality (Best by default), browse save location, download
- **Playlist tab** — audio-only (MP3), names a subfolder, downloads entire playlist
- **History tab** — log of all downloads with path, date, type

## Manual run (if needed)

```
python UKUns_Downloader.py
```

## Uninstall

Run `%USERPROFILE%\UKUns_Downloader\uninstall.bat`

## Requirements (auto-installed)

- Python 3.11+
- yt-dlp
- ffmpeg (for video+audio merging)
