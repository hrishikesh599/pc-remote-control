"""Laptop Remote: control this computer from a phone on the same Wi-Fi."""
import hmac
import io
import os
import secrets
import socket
import sys
import threading
import time
from pathlib import Path

from flask import Flask, jsonify, request, send_file
from werkzeug.utils import secure_filename

import inputs

PORT = 5000
PIN = f"{secrets.randbelow(10**6):06d}"
MAC = sys.platform == "darwin"
MOD = "command" if MAC else "ctrl"

# Only these actions can be triggered. Each value is a key or a key combination.
ACTIONS = {
    # slides
    "next": ("right",), "prev": ("left",),
    "end": ("esc",), "black": ("b",), "white": ("w",),
    "fullscreen": ("f11",),
    "pen": (MOD, "p"), "arrow": (MOD, "a"), "erase": ("e",),  # PowerPoint
    # documents
    "pageup": ("pageup",), "pagedown": ("pagedown",),
    "up": ("up",), "down": ("down",),
    "home": ("home",), "last": ("end",),
    "zoomin": (MOD, "="), "zoomout": (MOD, "-"), "zoomreset": (MOD, "0"),
    # media
    "playpause": ("playpause",), "nexttrack": ("nexttrack",), "prevtrack": ("prevtrack",),
    "volup": ("volumeup",), "voldown": ("volumedown",), "mute": ("volumemute",),
    # keyboard
    "enter": ("enter",), "backspace": ("backspace",), "tab": ("tab",),
    "switch": ("command" if MAC else "alt", "tab"),
}

# "Start show" and "Laser" differ between presentation apps
PROFILES = {
    "any": {},
    "powerpoint": {"start": ("command", "shift", "enter") if MAC else ("f5",),
                   "laser": (MOD, "l")},
    "google": {"start": (MOD, "f5"), "laser": ("l",)},
    "impress": {"start": ("f5",)},
    # Adobe Reader on Windows; Document Viewer / Papers on Ubuntu
    "pdf": {"start": ("ctrl", "l") if sys.platform == "win32" else ("f5",)},
}

UPLOADS = Path.home() / "Downloads" / "LaptopRemote"

app = Flask(__name__)
app.config["MAX_CONTENT_LENGTH"] = 100 * 1024 * 1024  # largest file the phone can send
input_lock = threading.Lock()
failures = {}  # ip -> (wrong attempts, time of last one)


@app.before_request
def check_pin():
    if not request.path.startswith("/api/"):
        return None
    ip = request.remote_addr
    count, last = failures.get(ip, (0, 0))
    if count >= 5:
        if time.time() - last < 60:
            return jsonify(error="Too many wrong PINs. Wait a minute."), 429
        count = 0
    if not hmac.compare_digest(request.headers.get("X-Pin", "").encode(), PIN.encode()):
        failures[ip] = (count + 1, time.time())
        return jsonify(error="Wrong PIN"), 401
    failures.pop(ip, None)
    return None


def body():
    data = request.get_json(silent=True)
    return data if isinstance(data, dict) else {}


def clamp(value, limit):
    try:
        return max(-limit, min(limit, int(value)))
    except (TypeError, ValueError, OverflowError):
        return 0


@app.get("/")
def index():
    return send_file(Path(__file__).with_name("remote.html"))


@app.post("/api/ping")
def ping():
    return jsonify(ok=True)


@app.post("/api/action")
def action():
    data = body()
    name = str(data.get("name"))
    keys = PROFILES.get(str(data.get("app")), {}).get(name) or ACTIONS.get(name)
    if not keys:
        return jsonify(error="Unknown action"), 400
    with input_lock:
        inputs.hotkey(*keys)
    return jsonify(ok=True)


@app.post("/api/mouse")
def mouse():
    data = body()
    kind = data.get("type")
    with input_lock:
        if kind == "move":
            inputs.move(clamp(data.get("dx"), 500), clamp(data.get("dy"), 500))
        elif kind == "click":
            inputs.click("right" if data.get("button") == "right" else "left")
        elif kind == "scroll":
            inputs.scroll(clamp(data.get("dy"), 10))
        elif kind in ("down", "up"):
            inputs.hold(kind == "down")
        else:
            return jsonify(error="Unknown mouse event"), 400
    return jsonify(ok=True)


@app.post("/api/type")
def type_text():
    with input_lock:
        inputs.write(str(body().get("text", ""))[:500])
    return jsonify(ok=True)


@app.get("/api/screen")
def screen():
    if sys.platform.startswith("linux") and os.environ.get("XDG_SESSION_TYPE") == "wayland":
        return jsonify(error="Screen preview is not available on Ubuntu Wayland"), 501
    try:
        from PIL import ImageGrab
        image = ImageGrab.grab().convert("RGB")
        image.thumbnail((960, 960))
        picture = io.BytesIO()
        image.save(picture, "JPEG", quality=60)
    except Exception as error:
        print("Screen preview failed:", error)
        return jsonify(error="Could not capture the screen"), 501
    picture.seek(0)
    response = send_file(picture, mimetype="image/jpeg")
    response.headers["Cache-Control"] = "no-store"
    return response


@app.post("/api/upload")
def upload():
    file = request.files.get("file")
    if not file or not file.filename:
        return jsonify(error="No file chosen"), 400
    name = Path(secure_filename(file.filename) or "file")
    UPLOADS.mkdir(parents=True, exist_ok=True)
    target, n = UPLOADS / name, 1
    while target.exists():  # never overwrite
        target, n = UPLOADS / f"{name.stem}_{n}{name.suffix}", n + 1
    file.save(target)
    return jsonify(ok=True, name=target.name)


def local_ip():
    s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    try:
        s.connect(("10.255.255.255", 1))  # sends nothing; picks the LAN interface
        return s.getsockname()[0]
    except OSError:
        return "127.0.0.1"
    finally:
        s.close()


if __name__ == "__main__":
    url = f"http://{local_ip()}:{PORT}"
    print(f"\n  Open on your phone:  {url}\n  PIN:                 {PIN}\n")
    try:
        import qrcode
        qr = qrcode.QRCode(border=2)
        qr.add_data(url)
        qr.print_ascii(invert=True)
    except Exception:
        pass  # QR code is only a convenience
    app.run(host="0.0.0.0", port=PORT, threaded=True)
