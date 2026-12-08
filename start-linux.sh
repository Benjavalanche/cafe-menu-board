#!/bin/sh
# Start the menu board server (Linux, Raspberry Pi, other SBCs, macOS).
# PIN: python3 server.py --set-pin 1234   (or --clear-pin)
cd "$(dirname "$0")"
exec python3 server.py "$@"
