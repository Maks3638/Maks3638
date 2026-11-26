"""Перевірка: чи вільний юз у Telegram і чи він не на аукціоні Fragment."""
import asyncio
import re

import aiohttp
from telethon import TelegramClient, errors, functions

FRAGMENT_STATUS_RE = re.compile(r"tm-section-header-status\s+tm-status-(\w+)")


class Checker:
    def __init__(self, api_id: int, api_hash: str, delay: float = 3.0):
        # Сесія user-акаунта: бот через Bot API не вміє перевіряти юзи людей
        self.client = TelegramClient("hunter", api_id, api_hash)
        self.delay = delay
        self._lock = asyncio.Lock()
        self._http: aiohttp.ClientSession | None = None

    async def start(self):
        await self.client.start()  # перший запуск спитає номер і код у консолі
        self._http = aiohttp.ClientSession(headers={"User-Agent": "Mozilla/5.0"})

    async def stop(self):
        await self.client.disconnect()
        if self._http:
            await self._http.close()

    async def telegram_status(self, name: str) -> str:
        """free | taken | invalid  (послідовно + пауза, щоб не ловити FloodWait)."""
        async with self._lock:
            while True:
                try:
                    ok = await self.client(functions.account.CheckUsernameRequest(name))
                    await asyncio.sleep(self.delay)
                    return "free" if ok else "taken"
                except errors.FloodWaitError as e:
                    await asyncio.sleep(e.seconds + 1)
                except errors.UsernameInvalidError:
                    return "invalid"
                except errors.UsernameOccupiedError:
                    return "taken"
                except errors.UsernamePurchaseAvailableError:
                    return "fragment"  # продається на Fragment

    async def fragment_status(self, name: str) -> str:
        """avail (можна купити/ставка) | taken (продано) | unavail | unknown."""
        try:
            async with self._http.get(
                f"https://fragment.com/username/{name}",
                timeout=aiohttp.ClientTimeout(total=10),
                allow_redirects=True,
            ) as r:
                html = await r.text()
            m = FRAGMENT_STATUS_RE.search(html)
            return m.group(1) if m else "unknown"
        except Exception:
            return "unknown"

    async def check(self, name: str) -> dict:
        tg = await self.telegram_status(name)
        frag = await self.fragment_status(name) if tg != "free" else "-"
        return {"name": name, "telegram": tg, "fragment": frag}
