import os, sys, re, json, uuid, threading, subprocess, logging, time
from pathlib import Path

APP_DIR = Path(__file__).resolve().parent
LOG_DIR = Path(os.environ.get("LOCALAPPDATA", str(Path.home()))) / "Easy Downloader"
LOG_DIR.mkdir(parents=True, exist_ok=True)
logging.basicConfig(filename=str(LOG_DIR / "server.log"), level=logging.INFO,
                    format="%(asctime)s %(levelname)s %(message)s")
if sys.stdout is None: sys.stdout = open(os.devnull, "w")
if sys.stderr is None: sys.stderr = open(os.devnull, "w")

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
import uvicorn

PORT = 9876
AUDIO_ONLY = {"spotify", "soundcloud"}
JOBS = {}
app = FastAPI()
app.add_middleware(CORSMiddleware, allow_origins=["*"], allow_methods=["*"], allow_headers=["*"])


class Req(BaseModel):
    url: str
    title: str = ""
    kind: str = "audio"
    audio_format: str = "mp3"
    video_format: str = "mp4"
    quality: str = "best"
    audio_path: str = ""
    video_path: str = ""
    sp_dc: str = ""


def platform_of(url):
    m = re.match(r"https?://([^/]+)", url)
    h = m.group(1).lower() if m else ""
    if h.endswith("youtube.com") or h == "youtu.be": return "youtube"
    if h.endswith("tiktok.com"): return "tiktok"
    if h.endswith("instagram.com"): return "instagram"
    if h == "open.spotify.com": return "spotify"
    if h.endswith("soundcloud.com"): return "soundcloud"
    return None


def resolve_dir(raw, default):
    p = Path(os.path.expandvars(raw or default)).expanduser()
    if not p.is_absolute():
        p = Path.home() / p
    p.mkdir(parents=True, exist_ok=True)
    return p


def ffmpeg_exe():
    import imageio_ffmpeg
    return imageio_ffmpeg.get_ffmpeg_exe()


def safe(name):
    return re.sub(r'[<>:"/\\|?*\x00-\x1f]', "_", name).strip(" .")[:150] or "track"


def run_ytdlp(job, req, kind, platform):
    import yt_dlp
    folder = resolve_dir(req.audio_path if kind == "audio" else req.video_path,
                         "Downloads\\Easy Downloader\\" + ("Audio" if kind == "audio" else "Video"))

    def hook(d):
        if d.get("status") == "downloading":
            total = d.get("total_bytes") or d.get("total_bytes_estimate") or 0
            if total:
                job["percent"] = min(90, d.get("downloaded_bytes", 0) / total * 90)
        elif d.get("status") == "finished":
            job["percent"] = 92

    opts = {
        "outtmpl": str(folder / "%(title).150B.%(ext)s"),
        "noplaylist": True, "quiet": True, "no_warnings": True, "windowsfilenames": True,
        "retries": 5, "fragment_retries": 5, "progress_hooks": [hook],
        "ffmpeg_location": ffmpeg_exe(),
        "extractor_args": {"youtube": {"player_client": ["android", "ios", "web"]}},
    }
    if kind == "audio":
        fmt = req.audio_format if req.audio_format in ("mp3", "m4a", "wav") else "mp3"
        opts["format"] = "bestaudio/best"
        pps = []
        if fmt != "wav":
            opts["writethumbnail"] = True
            pps.append({"key": "FFmpegThumbnailsConvertor", "format": "jpg", "when": "before_dl"})
        pps.append({"key": "FFmpegExtractAudio", "preferredcodec": fmt, "preferredquality": "192"})
        pps.append({"key": "FFmpegMetadata", "add_metadata": True})
        if fmt != "wav":
            pps.append({"key": "EmbedThumbnail"})
        opts["postprocessors"] = pps
        ext = fmt
    else:
        q = req.quality
        ext = req.video_format if req.video_format in ("mp4", "mkv", "webm") else "mp4"
        if q.isdigit():
            opts["format"] = f"bv*[height<={q}]+ba/b[height<={q}]/b"
        else:
            opts["format"] = "bv*+ba/b"
        opts["merge_output_format"] = ext
        opts["postprocessors"] = [{"key": "FFmpegMetadata", "add_metadata": True}]
    with yt_dlp.YoutubeDL(opts) as ydl:
        info = ydl.extract_info(req.url, download=True)
        title = info.get("title", "download")
    job["file"] = f"{title}.{ext}"


def run_spotify(job, req):
    import requests
    m = re.search(r"open\.spotify\.com/(?:intl-[a-z]+/)?(track|episode)/([A-Za-z0-9]+)", req.url)
    if not m:
        raise RuntimeError("Only Spotify track/episode links are supported")
    cred = APP_DIR / "credentials.json"
    if not cred.exists():
        raise RuntimeError("Run spotify_login.py once first")
    from librespot.core import Session
    from librespot.audio.decoders import AudioQuality, VorbisOnlyAudioQuality
    from librespot.metadata import TrackId, EpisodeId

    fmt = req.audio_format if req.audio_format in ("mp3", "m4a", "wav") else "mp3"
    folder = resolve_dir(req.audio_path, "Downloads\\Easy Downloader\\Audio")
    conf = Session.Configuration.Builder().set_stored_credential_file(str(cred)).build()
    session = Session.Builder(conf).stored_file().create()
    kind, sid = m.group(1), m.group(2)
    if kind == "track":
        cid = TrackId.from_base62(sid)
        meta = session.api().get_metadata_4_track(cid)
        title, artist, album = meta.name, meta.artist[0].name if meta.artist else "", meta.album.name
        imgs = list(meta.album.cover_group.image)
    else:
        cid = EpisodeId.from_base62(sid)
        meta = session.api().get_metadata_4_episode(cid)
        title, artist, album = meta.name, meta.show.name, meta.show.name
        imgs = list(meta.cover_image.image)
    cover = None
    if imgs:
        best = max(imgs, key=lambda i: i.width)
        try:
            cover = requests.get("https://i.scdn.co/image/" + best.file_id.hex(), timeout=20).content
        except Exception:
            cover = None
    stream = session.content_feeder().load(cid, VorbisOnlyAudioQuality(AudioQuality.VERY_HIGH), False, None)
    base = safe(f"{artist} - {title}" if artist else title)
    tmp = folder / (base + ".tmp.ogg")
    st = stream.input_stream.stream()
    try:
        total = st.size()
    except Exception:
        total = 0
    done = 0
    with open(tmp, "wb") as f:
        while True:
            chunk = st.read(131072)
            if not chunk:
                break
            f.write(chunk)
            done += len(chunk)
            if total:
                job["percent"] = min(85, done / total * 85)
    cov = None
    if cover and fmt != "wav":
        cov = folder / (base + ".tmp.jpg")
        cov.write_bytes(cover)
    out = folder / f"{base}.{fmt}"
    cmd = [ffmpeg_exe(), "-y", "-i", str(tmp)]
    if cov:
        cmd += ["-i", str(cov), "-map", "0:a", "-map", "1:v", "-c:v", "copy",
                "-disposition:v", "attached_pic"]
    codec = {"mp3": ["-c:a", "libmp3lame", "-q:a", "2", "-id3v2_version", "3"],
             "m4a": ["-c:a", "aac", "-b:a", "256k"],
             "wav": ["-c:a", "pcm_s16le"]}[fmt]
    cmd += codec + ["-metadata", f"title={title}", "-metadata", f"artist={artist}",
                    "-metadata", f"album={album}", str(out)]
    r = subprocess.run(cmd, capture_output=True, creationflags=0x08000000 if os.name == "nt" else 0)
    for p in (tmp, cov):
        try:
            if p: Path(p).unlink()
        except Exception:
            pass
    if r.returncode != 0:
        raise RuntimeError("ffmpeg failed: " + r.stderr.decode(errors="ignore")[-200:])
    job["file"] = out.name


def worker(job, req):
    try:
        platform = platform_of(req.url)
        kind = "audio" if platform in AUDIO_ONLY else req.kind
        if platform == "spotify":
            run_spotify(job, req)
        else:
            run_ytdlp(job, req, kind, platform)
        job["percent"] = 100
        job["state"] = "done"
    except Exception as e:
        logging.exception("job failed")
        job["state"] = "error"
        job["error"] = str(e)[:300]


@app.get("/status")
def status(job: str = ""):
    if job:
        return JOBS.get(job, {"state": "error", "error": "unknown job"})
    return {"ok": True, "app": "Easy Downloader", "version": "1.0.0"}


@app.post("/download")
def download(req: Req):
    platform = platform_of(req.url)
    if not platform:
        raise HTTPException(400, "unsupported site")
    if platform == "spotify" and not req.sp_dc:
        raise HTTPException(400, "Spotify login (sp_dc) missing")
    jid = uuid.uuid4().hex[:12]
    job = {"state": "running", "percent": 0, "file": "", "error": ""}
    JOBS[jid] = job
    while len(JOBS) > 50:
        JOBS.pop(next(iter(JOBS)))
    threading.Thread(target=worker, args=(job, req), daemon=True).start()
    return {"job_id": jid}


@app.post("/uninstall")
def uninstall():
    try:
        import winreg
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER,
                            r"Software\Microsoft\Windows\CurrentVersion\Run", 0,
                            winreg.KEY_SET_VALUE) as k:
            winreg.DeleteValue(k, "Easy Downloader")
    except Exception:
        logging.info("run key not removed")
    threading.Timer(0.5, lambda: os._exit(0)).start()
    return {"ok": True}


if __name__ == "__main__":
    logging.info("starting")
    uvicorn.run(app, host="127.0.0.1", port=PORT, log_config=None)
