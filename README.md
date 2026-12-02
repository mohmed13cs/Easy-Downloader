# Easy Downloader

Platforms: **YouTube, TikTok, Instagram, Spotify, SoundCloud**.

## Build installer
1. `pip install pillow` then `python generate_icons.py`
2. Open `setup.iss` in Inno Setup 6+ and Compile -> `dist\Easy_Downloader_Setup.exe`

## Install
1. Requires Python 3.10+ on the PC.
2. Run `Easy_Downloader_Setup.exe` (no admin needed).
3. Chrome -> `chrome://extensions` -> Developer mode -> **Load unpacked** -> `Easy Downloader Extension`.

## Shortcuts
`Alt+A` audio, `Alt+V` video (change at `chrome://extensions/shortcuts`).

## Spotify
Log in to open.spotify.com in the browser, then run once:
`venv\Scripts\python.exe spotify_login.py` (saves `credentials.json`). Tracks/episodes only.

## Paths
Default: `%USERPROFILE%\Downloads\Easy Downloader\Audio|Video`. Log: `%LOCALAPPDATA%\Easy Downloader\server.log`.
