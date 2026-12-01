#!/usr/bin/env bash
# Start ohne AppImage (braucht Python 3 und PySide6).
cd "$(dirname "$0")" && exec python3 -m ac_content_manager_setup "$@"
