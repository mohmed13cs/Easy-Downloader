import os, sys, re, uuid, threading, logging
from pathlib import Path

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
    audio_quality: str = "320"
    audio_path: str = ""
    video_path: str = ""


def platform_of(url):
    m = re.match(r"https?://([^/]+)", url)
    h = m.group(1).lower() if m else ""
    if h.endswith("youtube.com") or h == "youtu.be": return "youtube"
    if h.endswith("tiktok.com"): return "tiktok"
    if h.endswith("instagram.com"): return "instagram"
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
        pps.append({"key": "FFmpegExtractAudio", "preferredcodec": fmt, "preferredquality": req.audio_quality if req.audio_quality in ("320", "192", "128") else "320"})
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


def worker(job, req):
    try:
        run_ytdlp(job, req, req.kind, platform_of(req.url))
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
    return {"ok": True, "app": "Easy Downloader", "version": "1.1.0"}


@app.post("/download")
def download(req: Req):
    platform = platform_of(req.url)
    if not platform:
        raise HTTPException(400, "unsupported site")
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
