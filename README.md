# Sosint Helper Mobile

Termux-first public-source OSINT toolkit. The mobile CLI focuses on useful search workflows before GUI work.

## Features (1.1)

- `username <handle>`: searches indexed public profile pages across GitHub, Reddit, Instagram, TikTok, X, YouTube, Twitch and Telegram.
- `telegram <query>`: searches public, indexed `t.me` pages.
- `web <query>`: general public web search.
- `mentions <phrase>`: exact-phrase public web search.
- `export [file.json]`: exports the latest search as a JSON report.
- A bare query still runs a general web search.

## Install / update in Termux

From the repository directory:

```bash
git pull --ff-only
bash termux/start.sh
```

If dependencies are missing, the current Termux edition uses Python standard-library modules only.

## Examples

```text
username sevakaka
telegram linux news
web EndeavourOS Android tools
mentions "Sosint Helper"
export report.json
```

## Scope and limitations

This tool searches publicly indexed pages. It does not log into accounts, access private groups, bypass privacy settings, query leaked databases, or retrieve passwords/private contact records. Search results are leads, not identity verification. A matching handle does not prove two profiles belong to the same person. Search engine availability and indexing vary.
