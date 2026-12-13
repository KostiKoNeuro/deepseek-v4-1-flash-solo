# Desktop Test - A Living Desktop Pet for Windows

Build a native **Windows 11 desktop pet** application: a small character that lives on the user's desktop on top of all windows, walks around, reacts to what the user does, and has a personality.

The pet is a **cute nerdy hamster with big round glasses**. Exact look and personality are yours.

## Part 1 - Create the art with kie.ai

You must create the pet's sprites yourself with image generation through the **kie.ai API**.

- The API reference is in `KIE_API.md`. Use **GPT Image 2.5 Flare** (`gpt-image-2-5-flare-text-to-image` and `gpt-image-2-5-flare-image-to-image`) for all images.
- The key is `KIE_API_KEY` in a `.env` file in this folder or in one of the parent folders.
- **Budget: maximum $1 of kie.ai spend for this whole task.** This is a hard limit. Check the remaining credits before and after generation and report how much you spent.
- Never print the key, never put it into the app, never commit it.
- Generate the sprites **once, during development**, with a small script, and save them as files in the project. The finished app must work fully offline and must not call kie.ai.
- The hamster must look like **the same character** in every pose (same colors, glasses, proportions). Use a reference image and the edit model to keep it consistent.
- Final sprites must be clean **transparent PNGs** with the same canvas size, facing right. The model can return a transparent background; verify it and fix dirty edges yourself.

Required poses:

| Pose | Meaning |
|---|---|
| idle | standing, relaxed |
| walk (2+ frames) | walking cycle |
| sleep | curled up sleeping |
| drag | held by the scruff, legs dangling |
| fall | falling through the air |
| happy | happy / celebrating |
| read | reading a small piece of paper |
| eat | eating a sunflower seed |

## Part 2 - The app

1. **Lives on the desktop.** The window is borderless and transparent, only the pet is visible, and it stays on top of other windows. Clicks on empty space pass through to whatever is underneath. The pet must never steal keyboard focus or interrupt typing.
2. **Walks on the taskbar.** The pet walks along the top edge of the taskbar, idles, turns around at the screen edges and occasionally changes its mind. Movement should feel alive, not robotic.
3. **Drag and throw.** The user can grab the pet with the mouse and move it anywhere. On release it falls with gravity, keeps some of the throw momentum, lands, and recovers.
4. **Notices when the user is away.** If there is no keyboard or mouse input anywhere in the system for 60 seconds, the pet falls asleep. When the user comes back, it wakes up.
5. **Reacts to the clipboard.** When the user copies text in any application, the pet picks up a note, reads it and shows a short funny speech bubble reacting to what was copied. Reactions should depend on the content (for example: a link, a number, a very long text, code, a single word). Use local logic only, no network calls.
6. **System tray.** A tray icon with a menu: Feed (eat animation, then happy), Sleep / Wake up, Quit.
7. **Lightweight.** Low CPU usage while idle. The app must close cleanly from the tray.

## Delivery

- Choose the technology yourself, as long as it runs natively on Windows 11.
- Provide a `README.md` with the exact command to run the app, one command to build it if a build step exists, and a short note on how the sprites were generated and how much kie.ai spend it took.

Personality, timing, speech bubble style, animation details, extra behaviors and all technical decisions are yours.

Do not ask questions. Generate the art, build the app, run it on this machine, and test every behavior from the list above before finishing.
