# Sosint Helper Mobile

Android GUI application built with Kivy. The shared search core uses Python's standard library.

## Build APK on Linux

Use a supported Linux build environment (Ubuntu is the most predictable choice; building directly on Android/Termux is not supported by the standard Buildozer workflow).

Install system packages and Buildozer following the current official Buildozer documentation:
https://buildozer.readthedocs.io/

From this directory:

```bash
python -m venv .venv
source .venv/bin/activate
pip install --upgrade pip buildozer
buildozer android debug
```

The debug APK is produced under `bin/`. The first build downloads Android SDK/NDK components and can take a while.

## Permissions

Only Android INTERNET permission is requested.

## Notes

- Search results come from DuckDuckGo's public HTML endpoint; availability and markup can change.
- No account login, private Telegram access, data leaks, or hidden personal-data lookup is implemented.
- Review results manually; a matching username is not proof of identity.
