# Dr. Nibbles — a desktop hamster for Windows 11

![Dr. Nibbles on the taskbar](docs/screenshot.png)

A tiny nerdy hamster with round glasses who lives on the Windows taskbar. He walks,
naps when you disappear, gets picked up and thrown, and reads whatever you copy —
then offers a deeply unqualified opinion about it.

Native Win32 + Qt (PySide6). Fully offline: the finished app never calls kie.ai or any
other network service.

## Run it

**Requirements:** Windows 11, Python 3.10+ (tested with Python 3.12), PySide6.

```powershell
python -m pip install -r requirements.txt
```

**Run:**

```powershell
pythonw pet.py
```

That's it — there is **no build step**. From the folder in this project. If you want
to watch the log in a console, use `python pet.py` instead.

To quit: right-click the hamster in the system tray → **Quit**.

> Windows 11 sometimes hides new tray icons in the overflow. If you don't see him,
> click the **`^`** chevron at the left of the clock — Dr. Nibbles is in that little
> panel. You can drag him onto the visible taskbar to keep him there.

## What he does

- **Lives on the desktop.** Borderless, transparent topmost window; only the hamster
  is visible. Empty pixels are click-through, so the desktop and taskbar keep working.
  The window uses `WS_EX_NOACTIVATE` and never takes keyboard focus.
- **Walks the taskbar.** Random strolls with variable speed, footstep bob, pauses,
  turns, and the occasional change of mind. Turns around at the screen edges and
  glances at your cursor. There are two walk frames plus procedural movement.
- **Grab and throw.** Pick him up and he hangs by the scruff with his legs dangling.
  Release him to fall with gravity and the throw's momentum, land with a squash and
  a puff of dust, then recover. He can be dropped on either monitor and lands on that
  screen's work area.
- **Notices you're away.** After 60 seconds without keyboard or mouse input anywhere
  on the system he curls up and floats little `Z`s. Your next input wakes him with a
  startled report. There is also a manual Sleep/Wake in the tray menu.
- **Reads your clipboard.** Copy text anywhere; he picks up a little paper, reads it,
  and reacts with a typed-out speech bubble and a snippet of what you copied. Local
  rules classify links, numbers, math, code, JSON, file paths, e-mail addresses,
  questions, long walls of text, single words, emoji, Cyrillic text, and more —
  each with several random quips. Nothing is sent anywhere or stored.
- **Tray menu.** **Feed a sunflower seed** (eat → happy), **Sleep / Wake up**, **Quit**.
- **Small and light.** ~2.3% of one CPU core while idling on this machine (~0.15% of
  the 16-core total); ~2.0% of one core while sleeping.

## Sprite pipeline

All art was generated with **GPT Image 2.5 Flare** through kie.ai during development,
then cleaned up locally:

1. `gpt-image-2-5-flare-text-to-image` created the original honey-golden hamster in
   glasses and a mustard bow tie.
2. `gpt-image-2-5-flare-image-to-image` was given that image as a public reference for
   every other pose, with the character description repeated, so colors, glasses,
   bow tie and proportions stay consistent.
3. `tools/process_sprites.py` removed three baked-in checkerboard backgrounds with a
   flood fill, removed faint alpha specks and color-matte fringes, normalized every
   pose to the **same 1024×1024 transparent canvas**, aligned the ground baseline, and
   wrote `assets/sprites/` + `assets/sprites.json`.
4. All nine final sprites are RGBA PNGs with transparent corners, alpha 0–255, facing
   right. Two walk frames are included (`walk1.png`, `walk2.png`).

**Cost:** 11 generation calls × 6 credits = **66 credits**. The balance before was
**1341.11** credits and after was **1275.11** credits. At the $0.005/credit rate
implied by kie.ai's pricing examples that is **≈ $0.33**, well under the **$1** limit.

The key was read from the shared `.env` above this folder and is not used by the app.
`.env` is in `.gitignore`; no key appears in `pet.py`, `petapp/`, or the assets.
The generation scripts are dev-only — the app loads only the PNGs from `assets/`.

See [docs/sprites.png](docs/sprites.png) for the full pose sheet on light and dark
backgrounds.

## How it is built

- **PySide6** (Qt 6) for the window, painting, animation and tray.
- **Win32** via `ctypes`: `WS_EX_TRANSPARENT` toggled on hover for click-through,
  `WS_EX_NOACTIVATE` + `WM_MOUSEACTIVATE` so clicks never steal focus,
  `GetLastInputInfo` for system-wide AFK detection, `GetClipboardSequenceNumber`
  for cheap clipboard watching, and `SetWindowPos(HWND_TOPMOST)`.
- Taskbar line comes from the screen's `availableGeometry()` — the pet's feet sit on
  the top edge of the bottom taskbar.
- A lightweight state machine (idle / walk / turn / drag / fall / land / read / eat /
  happy / sleep / wake), 30 FPS animation, procedural bob, lean, squash, breathing,
  dust puffs and floating `Z`s.
- Everything is drawn into one 620×440 layered window; the pet is hit-tested per pixel
  from the sprite alpha so only the hamster itself is clickable.

## Development / test hooks

Normal use needs none of this. For automated testing:

```powershell
python pet.py --debug-control
```

opens a localhost-only JSON-lines socket on `127.0.0.1:47831` with commands
`state`, `feed`, `sleep`, `wake`, `toggle_sleep`, `walk`, `walk_to`, `warp`, `poke`,
`copy`, `tray_menu` and `quit`. It is off unless the flag is passed.

The deterministic test helpers are in `tools/`: `kie_art.py` (generation),
`process_sprites.py` (sprite cleanup), `input_tools.py` (synthetic input) and
`test_target.py` (click-through / focus test window).

Typical run and quit: `pythonw pet.py`, then right-click the tray hamster.
