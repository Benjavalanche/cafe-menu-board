#!/usr/bin/env python3
"""Sunday Crumb menu board server.

Runs on Windows, macOS, Linux, Raspberry Pi and other single-board computers.
Python 3.8+ only, no extra packages.

  Start:          python3 server.py        (Windows: py server.py)
  TV page:        http://<this computer>:8080/tv
  Phone page:     http://<this computer>:8080/control

Options:
  --set-pin 1234   require this PIN on the phone before prices, items or settings change
  --clear-pin      turn the PIN off
                   (both save the setting and exit; a running server uses it right away)
  --port 8081      use another port (saved)
  --no-qr          don't draw the QR code in this window
"""
import argparse
import json
import os
import re
import secrets
import shutil
import socket
import subprocess
import sys
import threading
import time
import uuid
from datetime import date
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs, urlparse

VERSION = "2.5"

HERE = os.path.dirname(os.path.abspath(__file__))
PUBLIC = os.path.join(HERE, "public")
DATA_DIR = os.path.join(HERE, "data")
STATE_FILE = os.path.join(DATA_DIR, "menu.json")
CONFIG_FILE = os.path.join(DATA_DIR, "config.json")
SEED_FILE = os.path.join(HERE, "seed.json")
BACKUP_DIR = os.path.join(DATA_DIR, "backups")
NETCTL = "/usr/local/sbin/menu-board-netctl"
HOTSPOT_IP = "10.42.0.1"
DEFAULT_PIN = "2468"
PIN_LOCK_TRIES = 5          # wrong PINs allowed from one device...
PIN_LOCK_SECONDS = 300      # ...before it has to wait this long
_pin_fails = {}
PORT = 8080
PHONE_URLS = []

ROUTES = {"/": "index.html", "/tv": "tv.html", "/control": "control.html", "/setup": "setup.html", "/guide": "guide.html"}
TYPES = {
    ".html": "text/html; charset=utf-8",
    ".js": "application/javascript; charset=utf-8",
    ".css": "text/css; charset=utf-8",
    ".json": "application/json; charset=utf-8",
    ".txt": "text/plain; charset=utf-8",
    ".webmanifest": "application/manifest+json",
    ".png": "image/png",
    ".svg": "image/svg+xml",
    ".ico": "image/x-icon",
    ".ttf": "font/ttf",
    ".woff2": "font/woff2",
}
# Changes that need the PIN (when one is set). Sold-out taps and the daily lineup never do.
PROTECTED_OPS = {"setAllergens", "setPrice", "rename", "setDesc", "setBadge", "setKosher", "addItem", "deleteItem", "moveItem", "setCatHours",
                 "addCat", "renameCat", "deleteCat", "moveCat", "set", "setText", "resetSample"}
PRICE_RE = re.compile(r"^\d{1,4}(\.\d{1,2})?$")
TIME_RE = re.compile(r"^([01]\d|2[0-3]):[0-5]\d$")
COLOR_RE = re.compile(r"^#[0-9a-fA-F]{6}$")

# Display settings: name -> (kind, allowed values or limits, default)
SETTINGS = {
    "soldOut": ("enum", ["strike", "hide"], "strike"),
    "theme": ("enum", ["rose", "blush", "ivory", "noir", "midnight", "chalk", "white"], "rose"),
    "style": ("enum", ["cards", "classic", "bistro"], "cards"),
    "logo": ("enum", ["left", "right", "off"], "left"),
    "signupOn": ("bool", None, True),
    "signupUrl": ("url", None, "https://example.com/newsletter"),
    "accent": ("color", None, ""),
    "textSize": ("enum", ["auto", "large", "medium", "small"], "auto"),
    "columns": ("enum", ["auto", "1", "2", "3", "4", "5"], "auto"),
    "showDesc": ("bool", None, True),
    "showDate": ("bool", None, True),
    "dollar": ("bool", None, False),
    "rotate": ("enum", ["none", "cw", "ccw"], "none"),
    "margin": ("int", (0, 10), 0),
    "announceOn": ("bool", None, False),
    "scheduleOn": ("bool", None, False),
    "offFrom": ("time", None, "18:00"),
    "offTo": ("time", None, "08:30"),
    "qrOnStart": ("bool", None, True),
    "kosherOn": ("bool", None, False),
    "kosherMarks": ("bool", None, True),
    "cents": ("enum", ["always", "trim"], "always"),
    "messageOn": ("bool", None, False),
    "allergensOn": ("bool", None, False),
    "allergenLegend": ("bool", None, True),
}
ALLERGENS = ["gluten", "milk", "egg", "treenut", "peanut", "soy", "sesame", "fish", "vegan"]
BADGES = ["", "new", "fav", "season"]
TEXT_DEFAULTS = {"signupText": "Join our email list", "soldOutText": "Sold out", "lowText": "Almost gone",
                 "kosherText": "Kosher", "allergenNote": "Please ask us about allergens."}
TEXTS = {"allergenNote": 100, "soldOutText": 24, "lowText": 24, "kosherText": 60, "messageText": 160, "signupText": 40, "shopName": 60, "tagline": 80, "footerLeft": 100, "footerRight": 100, "announcement": 120}

cond = threading.Condition()
state = {}
version = 0


def read_json(path):
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def normalize(s):
    """Fill in anything missing, so menus saved by older versions keep working."""
    settings = s.setdefault("settings", {})
    for key, (_, _, default) in SETTINGS.items():
        settings.setdefault(key, default)
    settings.setdefault("qrNonce", 0)
    for key in TEXTS:
        s.setdefault(key, TEXT_DEFAULTS.get(key, ""))
    s.setdefault("categories", [])
    s.setdefault("items", [])
    s.setdefault("day", date.today().isoformat())
    return s


def load():
    """Load the menu. If the file is damaged (power cut), fall back to the newest good backup."""
    global state
    candidates = [STATE_FILE] if os.path.exists(STATE_FILE) else []
    if os.path.isdir(BACKUP_DIR):
        candidates += [os.path.join(BACKUP_DIR, f) for f in sorted(os.listdir(BACKUP_DIR), reverse=True) if f.endswith(".json")]
    for path in candidates:
        try:
            data = read_json(path)
            if isinstance(data, dict) and isinstance(data.get("items"), list):
                if path != STATE_FILE:
                    say("Menu file was damaged; restored from backup %s" % os.path.basename(path))
                state = normalize(data)
                return
        except (OSError, ValueError):
            continue
    state = normalize(read_json(SEED_FILE))


def backup(tag=None):
    """Keep a dated copy of the menu (14 most recent)."""
    if not os.path.exists(STATE_FILE):
        return
    os.makedirs(BACKUP_DIR, exist_ok=True)
    name = "menu-%s.json" % (tag or date.today().isoformat())
    shutil.copyfile(STATE_FILE, os.path.join(BACKUP_DIR, name))
    files = sorted(f for f in os.listdir(BACKUP_DIR) if f.endswith(".json"))
    for old in files[:-14]:
        try:
            os.remove(os.path.join(BACKUP_DIR, old))
        except OSError:
            pass


def save():
    os.makedirs(DATA_DIR, exist_ok=True)
    tmp = STATE_FILE + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(state, f, ensure_ascii=False, indent=1)
        f.flush()
        os.fsync(f.fileno())
    os.replace(tmp, STATE_FILE)


def norm_price(p):
    p = str(p).strip().lstrip("$").strip()
    if not PRICE_RE.match(p):
        raise ValueError("Price should look like 7.50")
    return "%.2f" % float(p)


def clean_name(s, limit=60):
    s = str(s or "").strip()
    if not s:
        raise ValueError("Name is required")
    return s[:limit]


def find(item_id):
    for it in state["items"]:
        if it["id"] == item_id:
            return it
    raise ValueError("That item no longer exists")


def find_cat(cat_id):
    for c in state["categories"]:
        if c["id"] == cat_id:
            return c
    raise ValueError("That category no longer exists")


def check_setting(key, value):
    if key not in SETTINGS:
        raise ValueError("Unknown setting")
    kind, allowed, _ = SETTINGS[key]
    if kind == "enum" and value in allowed:
        return value
    if kind == "bool" and isinstance(value, bool):
        return value
    if kind == "int" and isinstance(value, int) and not isinstance(value, bool) and allowed[0] <= value <= allowed[1]:
        return value
    if kind == "time" and isinstance(value, str) and TIME_RE.match(value):
        return value
    if kind == "color" and isinstance(value, str) and (value == "" or COLOR_RE.match(value)):
        return value.lower()
    if kind == "url" and isinstance(value, str):
        value = value.strip()
        if not re.match(r"^https?://[^\s]+$", value):
            raise ValueError("The link should start with https://")
        if len(value) > 100:
            raise ValueError("That link is too long for a QR code (100 characters max)")
        return value
    raise ValueError("That value isn't allowed for this setting")


def move_in_list(lst, index, step):
    j = index + step
    if 0 <= j < len(lst):
        lst[index], lst[j] = lst[j], lst[index]


def apply(op):
    """Apply one change. Caller holds the lock."""
    global state
    kind = op.get("op")
    items = state["items"]
    if kind == "toggleOut":
        it = find(op["id"])
        it["out"] = not it.get("out", False)
        it["low"] = False
    elif kind == "toggleLow":
        it = find(op["id"])
        it["low"] = not it.get("low", False)
        if it["low"]:
            it["out"] = False
    elif kind == "setOn":
        it = find(op["id"])
        it["on"] = bool(op["on"])
        if not it["on"]:
            it["out"] = False
    elif kind == "setAllOn":
        for it in items:
            it["on"] = bool(op["on"])
            it["out"] = False
    elif kind == "clearSoldOut":
        for it in items:
            it["out"] = False
            it["low"] = False
    elif kind == "setPrice":
        find(op["id"])["price"] = norm_price(op["price"])
    elif kind == "rename":
        find(op["id"])["name"] = clean_name(op["name"])
    elif kind == "setDesc":
        find(op["id"])["desc"] = str(op.get("desc") or "").strip()[:80]
    elif kind == "setAllergens":
        codes = op.get("codes")
        if not isinstance(codes, list) or any(c not in ALLERGENS for c in codes):
            raise ValueError("Unknown allergen")
        find(op["id"])["allergens"] = [c for c in ALLERGENS if c in codes]
    elif kind == "setKosher":
        if op.get("value") not in ("", "dairy", "parve"):
            raise ValueError("Unknown kosher mark")
        find(op["id"])["kosher"] = op["value"]
    elif kind == "setCatHours":
        c = find_cat(op["id"])
        f, t = str(op.get("from") or ""), str(op.get("to") or "")
        if (f or t) and not (TIME_RE.match(f) and TIME_RE.match(t)):
            raise ValueError("Pick both a start and an end time")
        if f and f == t:
            raise ValueError("Start and end can't be the same")
        c["from"], c["to"] = f, t
    elif kind == "setBadge":
        if op.get("badge") not in BADGES:
            raise ValueError("Unknown badge")
        find(op["id"])["badge"] = op["badge"]
    elif kind == "addItem":
        find_cat(op.get("cat"))
        items.append({"id": "i" + uuid.uuid4().hex[:8], "cat": op["cat"], "name": clean_name(op.get("name")),
                      "price": norm_price(op.get("price")), "on": True, "out": False})
    elif kind == "deleteItem":
        find(op["id"])
        state["items"] = [i for i in items if i["id"] != op["id"]]
    elif kind == "moveItem":
        it = find(op["id"])
        same = [i for i, x in enumerate(items) if x["cat"] == it["cat"]]
        pos = same.index(items.index(it))
        target = pos + (1 if op.get("dir") == 1 else -1)
        if 0 <= target < len(same):
            a, b = same[pos], same[target]
            items[a], items[b] = items[b], items[a]
    elif kind == "addCat":
        state["categories"].append({"id": "c" + uuid.uuid4().hex[:8], "name": clean_name(op.get("name"), 40)})
    elif kind == "renameCat":
        find_cat(op["id"])["name"] = clean_name(op.get("name"), 40)
    elif kind == "deleteCat":
        find_cat(op["id"])
        if any(i["cat"] == op["id"] for i in items):
            raise ValueError("Move or delete its items first")
        state["categories"] = [c for c in state["categories"] if c["id"] != op["id"]]
    elif kind == "moveCat":
        cats = state["categories"]
        move_in_list(cats, cats.index(find_cat(op["id"])), 1 if op.get("dir") == 1 else -1)
    elif kind == "set":
        key = op.get("key")
        state["settings"][key] = check_setting(key, op.get("value"))
    elif kind == "setText":
        key = op.get("key")
        if key not in TEXTS:
            raise ValueError("Unknown text")
        state[key] = str(op.get("value") or "").strip()[:TEXTS[key]] or TEXT_DEFAULTS.get(key, "")
    elif kind == "showQr":
        state["settings"]["qrNonce"] = int(state["settings"].get("qrNonce", 0)) + 1
    elif kind == "resetSample":
        state = normalize(read_json(SEED_FILE))
        state["day"] = date.today().isoformat()
    else:
        raise ValueError("Unknown change")


def commit():
    """Save and wake every open TV and phone. Caller holds the lock."""
    global version
    version += 1
    state["updatedAt"] = int(time.time() * 1000)
    save()
    cond.notify_all()


def broadcast():
    """Wake every open TV and phone without saving (network status changed). Caller holds the lock."""
    global version
    version += 1
    cond.notify_all()


def snapshot():
    return json.dumps({"version": version, "state": state, "phoneUrls": PHONE_URLS,
                       "net": NET.info(), "pin": pin_info(), "appVersion": VERSION}, ensure_ascii=False)


def daily_reset_loop():
    """At the first minute of each new day, bring sold-out items back."""
    while True:
        time.sleep(60)
        today = date.today().isoformat()
        with cond:
            if state.get("day") != today:
                backup()
                state["day"] = today
                for it in state["items"]:
                    it["out"] = False
                    it["low"] = False
                commit()


def public_file(url_path):
    """Map a URL to a file inside public/, refusing anything outside it."""
    rel = ROUTES.get(url_path, url_path.lstrip("/"))
    if not rel or "\\" in rel or any(part.startswith(".") for part in rel.split("/")):
        return None
    full = os.path.realpath(os.path.join(PUBLIC, *rel.split("/")))
    root = os.path.realpath(PUBLIC)
    if not full.startswith(root + os.sep) or not os.path.isfile(full):
        return None
    return full



def local_ssid():
    """Best-effort name of the Wi-Fi this computer is on (shown next to QR codes)."""
    try:
        if os.name == "nt":
            text = subprocess.run(["netsh", "wlan", "show", "interfaces"], capture_output=True, text=True, timeout=5).stdout
            m = re.search(r"^\s*SSID\s*:\s*(.+)$", text, re.M)
            return m.group(1).strip() if m else None
        text = subprocess.run(["nmcli", "-t", "-f", "ACTIVE,SSID", "device", "wifi", "list", "--rescan", "no"],
                              capture_output=True, text=True, timeout=5).stdout
        for line in text.splitlines():
            if line.startswith("yes:"):
                return line[4:].replace("\\:", ":")
    except (OSError, subprocess.SubprocessError):
        pass
    return None


class Net:
    """Keeps the board on Wi-Fi. With no network, it starts its own setup Wi-Fi so a phone can
    connect, pick the shop's network and type the password. Only used on Linux boards set up
    with linux/install.sh (NetworkManager + the menu-board-netctl helper); otherwise it just
    reports which Wi-Fi this computer is on."""

    def __init__(self):
        self.managed = False
        self.mode = "unmanaged"     # unmanaged | starting | online | hotspot | connecting
        self.ssid = None
        self.ethernet = False
        self.error = ""
        self.joining = ""
        self.networks = []
        self.joined_nonce = 0
        self.joined_ssid = ""
        self.hotspot_error = ""
        self.last_client = 0.0
        self.pending = None
        self.controls_opened = 0
        self.wake = threading.Event()

    # ----- helpers -----
    def helper(self, *args, stdin=None, timeout=120):
        try:
            r = subprocess.run(["sudo", "-n", NETCTL] + list(args), capture_output=True, text=True,
                               timeout=timeout, input=stdin)
            return json.loads(r.stdout.strip().splitlines()[-1]) if r.stdout.strip() else {"ok": False, "error": r.stderr.strip()}
        except (OSError, ValueError, IndexError, subprocess.SubprocessError) as e:
            return {"ok": False, "error": str(e)}

    def info(self):
        cfg = load_config()
        return {
            "managed": self.managed, "mode": self.mode, "ssid": self.ssid, "ethernet": self.ethernet,
            "error": self.error, "joining": self.joining, "networks": self.networks,
            "joinedNonce": self.joined_nonce, "joinedSsid": self.joined_ssid,
            "hotspotSsid": cfg.get("hotspotSsid", ""),
            "hotspotPass": cfg.get("hotspotPass", "") if self.mode in ("hotspot", "connecting") else "",
            "hotspotError": self.hotspot_error,
            "setupUrl": "http://%s:%d/setup" % (HOTSPOT_IP, PORT),
            "everConnected": bool(cfg.get("everConnected")),
            "controlsOpened": self.controls_opened,
        }

    def changed(self):
        with cond:
            broadcast()

    def touch(self, client_ip):
        if client_ip.startswith("10.42.0."):
            self.last_client = time.time()

    # ----- requests from the phone -----
    def request_connect(self, ssid, password):
        if not self.managed:
            raise ValueError("Wi-Fi setup isn't available on this computer")
        ssid = str(ssid or "").strip()
        if not ssid or len(ssid) > 32:
            raise ValueError("Pick a network")
        self.pending = ("connect", ssid, str(password or ""))
        self.mode, self.joining, self.error = "connecting", ssid, ""
        self.wake.set()

    def request_setup(self):
        if not self.managed:
            raise ValueError("Wi-Fi setup isn't available on this computer")
        self.pending = ("hotspot",)
        self.wake.set()

    def request_scan(self):
        if not self.managed:
            raise ValueError("Wi-Fi setup isn't available on this computer")
        self.pending = ("scan",)
        self.wake.set()

    # ----- the loop -----
    def start_hotspot(self, reason):
        cfg = load_config()
        if self.mode != "hotspot":
            res = self.helper("scan", timeout=40)
            if res.get("ok"):
                self.networks = res.get("networks", [])
        res = self.helper("hotspot-start", cfg["hotspotSsid"], cfg["hotspotPass"])
        self.mode = "hotspot"
        self.hotspot_error = "" if res.get("ok") else (res.get("error") or "Setup network failed")
        if reason:
            self.error = reason
        self.changed()

    def go_online(self, st):
        self.mode, self.ssid, self.ethernet = "online", st.get("ssid"), bool(st.get("ethernet"))
        cfg = load_config()
        if not cfg.get("everConnected"):
            cfg["everConnected"] = True
            save_config(cfg)

    def run(self):
        st = self.helper("status", timeout=20)
        usable = os.path.exists(NETCTL) and st.get("ok") and (st.get("wifiDevice") or st.get("ethernet"))
        if not usable:
            self.managed = False
            while True:  # just keep the Wi-Fi name and addresses current
                ssid = local_ssid()
                if ssid != self.ssid:
                    self.ssid = ssid
                    self.changed()
                refresh_urls()
                time.sleep(60)
        self.managed = True
        self.mode = "starting"
        cfg = load_config()
        if not cfg.get("hotspotSsid"):
            cfg["hotspotSsid"] = "MenuBoard-" + secrets.token_hex(2).upper()
            cfg["hotspotPass"] = "".join(secrets.choice("23456789") for _ in range(8))
            save_config(cfg)
        # Give saved networks up to a minute to connect after boot.
        for _ in range(int(os.environ.get("MENU_BOOT_WAIT", "20"))):
            st = self.helper("status", timeout=20)
            if st.get("connected"):
                break
            time.sleep(3)
        if st.get("connected"):
            self.go_online(st)
            self.changed()
        else:
            self.start_hotspot("")
        offline_since, last_retry = None, time.time()
        while True:
            self.wake.wait(20)
            self.wake.clear()
            job, self.pending = self.pending, None
            if job and job[0] == "connect":
                self.changed()
                time.sleep(4)  # let the phone show its "watch the TV" message first
                res = self.helper("connect", job[1], stdin=job[2], timeout=150)
                st = self.helper("status", timeout=20)
                if res.get("ok") and st.get("connected"):
                    self.go_online(st)
                    self.error, self.joining = "", ""
                    self.joined_nonce += 1
                    self.joined_ssid = st.get("ssid") or job[1]
                    refresh_urls()
                    self.changed()
                else:
                    self.joining = ""
                    self.start_hotspot("Couldn't join %s. %s" % (job[1], res.get("error") or ""))
                continue
            if job and job[0] == "hotspot":
                self.start_hotspot("")
                continue
            if job and job[0] == "scan":
                if self.mode == "hotspot":
                    self.helper("hotspot-stop", timeout=20)
                    time.sleep(2)
                res = self.helper("scan", timeout=40)
                if res.get("ok"):
                    self.networks = res.get("networks", [])
                if self.mode == "hotspot":
                    cfg = load_config()
                    self.helper("hotspot-start", cfg["hotspotSsid"], cfg["hotspotPass"])
                self.changed()
                continue
            st = self.helper("status", timeout=20)
            if self.mode == "online":
                if st.get("connected"):
                    offline_since = None
                    if st.get("ssid") != self.ssid or bool(st.get("ethernet")) != self.ethernet:
                        self.ssid, self.ethernet = st.get("ssid"), bool(st.get("ethernet"))
                        self.changed()
                else:
                    offline_since = offline_since or time.time()
                    if time.time() - offline_since > 180:
                        offline_since = None
                        last_retry = time.time()
                        self.start_hotspot("Lost the Wi-Fi connection")
            elif self.mode == "hotspot":
                if st.get("connected") and st.get("ethernet"):
                    self.helper("hotspot-stop")
                    self.go_online(st)
                    self.error = ""
                    self.changed()
                # Every 10 minutes, if nobody is using the setup network, try the saved Wi-Fi again.
                elif st.get("saved") and time.time() - last_retry > 600 and time.time() - self.last_client > 300:
                    last_retry = time.time()
                    res = self.helper("reconnect", timeout=60)
                    st = self.helper("status", timeout=20)
                    if res.get("ok") and st.get("connected"):
                        self.go_online(st)
                        self.error = ""
                        self.changed()
                    else:
                        self.start_hotspot(self.error)
            refresh_urls()


NET = Net()


def refresh_urls():
    """Recompute the phone addresses; tell screens if they changed (new network, new IP)."""
    global PHONE_URLS
    ips = lan_ips()
    if HOTSPOT_IP in ips and NET.mode == "hotspot":
        ips.remove(HOTSPOT_IP)
        ips.insert(0, HOTSPOT_IP)
    urls = ["http://%s:%d/control" % (ip, PORT) for ip in ips]
    if urls != PHONE_URLS:
        PHONE_URLS = urls
        NET.changed()


def wifi_qr_text(ssid, password):
    esc = lambda v: re.sub(r'([\;,:"])', r"\\\1", v)
    return "WIFI:T:WPA;S:%s;P:%s;;" % (esc(ssid), esc(password))


class Handler(BaseHTTPRequestHandler):
    server_version = "PGMenu/2.0"

    def log_message(self, fmt, *args):
        pass

    def send_body(self, code, body, ctype, cache=False):
        self.send_response(code)
        self.send_header("Content-Type", ctype)
        self.send_header("Cache-Control", "max-age=86400" if cache else "no-store")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def send_json(self, code, obj):
        self.send_body(code, json.dumps(obj, ensure_ascii=False).encode("utf-8"), TYPES[".json"])

    def do_GET(self):
        NET.touch(self.client_address[0])
        path = urlparse(self.path).path
        if path == "/api/state":
            with cond:
                body = snapshot()
            return self.send_body(200, body.encode("utf-8"), TYPES[".json"])
        if path == "/api/events":
            return self.stream_events()
        if path == "/qr.svg":
            import qr
            which = parse_qs(urlparse(self.path).query).get("for", ["phone"])[0]
            if which == "wifi" and NET.mode not in ("hotspot", "connecting") and not self.client_address[0].startswith("127."):
                return self.send_body(404, b"Not found", "text/plain")
            cfg = load_config()
            text = {"wifi": wifi_qr_text(cfg.get("hotspotSsid", ""), cfg.get("hotspotPass", "")),
                    "setup": "http://%s:%d/setup" % (HOTSPOT_IP, PORT),
                    "signup": state["settings"].get("signupUrl") or ""}.get(which, PHONE_URLS[0] if PHONE_URLS else "")
            return self.send_body(200, qr.to_svg(qr.make(text)).encode("utf-8"), TYPES[".svg"])
        if path == "/logo":
            for name, ctype in (("logo.png", "image/png"), ("logo.jpg", "image/jpeg")):
                custom = os.path.join(DATA_DIR, name)
                if os.path.exists(custom):
                    with open(custom, "rb") as f:
                        return self.send_body(200, f.read(), ctype)
            with open(os.path.join(PUBLIC, "logo.png"), "rb") as f:
                return self.send_body(200, f.read(), "image/png")
        if path == "/api/export":
            with cond:
                body = json.dumps(state, ensure_ascii=False, indent=1).encode("utf-8")
            self.send_response(200)
            self.send_header("Content-Type", TYPES[".json"])
            self.send_header("Content-Disposition", 'attachment; filename="menu-backup-%s.json"' % date.today().isoformat())
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)
            return
        if path == "/control" and not self.client_address[0].startswith("127."):
            NET.controls_opened += 1
            with cond:
                broadcast()
        full = public_file(path)
        if not full:
            return self.send_body(404, b"Not found", "text/plain")
        ext = os.path.splitext(full)[1].lower()
        with open(full, "rb") as f:
            self.send_body(200, f.read(), TYPES.get(ext, "application/octet-stream"), cache=ext in (".ttf", ".woff2"))

    def do_POST(self):
        global state
        NET.touch(self.client_address[0])
        path = urlparse(self.path).path
        if path not in ("/api/op", "/api/net", "/api/import", "/api/logo", "/api/pin"):
            return self.send_body(404, b"Not found", "text/plain")
        length = int(self.headers.get("Content-Length") or 0)
        if length <= 0 or length > (4000000 if path in ("/api/import", "/api/logo") else 20000):
            return self.send_json(400, {"error": "Bad request"})
        try:
            op = json.loads(self.rfile.read(length).decode("utf-8"))
            if not isinstance(op, dict):
                raise ValueError
        except ValueError:
            return self.send_json(400, {"error": "Bad request"})
        client = self.client_address[0]
        given = self.headers.get("X-Menu-Pin", "")
        if path == "/api/pin":
            return self.pin_request(op, client, given)
        if path == "/api/op":
            guarded = pin_scope() == "all" or op.get("op") in PROTECTED_OPS
        else:
            guarded = True
        # First-time Wi-Fi setup over the board's own setup network never needs the PIN.
        if path == "/api/net" and NET.mode in ("hotspot", "connecting") and not load_config().get("everConnected"):
            guarded = False
        if guarded:
            ok, err = pin_ok(client, given)
            if not ok:
                if err == "locked":
                    return self.send_json(429, {"error": "Too many wrong PINs. Wait 5 minutes and try again."})
                return self.send_json(403, {"error": "pin"})
        if path == "/api/net":
            try:
                action = op.get("action")
                if action == "connect":
                    NET.request_connect(op.get("ssid"), op.get("password"))
                elif action == "setup":
                    NET.request_setup()
                elif action == "scan":
                    NET.request_scan()
                else:
                    raise ValueError("Unknown action")
            except ValueError as e:
                return self.send_json(400, {"error": str(e)})
            with cond:
                broadcast()
            return self.send_json(200, {"ok": True})
        if path == "/api/logo":
            import base64
            try:
                raw = base64.b64decode(str(op.get("data", "")).split(",")[-1], validate=True)
            except ValueError:
                return self.send_json(400, {"error": "Couldn't read that picture"})
            if raw.startswith(b"\x89PNG"):
                name, other = "logo.png", "logo.jpg"
            elif raw.startswith(b"\xff\xd8"):
                name, other = "logo.jpg", "logo.png"
            elif op.get("reset"):
                name = None
            else:
                return self.send_json(400, {"error": "Use a PNG or JPG picture"})
            os.makedirs(DATA_DIR, exist_ok=True)
            for f in ("logo.png", "logo.jpg"):
                if os.path.exists(os.path.join(DATA_DIR, f)) and (name is None or f == other):
                    os.remove(os.path.join(DATA_DIR, f))
            if name:
                with open(os.path.join(DATA_DIR, name), "wb") as f:
                    f.write(raw)
            with cond:
                state["settings"]["logoStamp"] = int(time.time())
                commit()
            return self.send_json(200, {"ok": True})
        if path == "/api/import":
            data = op.get("menu") if isinstance(op.get("menu"), dict) else op
            if not isinstance(data.get("items"), list) or not isinstance(data.get("categories"), list):
                return self.send_json(400, {"error": "That file isn't a menu backup"})
            with cond:
                backup("before-restore-%d" % int(time.time()))
                state = normalize(data)
                commit()
            return self.send_json(200, {"ok": True})
        with cond:
            try:
                apply(op)
                error = None
            except (ValueError, KeyError, TypeError) as e:
                error = str(e) or "Bad request"
            if not error:
                commit()
            v = version
        if error:
            return self.send_json(400, {"error": error})
        self.send_json(200, {"ok": True, "version": v})

    def pin_request(self, op, client, given):
        """Check, change or turn off the PIN from the phone (always needs the current PIN)."""
        action = op.get("action")
        ok, err = pin_ok(client, given)
        if not ok:
            if err == "locked":
                return self.send_json(429, {"error": "Too many wrong PINs. Wait 5 minutes and try again."})
            return self.send_json(403, {"error": "pin"})
        cfg = load_config()
        if action == "check":
            return self.send_json(200, {"ok": True})
        if action == "set":
            new = str(op.get("pin") or "").strip()
            if not new.isdigit() or not 4 <= len(new) <= 8:
                return self.send_json(400, {"error": "The PIN should be 4 to 8 digits"})
            cfg["pin"] = new
        elif action == "off":
            cfg["pin"] = ""
        elif action == "scope" and op.get("scope") in ("all", "changes"):
            cfg["pinScope"] = op["scope"]
        else:
            return self.send_json(400, {"error": "Unknown action"})
        save_config(cfg)
        with cond:
            broadcast()
        return self.send_json(200, {"ok": True})

    def stream_events(self):
        self.send_response(200)
        self.send_header("Content-Type", "text/event-stream")
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        last = -1
        try:
            while True:
                with cond:
                    if version == last:
                        cond.wait(timeout=15)
                    data = None
                    if version != last:
                        last = version
                        data = snapshot()
                if data is None:
                    self.wfile.write(b": ping\n\n")
                else:
                    self.wfile.write(("data: " + data + "\n\n").encode("utf-8"))
                self.wfile.flush()
        except (BrokenPipeError, ConnectionResetError, ConnectionAbortedError, OSError):
            return


def lan_ips():
    """This computer's network addresses, most likely one first."""
    found = []
    s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    try:
        s.connect(("10.255.255.255", 1))  # picks the main network; no packet is sent
        found.append(s.getsockname()[0])
    except OSError:
        pass
    finally:
        s.close()
    try:
        for info in socket.getaddrinfo(socket.gethostname(), None, socket.AF_INET):
            found.append(info[4][0])
    except OSError:
        pass
    out = []
    for ip in found:
        if ip not in out and not ip.startswith(("127.", "169.254.")):
            out.append(ip)
    return out or ["127.0.0.1"]


def load_config():
    try:
        return read_json(CONFIG_FILE)
    except (OSError, ValueError):
        return {}


def current_pin():
    """The PIN, read each time so a change from another window works without a restart.
    No PIN saved yet means the default PIN; an empty saved PIN means the PIN is off."""
    if os.environ.get("MENU_PIN"):
        return os.environ["MENU_PIN"].strip()
    cfg = load_config()
    return str(cfg["pin"]).strip() if "pin" in cfg else DEFAULT_PIN


def pin_scope():
    """'all': every change needs the PIN. 'changes': sold-out taps and the daily lineup don't."""
    return "changes" if load_config().get("pinScope") == "changes" else "all"


def pin_info():
    pin = current_pin()
    return {"required": bool(pin), "scope": pin_scope(), "isDefault": pin == DEFAULT_PIN}


def pin_ok(client_ip, given):
    """Check a PIN, locking a device out for a while after too many wrong tries.
    Returns (ok, error_code)."""
    pin = current_pin()
    if not pin:
        return True, None
    now = time.time()
    fails, until = _pin_fails.get(client_ip, (0, 0))
    if now < until:
        return False, "locked"
    if secrets.compare_digest(str(given or ""), pin):
        _pin_fails.pop(client_ip, None)
        return True, None
    fails += 1
    _pin_fails[client_ip] = (0, now + PIN_LOCK_SECONDS) if fails >= PIN_LOCK_TRIES else (fails, 0)
    return False, "pin"


def save_config(cfg):
    os.makedirs(DATA_DIR, exist_ok=True)
    with open(CONFIG_FILE, "w", encoding="utf-8") as f:
        json.dump(cfg, f, indent=1)


def say(text=""):
    try:
        print(text, flush=True)
    except UnicodeEncodeError:
        print(text.encode("ascii", "replace").decode("ascii"), flush=True)


def print_qr(url):
    import qr
    m = qr.make(url)
    try:
        say(qr.to_terminal(m))
    except Exception:
        for row in m:
            print("".join("##" if v else "  " for v in row))


def main():
    global PORT, PHONE_URLS
    ap = argparse.ArgumentParser(description="Sunday Crumb menu board server")
    ap.add_argument("--set-pin", metavar="PIN", help="require this PIN for price, item and settings changes (saves and exits)")
    ap.add_argument("--clear-pin", action="store_true", help="turn the PIN off (saves and exits)")
    ap.add_argument("--port", type=int, help="port to use (saved), default 8080")
    ap.add_argument("--no-qr", action="store_true", help="don't draw the QR code")
    args = ap.parse_args()

    cfg = load_config()
    if args.set_pin is not None:
        pin = args.set_pin.strip()
        if not pin.isdigit() or not 4 <= len(pin) <= 8:
            sys.exit("The PIN should be 4 to 8 digits.")
        cfg["pin"] = pin
        save_config(cfg)
        say("PIN saved. Price, item and settings changes on the phone will ask for it.")
    if args.clear_pin:
        cfg["pin"] = ""
        save_config(cfg)
        say("PIN turned off. (Use --set-pin to turn it back on.)")
    if args.set_pin is not None or args.clear_pin:
        return
    if args.port:
        cfg["port"] = args.port
        save_config(cfg)
    PORT = int(os.environ.get("PORT") or cfg.get("port") or 8080)

    load()
    save()
    threading.Thread(target=daily_reset_loop, daemon=True).start()
    try:
        server = ThreadingHTTPServer(("0.0.0.0", PORT), Handler)
    except OSError:
        sys.exit("Port %d is busy. Is the menu board already running in another window?\n"
                 "Close it, or start with --port 8081." % PORT)
    server.daemon_threads = True
    PHONE_URLS = ["http://%s:%d/control" % (ip, PORT) for ip in lan_ips()]
    threading.Thread(target=NET.run, daemon=True).start()

    say("")
    say("  SUNDAY CRUMB MENU BOARD %s is running. Keep this window open." % VERSION)
    say("")
    say("  TV screen (open on this computer):  http://localhost:%d/tv" % PORT)
    say("  Phone controls (same Wi-Fi):        %s" % PHONE_URLS[0])
    for url in PHONE_URLS[1:]:
        say("    If that doesn't open, try:        %s" % url)
    say("")
    if not args.no_qr:
        say("  Scan with the phone's camera to open the controls:")
        say("")
        print_qr(PHONE_URLS[0])
        say("")
        say("  The TV also shows this QR code for 90 seconds after it starts.")
        say("")
    pin = current_pin()
    if not pin:
        say("  PIN: off. Anyone on this Wi-Fi can change the menu.")
    elif pin == DEFAULT_PIN:
        say("  PIN: ON, still the default %s. Change it from the phone (Settings > Security)." % DEFAULT_PIN)
    else:
        say("  PIN: ON (%s)." % ("every change" if pin_scope() == "all" else "prices, items and settings"))
    say("    Change it on the phone (Settings > Security), double-click set-pin.bat,")
    say("    or run: py server.py --set-pin 1234   (Linux: python3 server.py --set-pin 1234)")
    say("")
    say("  User guide: http://localhost:%d/guide" % PORT)
    say("")
    say("  Tips")
    say("   - Phone can't connect? It must be on the same Wi-Fi as this computer (not a guest")
    say("     network or cellular). On Windows, allow Python through the firewall and set this")
    say("     Wi-Fi network to Private in Settings > Network & internet.")
    say("   - On the phone, use Add to Home Screen so the controls open like an app.")
    say("   - Look, text size, screen fit, schedule and wording are under Settings on the phone.")
    say("   - Sold-out items come back automatically at midnight.")
    say("   - The menu is saved in data/menu.json. Copy that file to back it up.")
    say("")
    say("  Press Ctrl+C to stop.")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass


if __name__ == "__main__":
    main()
