"""Allow running the bot with ``python -m sosint_helper``."""
import asyncio
from bot import main

if __name__ == "__main__":
    asyncio.run(main())
