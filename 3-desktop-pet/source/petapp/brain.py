"""Dr. Nibbles' local-only clipboard analysis and his stash of one-liners."""

from __future__ import annotations

import json
import random
import re
from dataclasses import dataclass

URL_RE = re.compile(
    r"^(https?://|www\.)\S+$|^[\w.-]+\.(com|org|net|io|dev|ai|ru|co|me|app|gg|tv|edu|gov)(/\S*)?$",
    re.IGNORECASE,
)
EMAIL_RE = re.compile(r"^[\w.+-]+@[\w-]+\.[\w.-]+$")
PATH_RE = re.compile(
    r"^([a-z]:\\|\\\\|/)[^\n]*$|.*\.(py|js|ts|json|txt|md|png|jpg|jpeg|gif|mp4|mp3|exe|dll|bat|ps1|csv|log|zip)$",
    re.IGNORECASE,
)
EMOJI_RE = re.compile(
    "^["
    "\U0001F300-\U0001FAFF"
    "\U00002600-\U000027BF"
    "\U0001F1E6-\U0001F1FF"
    "❤⭐️\\s"
    "]+$"
)
CODE_HINTS = (
    "def ",
    "class ",
    "function ",
    "import ",
    "#include",
    "console.log",
    "const ",
    "let ",
    "var ",
    "return ",
    "public ",
    "private ",
    "SELECT ",
    "</",
    "=>",
    "});",
    "();",
    "#!/",
    "print(",
    "range(",
    "while ",
    "elif ",
    "else:",
    "try:",
    "catch",
    "lambda ",
    "echo ",
    "func ",
)
MATH_RE = re.compile(r"^[\d\s+\-*/().,%^=]+$")


@dataclass
class Reaction:
    kind: str
    text: str
    snippet: str
    ttl: float = 5.4


QUIPS = {
    "url": [
        "A hyperlink! I clicked it with my mind. 404 on cuteness.",
        "Ooh, a link. My whiskers are tingling with bandwidth.",
        "URL detected. I rate it 10/10, would sniff again.",
        "A link! I followed it and ended up in the cheek pouch.",
    ],
    "email": [
        "An email address! I shall send them 10,000 sunflower seeds.",
        "An email! My paw-writing is illegible but enthusiastic.",
        "Electronic mail! Very fancy. I prefer paper. It crunches.",
    ],
    "number": [
        "Numbers! Let me carry the one... and the two... and the seed.",
        "I counted it twice. Still a number. Science!",
        "Mmm, digits. Crunchy.",
        "A number! My whiskers confirm it is definitely numeric.",
    ],
    "code": [
        "Code! I ran it in my head. It compiled, then caught fire.",
        "Ah, semicolons: the confetti of programming.",
        "I debugged your code. The bug was emotional support all along.",
        "Indentation detected. My nerd senses are tingling.",
    ],
    "json": [
        "JSON! I chewed on the curly braces. Crunchy.",
        "Curly braces detected. My cheek pouch is now valid JSON.",
        "I parsed it. My whiskers are 100% schema-compliant.",
    ],
    "long": [
        "That's a lot of words. I read every one. My glasses need a nap.",
        "Wall of text! Deploying emergency reading lamp.",
        "I stored this in my cheek pouch. It was a tight fit.",
        "So many words! I gave them a tiny round of applause.",
    ],
    "huge": [
        "This could fill my entire cheek pouch. Twice.",
        "A massive text! I'll need a bigger pair of glasses.",
        "My reading lamp just filed for overtime.",
    ],
    "single": [
        "One word! Bold. Minimalist. Very avant-garde.",
        "A single word? I shall treasure it in my cheek pouch.",
        "Short and sweet. Like a seed. I approve.",
    ],
    "question": [
        "A question! My PhD in Snackology says: probably yes.",
        "The answer is 42, unless it's about seeds.",
        "Hmm. I'll need to consult my whiskers. They say maybe.",
    ],
    "math": [
        "Math! My calculations say 42. They always say 42.",
        "Ooh, arithmetic. Let me count on my tiny pink toes.",
        "I solved it. The answer is seeds. It's always seeds.",
    ],
    "path": [
        "A file path! Follow it to the cheese at your own risk.",
        "Directory detected. I am not allowed near the recycle bin.",
        "A path! I shall mark it with tiny paw prints.",
    ],
    "hashtag": [
        "A hashtag! I'm trending in the cheek-pouch community.",
        "#NerdyHamster is my most popular look.",
    ],
    "emoji": [
        "Emoji! My glasses cannot decode this much emotion.",
        "So many little faces! I shall imitate all of them. :3",
    ],
    "cyrillic": [
        "Cyrillic! My translation chip says: probably snacks.",
        "Ah, mysterious letters. My glasses approve.",
    ],
    "seed": [
        "SEED?! Where? I don't see a seed. This is a scam.",
        "You said the S-word. I am listening very hard.",
        "Sunflower?! I am legally required to investigate.",
    ],
    "hamster": [
        "Someone said hamster?! Present. I am present.",
        "A hamster? Excellent taste. Very fluffy. Ten out of ten.",
    ],
    "generic": [
        "Fascinating! I'm filing this under 'Shiny Things'.",
        "Copied! I taste notes of paper and ambition.",
        "I have analyzed your text. Conclusion: very textual.",
        "Noted. Adding it to my pile of extremely important papers.",
        "My glasses say this is interesting. My whiskers agree.",
        "Text received! I shall study it over a cup of tea.",
    ],
}

IDLE_QUIPS = [
    "I'm not procrastinating. I'm compiling.",
    "The cursor moved. Suspicious.",
    "Fun fact: 87% of me is fluff. The rest is seeds.",
    "I've been guarding this taskbar for hours. It's still here.",
    "Do you have a moment to talk about sunflower seeds?",
    "Taskbars taste like pixels. Allegedly.",
    "I could really go for a seed right now.",
    "I'm doing research. The research is a nap.",
    "I wonder what's on the other side of the Start button.",
    "My glasses are clean. My thoughts are not.",
]

POKE_QUIPS = [
    "Eep! That tickles.",
    "Please do not unplug the hamster.",
    "Ow! My research!",
    "Hands off the fluff, please.",
    "That was my thinking ear!",
    "I was in the middle of a very important nap.",
]

WAKE_QUIPS = [
    "Mrrp... I was debugging my dreams.",
    "I'm awake! I was awake the whole time. Obviously.",
    "Five more minutes. I was dreaming about a giant seed.",
    "Report! Nothing happened while I slept. Probably.",
]

LAND_QUIPS = [
    "Gravity: 1, Hamster: 0.",
    "Oof. I meant to do that.",
    "My whiskers have filed a complaint.",
    "Ten out of ten landing. Please ignore the dust.",
]

EAT_QUIPS = [
    "Sunflower seed: the other white meat.",
    "Seed acquired. Research continues.",
    "Delicious. Nutritious. Slightly crunchy.",
    "My cheek pouch thanks you for your service.",
]

INTRO = (
    "Dr. Nibbles, PhD in Snackology, reporting for desktop duty! "
    "Copy some text and I'll analyze it. For science!"
)


def pick(items: list[str]) -> str:
    return random.choice(items)


def snippet_for(text: str, kind: str) -> str:
    clean = re.sub(r"\s+", " ", text).strip()
    if kind == "url":
        clean = re.sub(r"^https?://", "", clean, flags=re.IGNORECASE)
        clean = re.sub(r"^www\.", "", clean, flags=re.IGNORECASE).rstrip("/")
        limit = 54
    elif kind == "code":
        lines = [line.strip() for line in text.splitlines() if line.strip()]
        clean = lines[0] if lines else clean
        limit = 54
    elif kind == "huge":
        limit = 48
    else:
        limit = 58
    if len(clean) > limit:
        clean = clean[: limit - 1].rstrip() + "…"
    if kind == "huge":
        clean = f"{clean}  ·  {len(text):,} chars"
    return clean


def classify(raw: str) -> Reaction | None:
    text = raw.strip()
    if not text:
        return None
    lower = text.lower()
    kind = "generic"

    if len(text) > 1500:
        kind = "huge"
    elif URL_RE.match(text):
        kind = "url"
    elif EMAIL_RE.match(text):
        kind = "email"
    elif text.startswith("#") and " " not in text:
        kind = "hashtag"
    elif EMOJI_RE.match(text) and len(text) <= 24:
        kind = "emoji"
    elif PATH_RE.match(text) and "\n" not in text:
        kind = "path"
    elif text.startswith(("{", "[")) and len(text) < 20000:
        try:
            json.loads(text)
            kind = "json"
        except (ValueError, TypeError):
            if _looks_like_code(text):
                kind = "code"
    elif _looks_like_code(text):
        kind = "code"
    elif len(text) <= 40 and re.fullmatch(r"[-+]?[\d,.\s]+%?", text) and any(c.isdigit() for c in text):
        kind = "number"
    elif len(text) <= 40 and MATH_RE.match(text) and any(op in text for op in "+-*/^") and any(
        c.isdigit() for c in text
    ):
        kind = "math"
    elif "seed" in lower or "sunflower" in lower:
        kind = "seed"
    elif "hamster" in lower or "хомяк" in lower:
        kind = "hamster"
    elif len(text.split()) == 1 and len(text) <= 32:
        kind = "single"
    elif text.endswith("?") and len(text) < 500:
        kind = "question"
    elif len(text) > 240:
        kind = "long"

    if kind == "generic" and re.search(r"[Ѐ-ӿ]", text):
        kind = "cyrillic"

    return Reaction(kind=kind, text=pick(QUIPS[kind]), snippet=snippet_for(text, kind))


def _looks_like_code(text: str) -> bool:
    if len(text) > 6000:
        return False
    lower = text.lower()
    hits = sum(1 for hint in CODE_HINTS if hint.lower() in lower)
    braces = text.count("{") + text.count("}") + text.count(";")
    lines = [line for line in text.splitlines() if line.strip()]
    indented = any(line.startswith((" ", "\t")) for line in lines)
    if hits >= 2:
        return True
    if hits >= 1 and (braces >= 2 or indented or any(ch in text for ch in "();")):
        return True
    if hits >= 1 and ("\n" in text and any(ch in text for ch in "(){};=")):
        return True
    if braces >= 4 and ("\n" in text) and (indented or "=" in text):
        return True
    if "\n" in text and indented and any(ch in text for ch in "{}[];=:()"):
        return True
    return False
