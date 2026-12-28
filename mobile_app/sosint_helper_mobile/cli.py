"""Interactive Termux CLI for public-source OSINT workflows."""
from __future__ import annotations

import json
import shlex
from pathlib import Path

from .engine import (
    search_public_web,
    search_username,
    search_telegram_public,
    search_mentions,
    build_report,
)

LAST_REPORT: dict | None = None


def _show(kind: str, query: str, results: list[dict[str, str]]) -> None:
    global LAST_REPORT
    LAST_REPORT = build_report(kind, query, results)
    print(f"\nНайдено результатов: {len(results)}")
    if not results:
        print("Ничего не найдено. Попробуй изменить запрос.\n")
        return
    for i, item in enumerate(results, 1):
        print(f"\n{i}. {item['title']}\n   {item['url']}")
        if item.get("snippet"):
            print(f"   {item['snippet']}")
    print("\nПроверяй источники вручную: совпадения не доказывают, что аккаунты принадлежат одному человеку.\n")


def _help() -> None:
    print("""
Команды:
  username <ник>       Поиск публичных профилей и упоминаний на платформах
  telegram <запрос>    Поиск публично индексируемых страниц t.me
  web <запрос>         Поиск по открытым веб-страницам
  mentions <фраза>     Поиск точных публичных упоминаний
  export [имя.json]    Сохранить последний отчёт в JSON
  help                 Показать справку
  exit                 Выход

Примеры:
  username sevakaka
  telegram linux news
  web EndeavourOS Android tools
  mentions "Sosint Helper"
""")


def main() -> None:
    print("Sosint Helper Mobile 1.1 — Public OSINT")
    print("Введи help для списка команд.\n")
    while True:
        try:
            raw = input("sosint> ").strip()
        except (EOFError, KeyboardInterrupt):
            print("\nВыход.")
            return
        if not raw:
            continue
        if raw.lower() in {"exit", "quit", "выход"}:
            return
        try:
            parts = shlex.split(raw)
            command = parts[0].lower()
            query = " ".join(parts[1:]).strip()
            if command in {"help", "?"}:
                _help()
            elif command == "export":
                if LAST_REPORT is None:
                    print("Сначала выполни поиск.\n")
                    continue
                filename = query or "sosint-report.json"
                if not filename.lower().endswith(".json"):
                    filename += ".json"
                path = Path(filename).expanduser()
                path.write_text(json.dumps(LAST_REPORT, ensure_ascii=False, indent=2), encoding="utf-8")
                print(f"Отчёт сохранён: {path.resolve()}\n")
            elif command in {"username", "user"}:
                _show("username", query, search_username(query))
            elif command in {"telegram", "tg", "channel"}:
                _show("telegram", query, search_telegram_public(query))
            elif command in {"web", "search"}:
                _show("web", query, search_public_web(query, 15))
            elif command in {"mentions", "mention"}:
                _show("mentions", query, search_mentions(query))
            else:
                # Keep the simple old behavior: a bare phrase is a web search.
                _show("web", raw, search_public_web(raw, 10))
        except Exception as exc:
            print(f"Ошибка: {exc}\n")


if __name__ == "__main__":
    main()
