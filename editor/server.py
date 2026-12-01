"""GAMMA.LABS deck editor: a small local server.

Browses the media library folder (Desktop\\GammaLabs by default, or a Google Drive
for Desktop folder), makes thumbnails and previews, encodes the chosen clip or
photo into the deck's media/ folder, saves content.js and publishes with git.

Run:  python editor/server.py   (or double-click editor/start.bat)
"""
import json, os, re, subprocess, sys, threading, time, hashlib, mimetypes, webbrowser
from http.server import ThreadingHTTPServer, BaseHTTPRequestHandler
from urllib.parse import urlparse, parse_qs, unquote

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(HERE)
CACHE = os.path.join(HERE, ".cache")
CONFIG = os.path.join(HERE, "config.json")
CONTENT = os.path.join(REPO, "content.js")
MEDIA = os.path.join(REPO, "media")
PORT = 8790
VIDEO = (".mp4", ".mov", ".m4v", ".webm")
IMAGE = (".jpg", ".jpeg", ".png", ".webp")
os.makedirs(CACHE, exist_ok=True)


def config():
    c = {"library": os.path.join(os.path.expanduser("~"), "Desktop", "GammaLabs"), "remotes": ["origin", "pages"],
         "branch": "claude/deck-updates", "site": "https://rotm-mor.github.io/Gamma-labs-deck/"}
    if os.path.exists(CONFIG):
        c.update(json.load(open(CONFIG, encoding="utf-8")))
    return c


def ffmpeg():
    try:
        import imageio_ffmpeg
        return imageio_ffmpeg.get_ffmpeg_exe()
    except ImportError:
        sys.exit("ffmpeg missing: run  python -m pip install --user imageio-ffmpeg")


FF = ffmpeg()
LOCKS = {}
LOCKS_GUARD = threading.Lock()
ENCODE_SLOTS = threading.Semaphore(3)


def lock_for(key):
    with LOCKS_GUARD:
        return LOCKS.setdefault(key, threading.Lock())


def lib_path(rel):
    root = os.path.realpath(config()["library"])
    p = os.path.realpath(os.path.join(root, rel or ""))
    if p != root and not p.startswith(root + os.sep):
        raise PermissionError("outside library")
    return p


def probe(path):
    info = subprocess.run([FF, "-nostdin", "-hide_banner", "-i", path], capture_output=True, text=True,
                          errors="ignore").stderr
    m = re.search(r"Duration: (\d+):(\d+):([\d.]+)", info)
    dur = int(m[1]) * 3600 + int(m[2]) * 60 + float(m[3]) if m else 0
    v = re.search(r"Video:.*?(\d{2,5})x(\d{2,5})", info)
    w, h = (int(v[1]), int(v[2])) if v else (0, 0)
    rot = re.search(r"rotation of (-?[\d.]+)", info)
    if rot and abs(round(float(rot[1]))) % 180 == 90:
        w, h = h, w
    hdr = "arib-std-b67" in info or "smpte2084" in info
    return {"duration": round(dur, 2), "w": w, "h": h, "hdr": hdr}


def probe_cached(path):
    st = os.stat(path)
    key = hashlib.sha1(f"{path}|{st.st_size}|{st.st_mtime}".encode()).hexdigest()
    f = os.path.join(CACHE, key + ".json")
    if os.path.exists(f):
        return json.load(open(f))
    d = probe(path)
    json.dump(d, open(f, "w"))
    return d


def rot_filter(rotate):
    return {90: "transpose=1,", 180: "hflip,vflip,", 270: "transpose=2,"}.get(int(rotate or 0) % 360, "")


def tone(hdr):
    return ("zscale=t=linear:npl=203,format=gbrpf32le,zscale=p=bt709,tonemap=hable:desat=0,"
            "zscale=t=bt709:m=bt709:r=tv,format=yuv420p,") if hdr else ""


def thumb(rel, t=0.3, w=320):
    src = lib_path(rel)
    st = os.stat(src)
    key = hashlib.sha1(f"{src}|{st.st_mtime}|{t}|{w}".encode()).hexdigest()
    out = os.path.join(CACHE, key + ".jpg")
    with lock_for(out):
        if not os.path.exists(out):
            with ENCODE_SLOTS:
                if src.lower().endswith(VIDEO):
                    d = probe_cached(src)["duration"] or 1
                    cmd = [FF, "-nostdin", "-loglevel", "error", "-y", "-ss", f"{d * t:.2f}", "-i", src, "-frames:v", "1"]
                else:
                    cmd = [FF, "-nostdin", "-loglevel", "error", "-y", "-i", src, "-frames:v", "1"]
                cmd += ["-vf", f"scale={w}:{w}:force_original_aspect_ratio=decrease", "-q:v", "5", out]
                subprocess.run(cmd, check=True)
    return out


def preview(rel):
    """480px, first 40 s, so the picker can play any clip (HEVC/4K originals don't play in browsers)."""
    src = lib_path(rel)
    st = os.stat(src)
    out = os.path.join(CACHE, hashlib.sha1(f"{src}|{st.st_mtime}|pv".encode()).hexdigest() + ".mp4")
    with lock_for(out):
        if not os.path.exists(out):
            hdr = probe_cached(src)["hdr"]
            vf = tone(hdr) + "fps=30,scale='if(gt(iw,ih),640,360)':-2,format=yuv420p"
            subprocess.run([FF, "-nostdin", "-loglevel", "error", "-y", "-i", src, "-an", "-t", "40", "-vf", vf,
                            "-c:v", "libx264", "-preset", "veryfast", "-crf", "30", "-movflags", "+faststart", out + ".tmp.mp4"],
                           check=True)
            os.replace(out + ".tmp.mp4", out)
    return out


def encode(sid, rel, rotate=0, start=0, length=12):
    """Encode the chosen source into media/<id>.mp4 + .jpg (video) or media/<id>.jpg (image)."""
    if not re.fullmatch(r"[a-z0-9_-]+", sid):
        raise ValueError("bad id")
    src = lib_path(rel)
    rf = rot_filter(rotate)
    if src.lower().endswith(VIDEO):
        info = probe_cached(src)
        vf = tone(info["hdr"]) + rf + "fps=30,scale='if(gt(iw,ih),1280,720)':-2:flags=lanczos,format=yuv420p"
        mp4, jpg = os.path.join(MEDIA, sid + ".mp4"), os.path.join(MEDIA, sid + ".jpg")
        subprocess.run([FF, "-nostdin", "-loglevel", "error", "-y", "-ss", f"{float(start):.2f}", "-i", src, "-an",
                        "-t", f"{float(length):.2f}", "-vf", vf, "-c:v", "libx264", "-preset", "slow", "-crf", "26",
                        "-maxrate", "3000k", "-bufsize", "6000k", "-profile:v", "high", "-pix_fmt", "yuv420p",
                        "-color_primaries", "bt709", "-color_trc", "bt709", "-colorspace", "bt709",
                        "-movflags", "+faststart", mp4 + ".tmp.mp4"], check=True)
        os.replace(mp4 + ".tmp.mp4", mp4)
        subprocess.run([FF, "-nostdin", "-loglevel", "error", "-y", "-i", mp4, "-frames:v", "1", "-q:v", "4", jpg], check=True)
        d = probe(mp4)
        v = int(time.time())
        media = {"type": "video", "src": f"media/{sid}.mp4?v={v}", "poster": f"media/{sid}.jpg?v={v}"}
    else:
        jpg = os.path.join(MEDIA, sid + ".jpg")
        subprocess.run([FF, "-nostdin", "-loglevel", "error", "-y", "-i", src, "-vf",
                        rf + "scale='if(gt(iw,ih),1600,-2)':'if(gt(iw,ih),-2,1600)':flags=lanczos", "-q:v", "3", jpg],
                       check=True)
        d = probe(jpg)
        media = {"type": "image", "src": f"media/{sid}.jpg?v={int(time.time())}"}
    ar = round(d["w"] / d["h"], 2) if d["h"] else 1
    return {"media": media, "ar": 1.78 if ar >= 1.2 else (.75 if ar <= .85 else 1), "w": d["w"], "h": d["h"]}


def read_content():
    s = open(CONTENT, encoding="utf-8").read()
    return json.loads(s[s.index("["): s.rindex("]") + 1])


def write_content(data):
    head = "// Deck content. Edited by the editor (editor/start.bat); safe to edit by hand.\n"
    tmp = CONTENT + ".tmp"
    with open(tmp, "w", encoding="utf-8", newline="\n") as f:
        f.write(head + "window.DECK = " + json.dumps(data, ensure_ascii=False, indent=2) + ";\n")
    os.replace(tmp, CONTENT)


def git(*args):
    r = subprocess.run(["git", *args], cwd=REPO, capture_output=True, text=True, errors="ignore")
    return r.returncode, (r.stdout + r.stderr).strip()


def publish():
    c = config()
    git("add", "content.js", "index.html", "media")
    code, out = git("diff", "--cached", "--quiet")
    log = []
    if code:
        _, o = git("commit", "-m", "Update deck from the editor")
        log.append(o.splitlines()[0] if o else "")
    for r in c["remotes"]:
        code, o = git("push", r, f"HEAD:{c['branch']}")
        log.append(f"{r}: {'ok' if code == 0 else 'FAILED ' + o[-300:]}")
    return {"ok": all("FAILED" not in l for l in log), "log": log, "site": c["site"]}


def listing(rel):
    base = lib_path(rel)
    dirs, files = [], []
    for e in sorted(os.scandir(base), key=lambda e: e.name.lower()):
        if e.name.startswith("."):
            continue
        r = os.path.relpath(e.path, lib_path("")).replace(os.sep, "/")
        if e.is_dir():
            dirs.append({"name": e.name, "path": r})
        elif e.name.lower().endswith(VIDEO + IMAGE):
            files.append({"name": e.name, "path": r, "size": e.stat().st_size,
                          "type": "video" if e.name.lower().endswith(VIDEO) else "image"})
    return {"path": "" if rel in ("", ".") else rel, "dirs": dirs, "files": files}


class H(BaseHTTPRequestHandler):
    def log_message(self, *a):
        pass

    def send_json(self, obj, code=200):
        b = json.dumps(obj, ensure_ascii=False).encode()
        self.send_response(code)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(b)))
        self.end_headers()
        self.wfile.write(b)

    def send_file(self, path, cache=False):
        size = os.path.getsize(path)
        ctype = mimetypes.guess_type(path)[0] or "application/octet-stream"
        if ctype.startswith("text/") or ctype.endswith("javascript"):
            ctype += "; charset=utf-8"
        rng = self.headers.get("Range")
        start, end = 0, size - 1
        if rng and (m := re.match(r"bytes=(\d*)-(\d*)", rng)):
            if m[1]:
                start = int(m[1])
                end = int(m[2]) if m[2] else end
            elif m[2]:
                start = size - int(m[2])
            self.send_response(206)
            self.send_header("Content-Range", f"bytes {start}-{end}/{size}")
        else:
            self.send_response(200)
        self.send_header("Content-Type", ctype)
        self.send_header("Accept-Ranges", "bytes")
        self.send_header("Content-Length", str(end - start + 1))
        self.send_header("Cache-Control", "max-age=86400" if cache else "no-store")
        self.end_headers()
        with open(path, "rb") as f:
            f.seek(start)
            left = end - start + 1
            while left > 0:
                chunk = f.read(min(1 << 20, left))
                if not chunk:
                    break
                try:
                    self.wfile.write(chunk)
                except (ConnectionResetError, BrokenPipeError, ConnectionAbortedError):
                    return
                left -= len(chunk)

    def do_GET(self):
        u = urlparse(self.path)
        q = {k: v[0] for k, v in parse_qs(u.query).items()}
        try:
            if u.path in ("/", "/index.html"):
                return self.send_file(os.path.join(HERE, "index.html"))
            if u.path.startswith("/deck/"):
                rel = unquote(u.path[6:]) or "index.html"
                p = os.path.realpath(os.path.join(REPO, rel))
                if not p.startswith(REPO + os.sep) or os.sep + ".git" in p or not os.path.isfile(p):
                    return self.send_json({"error": "not found"}, 404)
                return self.send_file(p)
            if u.path == "/api/content":
                return self.send_json({"stations": read_content(), "config": config()})
            if u.path == "/api/list":
                return self.send_json(listing(q.get("path", "")))
            if u.path == "/api/info":
                return self.send_json(probe_cached(lib_path(q["path"])))
            if u.path == "/api/thumb":
                return self.send_file(thumb(q["path"], float(q.get("t", .3)), int(q.get("w", 320))), cache=True)
            if u.path == "/api/preview":
                p = lib_path(q["path"])
                return self.send_file(preview(q["path"]) if p.lower().endswith(VIDEO) else p, cache=True)
            self.send_json({"error": "not found"}, 404)
        except Exception as e:
            self.send_json({"error": str(e)}, 500)

    def do_POST(self):
        u = urlparse(self.path)
        body = json.loads(self.rfile.read(int(self.headers.get("Content-Length", 0)) or 0) or b"{}")
        try:
            if u.path == "/api/content":
                write_content(body["stations"])
                return self.send_json({"ok": True})
            if u.path == "/api/encode":
                return self.send_json(encode(body["id"], body["path"], body.get("rotate", 0), body.get("start", 0),
                                             body.get("length", 12)))
            if u.path == "/api/publish":
                if "stations" in body:
                    write_content(body["stations"])
                return self.send_json(publish())
            self.send_json({"error": "not found"}, 404)
        except subprocess.CalledProcessError as e:
            self.send_json({"error": f"ffmpeg failed ({e.returncode})"}, 500)
        except Exception as e:
            self.send_json({"error": str(e)}, 500)


if __name__ == "__main__":
    srv = ThreadingHTTPServer(("127.0.0.1", PORT), H)
    url = f"http://127.0.0.1:{PORT}/"
    print(f"Deck editor: {url}  (library: {config()['library']})  Ctrl+C to stop")
    if "--no-browser" not in sys.argv:
        threading.Timer(.6, lambda: webbrowser.open(url)).start()
    srv.serve_forever()
