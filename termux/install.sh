#!/data/data/com.termux/files/usr/bin/bash
set -euo pipefail

pkg update -y
pkg install -y python git

APP_DIR="$HOME/sosint-helper"
if [ -d "$APP_DIR/.git" ]; then
    git -C "$APP_DIR" pull --ff-only
elif [ -e "$APP_DIR" ]; then
    echo "Directory $APP_DIR already exists but is not a Git checkout." >&2
    exit 1
else
    git clone --branch mobile https://github.com/sevakaka/sosint-helper.git "$APP_DIR"
fi

cd "$APP_DIR"
printf '\nSosint Helper Mobile installed.\n'
printf 'Start with: bash termux/start.sh\n'
