# Termux Edition

Install Termux from a trusted source such as F-Droid or the official Termux GitHub releases. Avoid outdated Play Store builds.

Run:

```bash
pkg install -y git
git clone --branch mobile https://github.com/sevakaka/sosint-helper.git
cd sosint-helper
bash termux/install.sh
bash termux/start.sh
```

The CLI uses Python standard-library networking and the shared mobile search core. It does not require a Telegram bot token.
