"""Termux command-line interface."""
from __future__ import annotations

from .search import search_public_web


def main() -> None:
    print("Sosint Helper Mobile — поиск по публичным источникам")
    print("Введите запрос или 'exit' для выхода.\n")
    while True:
        try:
            query = input("sosint> ").strip()
        except (EOFError, KeyboardInterrupt):
            print("\nВыход.")
            return
        if query.lower() in {"exit", "quit", "выход"}:
            return
        if not query:
            continue
        try:
            results = search_public_web(query)
            if not results:
                print("Результатов не найдено.\n")
                continue
            for i, item in enumerate(results, 1):
                print(f"\n{i}. {item['title']}\n{item['url']}")
                if item["snippet"]:
                    print(item["snippet"])
            print()
        except Exception as exc:
            print(f"Ошибка поиска: {exc}\n")


if __name__ == "__main__":
    main()
