# Sosint Helper Mobile 1.0

Mobile edition of Sosint Helper, developed on the separate `mobile` branch.

## Termux

```bash
pkg install -y git
git clone --branch mobile https://github.com/sevakaka/sosint-helper.git
cd sosint-helper
bash termux/install.sh
bash termux/start.sh
```

## Android APK

The Kivy application and Buildozer configuration are in `mobile_app/`. See [mobile_app/README.md](mobile_app/README.md) for the Linux APK build instructions.

## Scope

The mobile edition searches public web pages only. It does not bypass logins or privacy controls and does not retrieve leaked credentials or private personal data.
