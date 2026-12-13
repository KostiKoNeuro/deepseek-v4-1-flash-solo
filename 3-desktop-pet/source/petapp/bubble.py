"""A small cream speech bubble with word wrap, a tail and a typewriter effect."""

from __future__ import annotations

from PySide6.QtCore import QPointF, QRectF, Qt
from PySide6.QtGui import (
    QColor,
    QFont,
    QFontMetrics,
    QLinearGradient,
    QPainter,
    QPainterPath,
    QPen,
    QPolygonF,
)

INK = QColor("#4a3524")
SNIPPET_INK = QColor("#7d674d")
PAPER_TOP = QColor("#fffdf4")
PAPER_BOTTOM = QColor("#fff2d6")
BORDER = QColor("#4a3524")
SHADOW = QColor(30, 20, 10, 42)

PAD_X = 14
PAD_Y = 10
MAX_W = 306
MIN_W = 138
TAIL_GAP = 17


def wrap_text(text: str, fm: QFontMetrics, max_width: int) -> list[str]:
    lines: list[str] = []
    for paragraph in text.split("\n"):
        words = paragraph.split()
        if not words:
            lines.append("")
            continue
        current = ""
        for word in words:
            trial = f"{current} {word}" if current else word
            if fm.horizontalAdvance(trial) <= max_width or not current:
                current = trial
            else:
                lines.append(current)
                current = word
            # hard-break absurdly long tokens (URLs, hashes, base64)
            while fm.horizontalAdvance(current) > max_width and len(current) > 1:
                cut = len(current)
                while cut > 1 and fm.horizontalAdvance(current[:cut]) > max_width:
                    cut -= 1
                lines.append(current[:cut])
                current = current[cut:]
        if current:
            lines.append(current)
    while lines and not lines[0]:
        lines.pop(0)
    return lines or [""]


class SpeechBubble:
    def __init__(self, text: str, snippet: str = "", ttl: float = 4.8):
        self.text = text
        self.snippet = snippet
        self.ttl = ttl
        self.age = 0.0
        self.reveal = 0.0
        self.font = QFont("Segoe UI", 10)
        self.font.setWeight(QFont.Weight.DemiBold)
        self.small_font = QFont("Segoe UI", 8.5)
        self.small_font.setItalic(True)
        self.fm = QFontMetrics(self.font)
        self.small_fm = QFontMetrics(self.small_font)
        self.lines: list[str] = []
        self.snippet_lines: list[str] = []
        self.box_w = MIN_W
        self.box_h = 40
        self._layout()

    def _layout(self) -> None:
        self.lines = wrap_text(self.text, self.fm, MAX_W - 2 * PAD_X)
        if self.snippet:
            shown = f"“{self.snippet}”"
            self.snippet_lines = wrap_text(shown, self.small_fm, MAX_W - 2 * PAD_X)[:3]
        else:
            self.snippet_lines = []
        widest = max((self.fm.horizontalAdvance(line) for line in self.lines), default=40)
        if self.snippet_lines:
            widest = max(
                widest,
                max(self.small_fm.horizontalAdvance(line) for line in self.snippet_lines),
            )
        self.box_w = max(MIN_W, min(MAX_W, widest + 2 * PAD_X + 6))
        text_h = len(self.lines) * self.fm.height()
        snippet_h = 0
        if self.snippet_lines:
            snippet_h = 12 + len(self.snippet_lines) * self.small_fm.height()
        self.box_h = text_h + snippet_h + 2 * PAD_Y

    def update(self, dt: float) -> bool:
        self.age += dt
        speed = 62 if len(self.text) < 120 else 95
        self.reveal = max(0.0, (self.age - 0.05) * speed)
        return self.age < self.ttl

    def opacity(self) -> float:
        fade_in = min(1.0, self.age / 0.16)
        remain = self.ttl - self.age
        fade_out = min(1.0, max(0.0, remain / 0.30))
        return max(0.0, min(fade_in, fade_out))

    def paint(
        self,
        p: QPainter,
        tail_x: float,
        tail_y: float,
        window_w: int,
        left_limit: float = 6.0,
        right_limit: float | None = None,
    ) -> None:
        op = self.opacity()
        if op <= 0.01:
            return
        if right_limit is None:
            right_limit = window_w - 6.0
        p.save()
        p.setOpacity(op)

        box_bottom = tail_y - TAIL_GAP
        box_top = box_bottom - self.box_h
        if box_top < 6:
            box_top = 6
            box_bottom = box_top + self.box_h
        box_x = tail_x - self.box_w / 2
        box_x = max(left_limit, min(right_limit - self.box_w, box_x))
        if box_x + self.box_w > right_limit:
            box_x = max(left_limit, right_limit - self.box_w)

        # soft fake shadow
        for offset, alpha, grow in ((6, 14, 2.0), (3, 28, 1.0)):
            shadow = QRectF(box_x - grow, box_top + offset, self.box_w + 2 * grow, self.box_h)
            p.setPen(Qt.PenStyle.NoPen)
            p.setBrush(QColor(30, 20, 10, alpha))
            p.drawRoundedRect(shadow, 16, 16)

        tail_base_x = max(box_x + 22, min(box_x + self.box_w - 22, tail_x))
        tip = QPointF(tail_x, tail_y - 1)
        path = QPainterPath()
        path.addRoundedRect(QRectF(box_x, box_top, self.box_w, self.box_h), 16, 16)
        tail = QPolygonF(
            [
                QPointF(tail_base_x - 11, box_top + self.box_h - 2),
                tip,
                QPointF(tail_base_x + 11, box_top + self.box_h - 2),
            ]
        )
        path.addPolygon(tail)
        path = path.simplified()

        gradient = QLinearGradient(0, box_top, 0, box_top + self.box_h)
        gradient.setColorAt(0, PAPER_TOP)
        gradient.setColorAt(1, PAPER_BOTTOM)
        p.setBrush(gradient)
        p.setPen(QPen(BORDER, 2.0, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap, Qt.PenJoinStyle.RoundJoin))
        p.drawPath(path)

        # text, revealed character by character
        remaining = int(self.reveal)
        p.setFont(self.font)
        p.setPen(INK)
        y = box_top + PAD_Y + self.fm.ascent()
        for line in self.lines:
            shown = line[: max(0, remaining)]
            remaining -= len(line)
            if shown:
                p.drawText(QPointF(box_x + PAD_X + 1, y), shown)
            y += self.fm.height()

        if self.snippet_lines:
            y += 4
            p.setPen(QColor(120, 100, 75, 90))
            p.drawLine(QPointF(box_x + PAD_X, y - 2), QPointF(box_x + self.box_w - PAD_X, y - 2))
            y += 4
            p.setFont(self.small_font)
            p.setPen(SNIPPET_INK)
            y += self.small_fm.ascent()
            for line in self.snippet_lines:
                shown = line[: max(0, remaining)]
                remaining -= len(line)
                if shown:
                    p.drawText(QPointF(box_x + PAD_X + 1, y), shown)
                y += self.small_fm.height()
        p.restore()
