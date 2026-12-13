"""Dr. Nibbles — entry point.

Run:  python pet.py
"""

from __future__ import annotations

import argparse
import logging
import sys
from pathlib import Path

from PySide6.QtWidgets import QApplication

from petapp.pet import LOG_PATH, PetWindow

ROOT = Path(__file__).resolve().parent


def main() -> int:
    parser = argparse.ArgumentParser(description="Dr. Nibbles, the desktop hamster")
    parser.add_argument("--debug-control", action="store_true", help="open the localhost test control socket")
    parser.add_argument("--port", type=int, default=47831, help="control socket port")
    args = parser.parse_args()

    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s %(levelname)s %(message)s",
        handlers=[
            logging.FileHandler(LOG_PATH, encoding="utf-8"),
            logging.StreamHandler(sys.stderr),
        ],
    )

    app = QApplication(sys.argv)
    app.setApplicationName("Dr. Nibbles")
    app.setApplicationDisplayName("Dr. Nibbles")
    app.setOrganizationName("Nibbles Labs")
    app.setQuitOnLastWindowClosed(False)

    pet = PetWindow(debug_control=args.debug_control, port=args.port)
    app.aboutToQuit.connect(pet.tick_timer.stop)
    pet.show_pet()
    return app.exec()


if __name__ == "__main__":
    raise SystemExit(main())
