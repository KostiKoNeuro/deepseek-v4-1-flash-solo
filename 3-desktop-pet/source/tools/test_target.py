"""Tiny Tk window used to prove click-through and that the pet never steals focus."""

from __future__ import annotations

import sys
import tkinter as tk
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
LOG = ROOT / "art" / "click_target.log"


def log(line: str) -> None:
    with LOG.open("a", encoding="utf-8") as fh:
        fh.write(line + "\n")


def main() -> None:
    x = int(sys.argv[1]) if len(sys.argv) > 1 else 1300
    y = int(sys.argv[2]) if len(sys.argv) > 2 else 640
    LOG.write_text("started\n", encoding="utf-8")
    root = tk.Tk()
    root.title("Click Target")
    root.geometry(f"440x320+{x}+{y}")
    root.configure(bg="#24343f")
    counter = {"clicks": 0}

    def on_click() -> None:
        counter["clicks"] += 1
        log(f"button_click={counter['clicks']}")
        btn.configure(text=f"CLICKS: {counter['clicks']}")

    btn = tk.Button(root, text="CLICK HERE", command=on_click, font=("Segoe UI", 14, "bold"))
    btn.pack(padx=16, pady=(14, 8), fill="x")
    text = tk.Text(root, height=7, font=("Consolas", 10))
    text.pack(padx=16, pady=6, fill="both", expand=True)
    text.insert("1.0", "This text field must keep working.\n")

    def on_key(_event) -> None:
        root.after(10, lambda: log("typed=" + repr(text.get("1.0", "end-1c").split("\n")[-1])))
        return None

    text.bind("<KeyRelease>", on_key)

    def focus_me() -> None:
        root.lift()
        root.focus_force()
        text.focus_set()

    root.after(150, focus_me)
    root.after(1200, focus_me)
    root.mainloop()


if __name__ == "__main__":
    main()
