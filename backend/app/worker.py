import asyncio
import logging

from .main import engine
from .jobs import run_once
from .config import get_settings


async def main():
    interval = get_settings().worker_poll_interval_seconds
    try:
        while True:
            try:
                busy = await run_once()
            except Exception:
                logging.exception("Worker iteration failed")
                busy = False
            if not busy:
                await asyncio.sleep(interval)
    finally:
        await engine.dispose()


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        pass
