"""Generate the desktop-pet sprites with kie.ai (GPT Image 2.5 Flare).

Dev-only helper. The finished app never calls the network or reads the API key.

Usage:
    python tools/kie_art.py base
    python tools/kie_art.py poses
    python tools/kie_art.py credits
"""

from __future__ import annotations

import base64
import json
import pathlib
import sys
import time

import requests

ROOT = pathlib.Path(__file__).resolve().parent.parent
RAW = ROOT / "art" / "raw"
RAW.mkdir(parents=True, exist_ok=True)

BASE_URL = "https://api.kie.ai"
MODEL_T2I = "gpt-image-2-5-flare-text-to-image"
MODEL_I2I = "gpt-image-2-5-flare-image-to-image"

# Hard task budget. 1 credit = $0.005 according to kie.ai's pricing examples.
CREDIT_USD = 0.005
BUDGET_CREDITS = 200  # $1.00


def find_key() -> str:
    for d in (ROOT, *ROOT.parents):
        env = d / ".env"
        if env.exists():
            for line in env.read_text(encoding="utf-8").splitlines():
                if line.strip().startswith("KIE_API_KEY="):
                    return line.split("=", 1)[1].strip().strip("\"'")
    raise SystemExit("KIE_API_KEY not found in any .env")


KEY = find_key()
HEADERS = {"Authorization": f"Bearer {KEY}", "Content-Type": "application/json"}


def credits() -> float:
    r = requests.get(f"{BASE_URL}/api/v1/chat/credit", headers=HEADERS, timeout=30)
    r.raise_for_status()
    return float(r.json()["data"])


def create_task(model: str, payload: dict) -> str:
    body = {"model": model, "input": payload}
    for attempt in range(4):
        r = requests.post(f"{BASE_URL}/api/v1/jobs/createTask", headers=HEADERS, json=body, timeout=60)
        if r.status_code == 429:
            time.sleep(5)
            continue
        data = r.json()
        if data.get("code") != 200:
            raise RuntimeError(f"createTask failed: {data}")
        return data["data"]["taskId"]
    raise RuntimeError("rate limited repeatedly")


def wait_task(task_id: str, timeout_s: int = 420) -> dict:
    deadline = time.time() + timeout_s
    last = None
    while time.time() < deadline:
        r = requests.get(
            f"{BASE_URL}/api/v1/jobs/recordInfo",
            headers=HEADERS,
            params={"taskId": task_id},
            timeout=60,
        )
        r.raise_for_status()
        data = r.json()["data"]
        state = data.get("state")
        if state != last:
            print(f"  [{task_id}] {state}", flush=True)
            last = state
        if state == "success":
            return data
        if state == "fail":
            raise RuntimeError(f"task failed: {data.get('failCode')} {data.get('failMsg')}")
        time.sleep(4)
    raise TimeoutError(task_id)


def download(url: str, dest: pathlib.Path) -> None:
    dest = dest if dest.is_absolute() else ROOT / dest
    r = requests.get(url, timeout=180)
    r.raise_for_status()
    dest.parent.mkdir(parents=True, exist_ok=True)
    dest.write_bytes(r.content)
    print(f"  saved {dest.relative_to(ROOT)} ({len(r.content) // 1024} KB)")


def upload(path: pathlib.Path) -> str:
    b64 = base64.b64encode(path.read_bytes()).decode()
    payload = {
        "base64Data": f"data:image/png;base64,{b64}",
        "uploadPath": "images/pet-refs",
        "fileName": path.name,
    }
    # The upload service lives on its own host (the main API host 404s).
    for url in (
        "https://kieai.redpandaai.co/api/file-base64-upload",
        "https://api.kie.ai/api/file-base64-upload",
    ):
        r = requests.post(url, headers=HEADERS, json=payload, timeout=180)
        if r.status_code == 200:
            data = r.json()
            if data.get("code") == 200 and data["data"].get("downloadUrl"):
                return data["data"]["downloadUrl"]
        print(f"  upload via {url} -> {r.status_code}: {r.text[:200]}")
    raise RuntimeError("reference upload failed")


# ---------------------------------------------------------------------------
# Prompts
# ---------------------------------------------------------------------------

CHARACTER = (
    "The exact same character as the reference image: an adorable chubby honey-golden hamster "
    "with soft cream fur on the belly, muzzle and paw tips, pink inner ears, a tiny pink nose, "
    "two little buck teeth, round fluffy cheeks, huge round glasses with thin dark-teal wire frames "
    "and subtle pale-blue lens shine, and a tiny mustard-yellow bow tie. "
    "Cute 2D cartoon game sprite, thick smooth dark-brown outlines, soft cel shading, "
    "warm cheerful palette, clean vector-like finish. Same colors, same glasses, same bow tie, "
    "same proportions and same art style as the reference. His body is turned to the right and his "
    "nose and muzzle point toward the right edge of the image."
)

BASE_PROMPT = (
    "Full-body character sprite of an adorable chubby honey-golden hamster standing upright on two "
    "small feet, relaxed idle pose, tiny arms at his sides, gentle friendly smile, side three-quarter "
    "view facing right. He is a cute nerd: huge round glasses with thin dark-teal wire frames and "
    "pale-blue lens shine, a tiny mustard-yellow bow tie, cream belly and muzzle, pink inner ears, "
    "tiny pink nose, two little buck teeth, fluffy cheeks. Soft honey-gold fur, round body. "
    "Cute 2D cartoon game art, thick smooth dark-brown outlines, soft cel shading, warm palette, "
    "clean vector-like finish. Whole character from ears to feet, centered, generous empty margin "
    "around him. Transparent background (alpha), no shadow, no floor, no text, no watermark, "
    "no extra objects."
)

POSES = {
    "walk1": (
        "walking to the right, caught mid-step: his left little leg stepping forward and his right "
        "leg back, body leaning slightly forward, little arms swinging, cheerful focused expression, "
        "side three-quarter view facing right, full body visible"
    ),
    "walk2": (
        "walking to the right, the opposite step of a walk cycle: his right little leg stepping "
        "forward and his left leg back, body leaning slightly forward, little arms swinging the other "
        "way, cheerful focused expression, side three-quarter view facing right, full body visible"
    ),
    "sleep": (
        "fast asleep, curled up into a round fluffy ball on the floor, eyes closed peacefully, head "
        "tucked down, paws tucked in, glasses still on his face and slightly askew, his little "
        "mustard bow tie visible, tail curled around him, side three-quarter view facing right, "
        "full body visible"
    ),
    "drag": (
        "held up by the scruff of his neck by an invisible hand, body hanging straight down, little "
        "legs dangling, arms limp, ears drooping, eyes wide and surprised behind his round glasses, "
        "glasses sliding slightly down his nose, tiny bow tie, side view facing right, full body "
        "visible, no visible hand"
    ),
    "fall": (
        "falling through the air, limbs splayed in panic, ears flapping upward, body tilted, round "
        "glasses askew, eyes wide with alarm, little feet kicking, tiny bow tie fluttering, side "
        "three-quarter view facing right, full body visible"
    ),
    "happy": (
        "celebrating happily, arms raised in the air, eyes closed in a joyful smile, big excited "
        "grin showing his buck teeth, ears perked up, tiny body doing a happy little hop, mustard "
        "bow tie, side three-quarter view facing right, full body visible"
    ),
    "read": (
        "standing and reading a small blank piece of paper held in both little paws in front of "
        "his face, eyes focused through his round glasses, one eyebrow raised, curious nerdy "
        "expression, bow tie, side three-quarter view facing right, full body visible, the paper is "
        "plain and blank with no writing"
    ),
    "eat": (
        "sitting on the floor and nibbling a striped sunflower seed held in both little paws, cheeks "
        "puffed full, happy munching expression, eyes half closed with delight, round glasses, "
        "mustard bow tie, side three-quarter view facing right, full body visible"
    ),
}


def pose_prompt(pose: str) -> str:
    return (
        f"{CHARACTER} Now show the exact same hamster {POSES[pose]}. "
        "Keep the same face, glasses, bow tie, fur colors, proportions and line style as the "
        "reference. Transparent background (alpha), no shadow, no floor, no text, no watermark, "
        "no extra objects. The character must be fully inside the canvas with a small empty margin."
    )


def generate_base() -> pathlib.Path:
    dest = RAW / "base.png"
    if dest.exists():
        print("base.png already exists, skipping")
        return dest
    print("Generating base character (text-to-image)...")
    start = credits()
    task = create_task(
        MODEL_T2I,
        {"prompt": BASE_PROMPT, "aspect_ratio": "1:1", "resolution": "1K", "background": "transparent"},
    )
    data = wait_task(task)
    urls = json.loads(data["resultJson"])["resultUrls"]
    download(urls[0], dest)
    used = data.get("creditsConsumed")
    print(f"  creditsConsumed={used}  (balance {start} -> {credits()})")
    if used and used > BUDGET_CREDITS:
        raise SystemExit("Budget exceeded!")
    return dest


def generate_poses() -> None:
    base = RAW / "base2.png"
    if not base.exists():
        base = RAW / "base.png"
    if not base.exists():
        raise SystemExit("Generate the base character first: python tools/kie_art.py base")
    print("Uploading reference...")
    ref_url = upload(base)
    print(f"  reference url: {ref_url}")

    start_balance = credits()
    spent = 0.0
    created: list[tuple[str, pathlib.Path, str]] = []
    estimated = 10  # credits per 1K image, generous guess for the budget guard
    for pose in POSES:
        dest = RAW / f"{pose}.png"
        if dest.exists():
            print(f"{pose}: already exists, skipping")
            continue
        if spent + estimated > BUDGET_CREDITS - 20:
            print("Budget guard: stopping before this pose would exceed $1.")
            break
        print(f"Creating task for {pose}...")
        task = create_task(
            MODEL_I2I,
            {
                "prompt": pose_prompt(pose),
                "input_urls": [ref_url],
                "aspect_ratio": "1:1",
                "resolution": "1K",
                "background": "transparent",
            },
        )
        created.append((pose, dest, task))
        # keep a small gap, the API allows 20 tasks / 10 s
        time.sleep(0.7)

    for pose, dest, task in created:
        print(f"Waiting for {pose}...")
        try:
            data = wait_task(task)
        except Exception as exc:  # noqa: BLE001
            print(f"  FAILED {pose}: {exc}")
            continue
        urls = json.loads(data["resultJson"])["resultUrls"]
        download(urls[0], dest)
        used = float(data.get("creditsConsumed") or 0)
        spent += used
        print(f"  {pose}: creditsConsumed={used}")

    end_balance = credits()
    print(
        f"Done. Balance {start_balance:.2f} -> {end_balance:.2f} credits "
        f"(spent {start_balance - end_balance:.2f} credits = ${(start_balance - end_balance) * CREDIT_USD:.3f})"
    )


if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else "credits"
    if cmd == "credits":
        c = credits()
        print(f"Balance: {c:.2f} credits = ${c * CREDIT_USD:.4f}")
    elif cmd == "base":
        generate_base()
    elif cmd == "poses":
        generate_poses()
    else:
        raise SystemExit(__doc__)
