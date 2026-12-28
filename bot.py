from __future__ import annotations

import asyncio
import logging
import os

from aiogram import Bot, Dispatcher, F
from aiogram.filters import Command, CommandStart
from aiogram.types import Message
from dotenv import load_dotenv

from sosint_helper.search import search_public_web

load_dotenv()
TOKEN = os.getenv("BOT_TOKEN", "").strip()
MAX_RESULTS = max(1, min(int(os.getenv("MAX_RESULTS", "5")), 10))

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
dp = Dispatcher()


@dp.message(CommandStart())
async def start(message: Message) -> None:
    await message.answer(
        "Sosint Helper — поиск по открытым источникам.\n"
        "Команды: /username <handle>, /search <запрос>, "
        "/channel <public_channel>, /help.\n\n"
        "Используйте только законно доступные публичные данные."
    )


@dp.message(Command("help"))
async def help_command(message: Message) -> None:
    await message.answer(
        "/username <handle> — поиск публичных упоминаний handle в вебе\n"
        "/search <запрос> — поиск по открытым веб-страницам\n"
        "/channel <public_channel> — метаданные публичного Telegram-канала"
    )


async def run_search(message: Message, query: str) -> None:
    if not query.strip():
        await message.answer("Укажите запрос после команды.")
        return
    status = await message.answer("Ищу публичные страницы…")
    try:
        results = await search_public_web(query, MAX_RESULTS)
    except Exception:
        logging.exception("Public web search failed")
        await status.edit_text("Не удалось выполнить поиск. Попробуйте позже.")
        return
    if not results:
        await status.edit_text("В открытой выдаче результатов не найдено.")
        return
    lines = [f"Результаты по запросу: {query}", ""]
    for index, item in enumerate(results, 1):
        lines.append(f"{index}. {item['title']}\n{item['url']}")
        if item["snippet"]:
            lines.append(item["snippet"])
        lines.append("")
    text = "\n".join(lines)
    await status.edit_text(text[:4000], disable_web_page_preview=True)


@dp.message(Command("search"))
async def search_command(message: Message) -> None:
    query = (message.text or "").partition(" ")[2].strip()
    await run_search(message, query)


@dp.message(Command("username"))
async def username_command(message: Message) -> None:
    handle = (message.text or "").partition(" ")[2].strip().lstrip("@")
    if not handle or any(ch.isspace() for ch in handle):
        await message.answer("Формат: /username username")
        return
    await run_search(message, f'"{handle}"')


@dp.message(Command("channel"))
async def channel_command(message: Message, bot: Bot) -> None:
    channel = (message.text or "").partition(" ")[2].strip()
    if not channel:
        await message.answer("Формат: /channel public_channel")
        return
    try:
        chat = await bot.get_chat(channel if channel.startswith("@") else f"@{channel}")
        title = getattr(chat, "title", None) or "Без названия"
        username = getattr(chat, "username", None) or "не указан"
        description = getattr(chat, "description", None) or "не указано"
        members = getattr(chat, "members_count", None)
        await message.answer(
            f"Публичный канал: {title}\n"
            f"Username: @{username}\n"
            f"Описание: {description}\n"
            f"Количество участников: {members if members is not None else 'недоступно'}"
        )
    except Exception:
        await message.answer(
            "Не удалось получить сведения. Бот должен иметь доступ к публичному "
            "каналу; некоторые поля Telegram не предоставляет."
        )


async def main() -> None:
    if not TOKEN or TOKEN == "put_your_telegram_bot_token_here":
        raise SystemExit("Set BOT_TOKEN in .env before starting.")
    bot = Bot(TOKEN)
    await dp.start_polling(bot)


if __name__ == "__main__":
    asyncio.run(main())
