"""Telegram-бот для полювання на вільні "дорогі" юзернейми."""
import asyncio
import os

from aiogram import Bot, Dispatcher, F
from aiogram.filters import Command, CommandObject
from aiogram.types import Message
from dotenv import load_dotenv

from checker import Checker
from generator import generate, is_valid, load_words, score
from storage import Storage

load_dotenv()
OWNER_ID = int(os.environ["OWNER_ID"])

bot = Bot(os.environ["BOT_TOKEN"])
dp = Dispatcher()
dp.message.filter(F.from_user.id == OWNER_ID)  # бот відповідає лише власнику

checker = Checker(int(os.environ["API_ID"]), os.environ["API_HASH"], float(os.getenv("CHECK_DELAY", 3)))
store = Storage()
hunt_task: asyncio.Task | None = None

ICON = {"free": "🟢 вільний", "taken": "🔴 зайнятий", "fragment": "💎 на Fragment", "invalid": "⚪ невалідний"}
MODES = "five | six | pattern | words | mix"


def fmt(r: dict, sc: int) -> str:
    line = f"@{r['name']} — {ICON.get(r['telegram'], r['telegram'])} · ⭐{sc}"
    if r["fragment"] not in ("-", "unknown"):
        line += f" · fragment: {r['fragment']}"
    return line


@dp.message(Command("start", "help"))
async def help_(m: Message):
    await m.answer(
        "🔎 Username Hunter\n\n"
        "/check name1 name2 … — перевірити свої варіанти\n"
        f"/hunt [режим] [к-сть] — авто-пошук ({MODES}), напр. /hunt five 50\n"
        "/stop — зупинити пошук\n"
        "/top — найкращі вільні знахідки\n"
        "/stats — статистика\n\n"
        "⭐ — оцінка цінності 0–100 (довжина, слово, вимовність, симетрія)."
    )


@dp.message(Command("check"))
async def check_(m: Message, command: CommandObject):
    names = [n.lstrip("@").lower() for n in (command.args or "").split()]
    if not names:
        return await m.answer("Приклад: /check zolan nova_x cryptoking")
    words = load_words()
    out = []
    for n in names[:30]:
        if not is_valid(n):
            out.append(f"@{n} — ⚪ не підходить під правила Telegram")
            continue
        r = await checker.check(n)
        sc = score(n, words)
        store.save(r, sc)
        out.append(fmt(r, sc))
    await m.answer("\n".join(out))


async def hunt(m: Message, mode: str, count: int):
    words = load_words()
    found = 0
    checked = 0
    for name in generate(mode, count * 2, words):
        if checked >= count:
            break
        if store.seen(name):
            continue
        r = await checker.check(name)
        sc = score(name, words)
        store.save(r, sc)
        checked += 1
        if r["telegram"] == "free" and sc >= 70:
            found += 1
            await m.answer("🔥 " + fmt(r, sc))
    await m.answer(f"✅ Готово: перевірено {checked}, крутих вільних: {found}. /top — список")


@dp.message(Command("hunt"))
async def hunt_(m: Message, command: CommandObject):
    global hunt_task
    if hunt_task and not hunt_task.done():
        return await m.answer("Пошук уже йде. /stop щоб зупинити.")
    args = (command.args or "").split()
    mode = args[0] if args and args[0] in MODES.split(" | ") else "mix"
    count = int(args[1]) if len(args) > 1 and args[1].isdigit() else 30
    count = min(count, 500)
    await m.answer(f"🚀 Шукаю: режим {mode}, {count} перевірок (~{count * checker.delay / 60:.0f} хв)")
    hunt_task = asyncio.create_task(hunt(m, mode, count))


@dp.message(Command("stop"))
async def stop_(m: Message):
    if hunt_task and not hunt_task.done():
        hunt_task.cancel()
        return await m.answer("⏹ Зупинено.")
    await m.answer("Нічого не запущено.")


@dp.message(Command("top"))
async def top_(m: Message):
    rows = store.top_free(25)
    if not rows:
        return await m.answer("Поки порожньо. Запусти /hunt")
    await m.answer("🏆 Найкращі вільні:\n" + "\n".join(f"⭐{s}  @{n}" for n, s in rows))


@dp.message(Command("stats"))
async def stats_(m: Message):
    s = store.stats()
    await m.answer("\n".join(f"{ICON.get(k, k)}: {v}" for k, v in s.items()) or "Порожньо")


async def main():
    await checker.start()
    try:
        await dp.start_polling(bot)
    finally:
        await checker.stop()


if __name__ == "__main__":
    asyncio.run(main())
