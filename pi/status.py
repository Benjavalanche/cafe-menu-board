#!/usr/bin/env python3
"""Print the menu board's status, the phone and TV addresses, and a QR code for the phone."""
import json
import os
import socket
import subprocess
import sys

APP_DIR = "/opt/menu-board"
sys.path.insert(0, APP_DIR)


def read_conf():
    conf = {}
    try:
        with open(os.path.join(APP_DIR, "pi", "kiosk.conf"), encoding="utf-8") as f:
            for line in f:
                if "=" in line:
                    k, v = line.strip().split("=", 1)
                    conf[k] = v
    except OSError:
        pass
    return conf


def port():
    try:
        with open(os.path.join(APP_DIR, "data", "config.json"), encoding="utf-8") as f:
            return int(json.load(f).get("port") or 8080)
    except (OSError, ValueError):
        return 8080


def main_ip():
    s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    try:
        s.connect(("10.255.255.255", 1))  # picks the main network; no packet is sent
        return s.getsockname()[0]
    except OSError:
        return "<this Pi>"
    finally:
        s.close()


def home_of(user):
    try:
        import pwd
        return pwd.getpwnam(user).pw_dir
    except (KeyError, ImportError):
        return "/home/" + user


conf = read_conf()
user = conf.get("RUN_USER", "pi")
kiosk_on = os.path.exists(os.path.join(home_of(user), ".config", "autostart", "menu-board-kiosk.desktop"))
server_on = subprocess.run(["systemctl", "is-active", "--quiet", "menu-board.service"]).returncode == 0
p = port()
ip = main_ip()
phone = "http://%s:%d/control" % (ip, p)

print("")
print("  SUNDAY CRUMB MENU BOARD")
if kiosk_on:
    mode = "KIOSK  - starts by itself at every boot (menu-kiosk off to turn off)"
elif server_on:
    mode = "MANUAL - running now, stops at reboot (menu-kiosk stop to stop now)"
else:
    mode = "OFF    - nothing running (menu-kiosk start = just now, menu-kiosk on = every boot)"
print("  Mode:    %s" % mode)
print("  Server:  %s" % ("running" if server_on else "stopped"))
print("  Phone:   %s" % phone)
print("  TV:      http://%s:%d/tv" % (ip, p))
print("  PIN:     2468 unless you changed it")
print("")
print("  Scan with a phone on the same Wi-Fi:")
try:
    import qr
    print(qr.to_terminal(qr.make(phone)))
except Exception as e:  # never let the QR code stop the status from showing
    print("  (Couldn't draw the QR code: %s)" % e)
if not server_on:
    print("  The server is stopped, so this code won't open until you run menu-kiosk start or menu-kiosk on.")
print("")
