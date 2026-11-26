"""Генерація кандидатів у юзернейми та оцінка їхньої "цінності"."""
import random
import re
from pathlib import Path

VOWELS = "aeiou"
CONSONANTS = "bcdfghjklmnprstvz"          # без q, w, x, y — гірше читаються
PREMIUM_LETTERS = set("aeiouxzkv")        # візуально/фонетично "дорогі" літери
BAD_BIGRAMS = {"jj", "vv", "kq", "qz", "zx", "xz", "jq", "fq"}

USERNAME_RE = re.compile(r"^[a-z][a-z0-9_]{3,31}$")

SUFFIXES = ["", "x", "z", "io", "ai", "hq", "pro", "app", "bot"]
PREFIXES = ["", "get", "the", "my", "go"]


def is_valid(name: str) -> bool:
    """Правила Telegram: 5–32 символи, a-z0-9_, з літери, без '_' в кінці і '__'."""
    return (
        bool(USERNAME_RE.match(name))
        and len(name) >= 5
        and not name.endswith("_")
        and "__" not in name
    )


def load_words(path: str = "words.txt") -> list[str]:
    p = Path(path)
    if not p.exists():
        return []
    return [
        w.strip().lower()
        for w in p.read_text(encoding="utf-8").splitlines()
        if w.strip() and not w.startswith("#")
    ]


def pronounceable(length: int = 5) -> str:
    """Патерн CVCVC / VCVCV — легко вимовляється (типу 'zolan', 'kivor')."""
    start_consonant = random.random() < 0.8
    out = []
    for i in range(length):
        use_cons = (i % 2 == 0) == start_consonant
        out.append(random.choice(CONSONANTS if use_cons else VOWELS))
    return "".join(out)


def patterned(length: int = 5) -> str:
    """Симетричні/повторювані: 'abbba', 'kokok', 'zazaz', 'mmmmx'."""
    a, b = random.choice(CONSONANTS), random.choice(VOWELS)
    variants = [
        (a + b) * (length // 2 + 1),                  # zazaz
        a + b * (length - 2) + a,                     # zaaaz
        a * (length - 1) + b,                         # zzzza
    ]
    return random.choice(variants)[:length]


def word_combos(words: list[str]) -> list[str]:
    out = []
    for w in words:
        for s in SUFFIXES:
            out.append(w + s)
        for p in PREFIXES[1:]:
            out.append(p + w)
    return out


def generate(mode: str, count: int, words: list[str] | None = None) -> list[str]:
    words = words if words is not None else load_words()
    pool: set[str] = set()

    if mode == "words":
        candidates = word_combos(words)
        random.shuffle(candidates)
        pool.update(candidates)
    else:
        tries = 0
        while len(pool) < count * 3 and tries < count * 50:
            tries += 1
            if mode == "five":
                pool.add(pronounceable(5))
            elif mode == "pattern":
                pool.add(patterned(random.choice([5, 6])))
            elif mode == "six":
                pool.add(pronounceable(6))
            else:  # mix
                pool.add(random.choice([pronounceable(5), pronounceable(6), patterned(5)]))
        if mode == "mix":
            pool.update(random.sample(word_combos(words), min(count, len(words))))

    valid = [n for n in pool if is_valid(n)]
    valid.sort(key=lambda n: score(n, words), reverse=True)
    return valid[:count]


def score(name: str, words: list[str] | None = None) -> int:
    """Груба оцінка 0–100: коротше, словниковіше, читабельніше = дорожче."""
    words_set = set(words if words is not None else load_words())
    s = 50

    # довжина — головний фактор (4 і менше існують лише на Fragment)
    s += {5: 25, 6: 15, 7: 8, 8: 3}.get(len(name), -5 * (len(name) - 8))

    if name in words_set:
        s += 25                               # чисте слово
    elif any(name.startswith(w) or name.endswith(w) for w in words_set if len(w) >= 4):
        s += 8                                # містить слово

    if any(c.isdigit() for c in name):
        s -= 20
    if "_" in name:
        s -= 25

    # вимовність: чергування голосних і приголосних
    pattern = "".join("v" if c in VOWELS else "c" for c in name if c.isalpha())
    if "ccc" not in pattern and "vvv" not in pattern:
        s += 7
    if any(bg in name for bg in BAD_BIGRAMS):
        s -= 10

    # симетрія / повтори — колекційна фішка
    if name == name[::-1]:
        s += 10
    if len(set(name)) <= 2:
        s += 10

    s += sum(1 for c in name if c in PREMIUM_LETTERS)
    return max(0, min(100, s))
