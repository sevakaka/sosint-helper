#!/data/data/com.termux/files/usr/bin/bash
set -euo pipefail
APP_DIR="$HOME/sosint-helper"
cd "$APP_DIR"
export PYTHONPATH="$APP_DIR/mobile_app:$APP_DIR"
python -m sosint_helper_mobile.cli
