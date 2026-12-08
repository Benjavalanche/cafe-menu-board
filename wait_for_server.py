#!/usr/bin/env python3
"""Wait up to 60 seconds for the menu server, so the TV browser never opens to an error page."""
import json
import os
import sys
import time
import urllib.request

port = 8080
try:
    with open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "data", "config.json"), encoding="utf-8") as f:
        port = int(json.load(f).get("port") or 8080)
except (OSError, ValueError):
    pass

for _ in range(60):
    try:
        urllib.request.urlopen("http://localhost:%d/tv" % port, timeout=2).read()
        sys.exit(0)
    except Exception:
        time.sleep(1)
sys.exit(0)  # start the browser anyway; the page keeps retrying on its own
