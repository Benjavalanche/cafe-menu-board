#!/usr/bin/env python3
"""Menu board Wi-Fi helper (runs as root through a narrow sudo rule).

Installed by linux/install.sh as /usr/local/sbin/menu-board-netctl. Uses NetworkManager (nmcli).
Every command prints one line of JSON.

  status                       -> connection state
  scan                         -> nearby networks
  hotspot-start SSID PASSWORD  -> start the setup network
  hotspot-stop                 -> stop it
  connect SSID                 -> join a network (password read from stdin, may be empty)
  reconnect                    -> stop the setup network and let saved networks reconnect
"""
import json
import re
import subprocess
import sys
import time

HOTSPOT = "menuboard-setup"
SAFE_SSID = re.compile(r"^[A-Za-z0-9-]{1,32}$")
SAFE_PASS = re.compile(r"^[A-Za-z0-9]{8,63}$")


def out(obj):
    print(json.dumps(obj))
    sys.exit(0)


def nm(*args, timeout=60, stdin=None):
    try:
        r = subprocess.run(["nmcli"] + list(args), capture_output=True, text=True, timeout=timeout, input=stdin)
        return r.returncode, r.stdout, r.stderr.strip()
    except FileNotFoundError:
        out({"ok": False, "error": "NetworkManager (nmcli) is not installed"})
    except subprocess.TimeoutExpired:
        return 1, "", "Timed out"


def fields(line):
    """Split nmcli terse output, which escapes ':' as '\\:'."""
    parts = re.split(r"(?<!\\):", line)
    return [p.replace("\\:", ":").replace("\\\\", "\\") for p in parts]


def wifi_device():
    _, text, _ = nm("-t", "-f", "DEVICE,TYPE", "device")
    for line in text.splitlines():
        f = fields(line)
        if len(f) >= 2 and f[1] == "wifi":
            return f[0]
    return None


def status():
    _, text, _ = nm("-t", "-f", "DEVICE,TYPE,STATE,CONNECTION", "device")
    res = {"ok": True, "connected": False, "hotspot": False, "ethernet": False, "ssid": None,
           "wifiDevice": wifi_device(), "saved": 0}
    for line in text.splitlines():
        f = fields(line)
        if len(f) < 4:
            continue
        dev, typ, st, con = f[:4]
        if not st.startswith("connected"):
            continue
        if con == HOTSPOT:
            res["hotspot"] = True
        elif typ == "ethernet":
            res["connected"] = True
            res["ethernet"] = True
        elif typ == "wifi":
            res["connected"] = True
    if res["connected"] and not res["ethernet"]:
        _, text, _ = nm("-t", "-f", "ACTIVE,SSID", "device", "wifi", "list", "--rescan", "no")
        for line in text.splitlines():
            f = fields(line)
            if len(f) >= 2 and f[0] == "yes":
                res["ssid"] = f[1]
    _, text, _ = nm("-t", "-f", "NAME,TYPE", "connection", "show")
    for line in text.splitlines():
        f = fields(line)
        if len(f) >= 2 and f[1] in ("802-11-wireless", "wifi") and f[0] != HOTSPOT:
            res["saved"] += 1
    return res


def scan():
    nm("device", "wifi", "rescan", timeout=20)
    time.sleep(3)
    _, text, _ = nm("-t", "-f", "SSID,SIGNAL,SECURITY", "device", "wifi", "list", "--rescan", "no")
    best = {}
    for line in text.splitlines():
        f = fields(line)
        if len(f) < 3 or not f[0]:
            continue
        ssid, signal, sec = f[0], int(f[1] or 0), f[2]
        if ssid not in best or signal > best[ssid]["signal"]:
            best[ssid] = {"ssid": ssid, "signal": signal, "secure": bool(sec and sec != "--")}
    nets = sorted(best.values(), key=lambda n: -n["signal"])[:30]
    return {"ok": True, "networks": nets}


def hotspot_start(ssid, password):
    if not SAFE_SSID.match(ssid) or not SAFE_PASS.match(password):
        return {"ok": False, "error": "Bad setup network name or password"}
    dev = wifi_device()
    if not dev:
        return {"ok": False, "error": "No Wi-Fi adapter found"}
    nm("connection", "delete", HOTSPOT, timeout=20)
    rc, _, err = nm("connection", "add", "type", "wifi", "ifname", dev, "con-name", HOTSPOT,
                    "autoconnect", "no", "ssid", ssid, "mode", "ap",
                    "802-11-wireless.band", "bg",
                    "ipv4.method", "shared", "ipv4.addresses", "10.42.0.1/24",
                    "ipv6.method", "disabled",
                    "wifi-sec.key-mgmt", "wpa-psk", "wifi-sec.psk", password)
    if rc != 0:
        return {"ok": False, "error": err or "Couldn't create the setup network"}
    rc, _, err = nm("connection", "up", HOTSPOT, timeout=45)
    if rc != 0:
        return {"ok": False, "error": err or "This Wi-Fi adapter couldn't start a setup network"}
    return {"ok": True}


def hotspot_stop():
    nm("connection", "down", HOTSPOT, timeout=20)
    return {"ok": True}


def connect(ssid, password):
    if not ssid or len(ssid) > 32 or "\n" in ssid:
        return {"ok": False, "error": "Bad network name"}
    dev = wifi_device()
    if not dev:
        return {"ok": False, "error": "No Wi-Fi adapter found"}
    _, text, _ = nm("-t", "-f", "NAME", "connection", "show")
    existed = ssid in [fields(l)[0] for l in text.splitlines()]
    hotspot_stop()
    time.sleep(2)
    nm("device", "wifi", "rescan", timeout=20)
    time.sleep(4)
    args = ["--wait", "45", "device", "wifi", "connect", ssid, "ifname", dev]
    if password:
        args += ["password", password]
    rc, _, err = nm(*args, timeout=60)
    if rc != 0:
        # Don't keep a profile with a wrong password around.
        if not existed:
            nm("connection", "delete", "id", ssid, timeout=20)
        msg = "Wrong password?" if "secrets" in err.lower() or "password" in err.lower() else (err or "Couldn't connect")
        return {"ok": False, "error": msg}
    return {"ok": True}


def reconnect():
    hotspot_stop()
    for _ in range(15):
        time.sleep(3)
        if status()["connected"]:
            return {"ok": True}
    return {"ok": False, "error": "Saved networks didn't connect"}


def main():
    cmd = sys.argv[1] if len(sys.argv) > 1 else ""
    if cmd == "status":
        out(status())
    if cmd == "scan":
        out(scan())
    if cmd == "hotspot-start" and len(sys.argv) == 4:
        out(hotspot_start(sys.argv[2], sys.argv[3]))
    if cmd == "hotspot-stop":
        out(hotspot_stop())
    if cmd == "connect" and len(sys.argv) == 3:
        out(connect(sys.argv[2], sys.stdin.read(200).strip()))
    if cmd == "reconnect":
        out(reconnect())
    out({"ok": False, "error": "Unknown command"})


if __name__ == "__main__":
    main()
