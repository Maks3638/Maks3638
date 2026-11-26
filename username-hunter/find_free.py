"""Перевіряє всі імена з candidates.md через твій акаунт і пише ТІЛЬКИ ті, що реально можна зайняти.

Запуск:  python find_free.py
Потрібні API_ID і API_HASH у .env (з my.telegram.org). Номер і код вводиш сам у консолі.
Результат: free.txt (оновлюється після кожної знахідки, тож можна зупинити будь-коли).
"""
import asyncio
import os
import re

from dotenv import load_dotenv
from telethon import TelegramClient, errors, functions

load_dotenv()
DELAY = float(os.getenv("CHECK_DELAY", 3))


def load_names(path="candidates.md"):
    return re.findall(r"@([a-z0-9_]{5,32})", open(path, encoding="utf-8").read())


async def main():
    names = load_names()
    client = TelegramClient("hunter", int(os.environ["API_ID"]), os.environ["API_HASH"])
    await client.start()
    free = []
    print(f"Перевіряю {len(names)} імен, ~{len(names) * DELAY / 60:.0f} хв…")
    for i, name in enumerate(names, 1):
        while True:
            try:
                ok = await client(functions.account.CheckUsernameRequest(name))
                break
            except errors.FloodWaitError as e:
                print(f"  FloodWait {e.seconds}s — чекаю")
                await asyncio.sleep(e.seconds + 1)
            except (errors.UsernameInvalidError, errors.UsernameOccupiedError,
                    errors.UsernamePurchaseAvailableError):
                ok = False
                break
        if ok:
            free.append(name)
            print(f"🟢 [{i}/{len(names)}] @{name} — ВІЛЬНИЙ")
            with open("free.txt", "w", encoding="utf-8") as f:
                f.write("\n".join("@" + n for n in free) + "\n")
        elif i % 25 == 0:
            print(f"   [{i}/{len(names)}] перевірено, вільних: {len(free)}")
        await asyncio.sleep(DELAY)
    print(f"\nГотово. Вільних: {len(free)} → free.txt")
    await client.disconnect()


if __name__ == "__main__":
    asyncio.run(main())
