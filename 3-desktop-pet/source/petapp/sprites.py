"""Loads the pre-rendered sprite set and keeps a fast per-pixel hit test."""

from __future__ import annotations

import json
from pathlib import Path

from PySide6.QtCore import Qt
from PySide6.QtGui import QImage, QPixmap

CANVAS = 1024
GROUND_CANVAS_Y = 986


class SpriteSet:
    def __init__(self, assets_dir: Path, display_px: int = 225):
        self.dir = assets_dir
        data = json.loads((assets_dir / "sprites.json").read_text(encoding="utf-8"))
        self.canvas = int(data["canvas"])
        self.ground_y = int(data["ground_y"])
        self.meta: dict[str, dict] = data["sprites"]
        self.display_px = display_px
        self.scale = display_px / self.canvas

        self.pixmaps: dict[str, QPixmap] = {}
        self.images: dict[str, QImage] = {}
        for name, meta in self.meta.items():
            pm = QPixmap(str(assets_dir / "sprites" / meta["file"]))
            if pm.isNull():
                raise FileNotFoundError(meta["file"])
            pm = pm.scaled(
                display_px,
                display_px,
                Qt.AspectRatioMode.IgnoreAspectRatio,
                Qt.TransformationMode.SmoothTransformation,
            )
            self.pixmaps[name] = pm
            self.images[name] = pm.toImage().convertToFormat(QImage.Format.Format_ARGB32)

    def pixmap(self, pose: str) -> QPixmap:
        return self.pixmaps[pose]

    def alpha_at(self, pose: str, px: int, py: int, mirrored: bool = False) -> int:
        img = self.images[pose]
        if not (0 <= px < img.width() and 0 <= py < img.height()):
            return 0
        if mirrored:
            px = img.width() - 1 - px
        return img.pixelColor(px, py).alpha()

    def head_point(self, pose: str) -> tuple[float, float]:
        """Point (canvas coordinates) just above the head, for the speech tail."""
        meta = self.meta.get(pose, self.meta["idle"])
        top = meta["top"]
        bottom = meta["bottom"]
        # the head sits in the top quarter of the drawn character
        y = top + max(40.0, (bottom - top) * 0.16)
        return 512.0, y
