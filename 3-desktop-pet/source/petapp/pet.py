"""The desktop pet itself: window, mood, physics, clipboard, tray and test hook."""

from __future__ import annotations

import ctypes
import json
import logging
import math
import random
import time
from collections import deque
from dataclasses import dataclass
from pathlib import Path

from PySide6.QtCore import QPoint, QPointF, QRectF, Qt, QTimer
from PySide6.QtGui import (
    QColor,
    QCursor,
    QFont,
    QGuiApplication,
    QIcon,
    QPainter,
    QPen,
    QPolygonF,
)
from PySide6.QtNetwork import QHostAddress, QTcpServer
from PySide6.QtWidgets import QApplication, QMenu, QSystemTrayIcon, QWidget

from . import brain, win32
from .bubble import SpeechBubble
from .sprites import SpriteSet

ROOT = Path(__file__).resolve().parent.parent
ASSETS = ROOT / "assets"
LOG_PATH = ROOT / "pet.log"

WIN_W = 620
WIN_H = 440
DISPLAY_PX = 225
BOTTOM_MARGIN = 12
SLEEP_AFTER_SECONDS = 60.0
GRAVITY = 2450.0

GROUND_STATES = {"idle", "walk", "turn", "read", "happy", "eat", "land", "wake"}
BUSY_STATES = {"drag", "fall", "land"}


@dataclass
class Puff:
    x: float
    y: float
    vx: float
    vy: float
    life: float
    age: float
    size: float
    color: QColor


class CtrlServer:
    """Tiny local JSON-lines control socket used by the automated tests (opt-in)."""

    def __init__(self, pet: "PetWindow", port: int):
        self.pet = pet
        self.server = QTcpServer()
        self.server.newConnection.connect(self._accept)
        self.sockets: list = []
        self.ok = self.server.listen(QHostAddress(QHostAddress.SpecialAddress.LocalHost), port)
        if self.ok:
            logging.info("control server listening on 127.0.0.1:%s", port)
        else:
            logging.warning("control server could not listen on %s", port)

    def _accept(self) -> None:
        sock = self.server.nextPendingConnection()
        if sock is None:
            return
        self.sockets.append(sock)
        sock.readyRead.connect(lambda: self._read(sock))
        sock.disconnected.connect(lambda: self._drop(sock))

    def _drop(self, sock) -> None:
        if sock in self.sockets:
            self.sockets.remove(sock)
        sock.deleteLater()

    def _read(self, sock) -> None:
        try:
            raw = bytes(sock.readAll()).decode("utf-8", "replace")
        except RuntimeError:
            return
        for line in raw.splitlines():
            line = line.strip()
            if not line:
                continue
            try:
                cmd = json.loads(line)
                reply = self.pet.handle_command(cmd)
            except Exception as exc:  # noqa: BLE001
                reply = {"ok": False, "error": f"{type(exc).__name__}: {exc}"}
            sock.write((json.dumps(reply, ensure_ascii=False) + "\n").encode("utf-8"))

    def close(self) -> None:
        for sock in list(self.sockets):
            try:
                sock.close()
            except RuntimeError:
                pass
        self.server.close()


class PetWindow(QWidget):
    def __init__(self, debug_control: bool = False, port: int = 47831):
        super().__init__(None)
        self.setWindowTitle("Dr. Nibbles")
        self.setWindowIcon(QIcon(str(ASSETS / "icon.png")))
        self.setWindowFlags(
            Qt.WindowType.FramelessWindowHint
            | Qt.WindowType.WindowStaysOnTopHint
            | Qt.WindowType.Tool
            | Qt.WindowType.WindowDoesNotAcceptFocus
            | Qt.WindowType.NoDropShadowWindowHint
        )
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground, True)
        self.setAttribute(Qt.WidgetAttribute.WA_NoSystemBackground, True)
        self.setAttribute(Qt.WidgetAttribute.WA_ShowWithoutActivating, True)
        self.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        self.setMouseTracking(True)
        self.setCursor(Qt.CursorShape.OpenHandCursor)
        self.setFixedSize(WIN_W, WIN_H)

        self.assets = SpriteSet(ASSETS, DISPLAY_PX)
        self.canvas_x = (WIN_W - DISPLAY_PX) / 2.0
        self.canvas_y = WIN_H - BOTTOM_MARGIN - DISPLAY_PX
        self.ground_local = self.canvas_y + self.assets.ground_y * self.assets.scale
        self.feet_local_x = WIN_W / 2.0

        screen = QGuiApplication.primaryScreen()
        geometry = screen.geometry()
        start_x = geometry.left() + int(geometry.width() * 0.72)
        self.ground_now, self.screen_now = self._ground_info(start_x, geometry.top() + 100)
        self.pet_x = float(start_x)
        self.pet_y = float(self.ground_now)
        self.facing = 1

        self.state = "idle"
        self.state_age = 0.0
        self.state_until: float | None = None
        self.anim_time = random.random() * 10
        self.walk_phase = 0.0
        self.walk_speed = 0.0
        self.cur_speed = 0.0
        self.walk_target = self.pet_x
        self.next_decision = 0.0
        self.idle_until = time.monotonic() + random.uniform(1.5, 3.5)
        self.next_idle_quip = time.monotonic() + random.uniform(50, 100)
        self.next_look_check = time.monotonic() + random.uniform(2, 4)
        self.last_look = 0.0
        self.turn_resume = "idle"
        self.turn_old_facing = 1

        self.vx = 0.0
        self.vy = 0.0
        self.drag_offset = QPoint(0, 0)
        self.drag_last_global = QPoint(0, 0)
        self.drag_samples: deque[tuple[float, QPoint]] = deque(maxlen=12)
        self.drag_started = 0.0
        self.drag_moved = False
        self.drag_vx = 0.0

        self.bubble: SpeechBubble | None = None
        self.bubble_kind = ""
        self.bubble_snippet = ""
        self.puffs: list[Puff] = []
        self.manual_sleep = False
        self.auto_asleep = False
        self.pending_clip: str | None = None
        self.pending_feed = False
        self.last_clip_text = ""
        self._last_reaction_kind = ""
        self._over_pet = False
        self._click_through = False
        self._hwnd = 0
        self._quitting = False

        self._last_tick = time.monotonic()
        self._last_clip_seq = win32.clipboard_sequence()
        self._last_clip_text = QApplication.clipboard().text() if QApplication.clipboard() else ""
        self._started_at = time.monotonic()

        self.tick_timer = QTimer(self)
        self.tick_timer.setInterval(33)
        self.tick_timer.timeout.connect(self._tick)
        self.poll_timer = QTimer(self)
        self.poll_timer.setInterval(480)
        self.poll_timer.timeout.connect(self._poll)

        self._build_tray()
        self.ctrl: CtrlServer | None = None
        if debug_control:
            self.ctrl = CtrlServer(self, port)

    # ------------------------------------------------------------------ window

    def show_pet(self) -> None:
        self._apply_position()
        self.show()
        self._hwnd = win32.hwnd_of(self)
        win32.make_no_activate(self._hwnd)
        win32.keep_on_top(self._hwnd)
        self._set_click_through(True)
        self.tick_timer.start()
        self.poll_timer.start()
        self._set_state("happy", 1.6)
        self._show_bubble(brain.INTRO, ttl=9.0)
        logging.info("Dr. Nibbles is on duty at x=%s y=%s ground=%s", self.pet_x, self.pet_y, self.ground_now)

    def nativeEvent(self, event_type, message):  # noqa: N802
        # Never activate when the user pokes the hamster.
        try:
            msg = ctypes.cast(int(message), ctypes.POINTER(win32.MSG)).contents  # type: ignore[attr-defined]
            if msg.message == win32.WM_MOUSEACTIVATE:
                return True, win32.MA_NOACTIVATE
        except Exception:  # noqa: BLE001
            pass
        return super().nativeEvent(event_type, message)

    def closeEvent(self, event) -> None:  # noqa: N802
        self.tick_timer.stop()
        self.poll_timer.stop()
        if self.ctrl is not None:
            self.ctrl.close()
        if hasattr(self, "tray"):
            self.tray.hide()
        event.accept()
        if not self._quitting:
            QApplication.instance().quit()

    def _apply_position(self) -> None:
        wx = int(round(self.pet_x - WIN_W / 2.0))
        wy = int(round(self.pet_y - self.ground_local))
        if (wx, wy) != (self.pos().x(), self.pos().y()):
            self.move(wx, wy)

    def _ground_info(self, x: float, y: float | None = None):
        pt = QPoint(int(x), int(y if y is not None else 200))
        screen = QGuiApplication.screenAt(pt) or QGuiApplication.primaryScreen()
        work = screen.availableGeometry()
        full = screen.geometry()
        if work.bottom() < full.bottom() - 2:
            ground = work.bottom() + 1  # classic bottom taskbar: walk on its top edge
        else:
            ground = full.bottom() + 1
        return ground, screen

    def _screen_bounds(self):
        screen = self.screen_now or QGuiApplication.primaryScreen()
        g = screen.geometry()
        return g.left() + 70, g.right() - 70, g

    # ------------------------------------------------------------------- tray

    def _build_tray(self) -> None:
        self.tray_menu = QMenu()
        self.act_feed = self.tray_menu.addAction("Feed a sunflower seed")
        self.act_feed.triggered.connect(self.feed)
        self.act_sleep = self.tray_menu.addAction("Sleep")
        self.act_sleep.triggered.connect(self.toggle_sleep)
        self.tray_menu.addSeparator()
        self.act_quit = self.tray_menu.addAction("Quit")
        self.act_quit.triggered.connect(self.quit_app)
        self.tray = QSystemTrayIcon(QIcon(str(ASSETS / "icon.png")), self)
        self.tray.setContextMenu(self.tray_menu)
        self.tray.setToolTip("Dr. Nibbles — desktop hamster")
        self.tray.activated.connect(self._tray_activated)
        self.tray.show()

    def _tray_activated(self, reason) -> None:
        if reason == QSystemTrayIcon.ActivationReason.Trigger:
            self.tray_menu.popup(QCursor.pos())

    def _refresh_tray_text(self) -> None:
        self.act_sleep.setText("Wake up" if self.state == "sleep" else "Sleep")

    # -------------------------------------------------------------- state core

    def _set_state(self, state: str, duration: float | None = None) -> None:
        if state != self.state:
            logging.info("state %s -> %s", self.state, state)
        self.state = state
        self.state_age = 0.0
        self.state_until = time.monotonic() + duration if duration is not None else None
        self._refresh_tray_text()

    def _pose(self) -> str:
        if self.state == "walk":
            return "walk1" if int(self.walk_phase) % 2 == 0 else "walk2"
        return {
            "sleep": "sleep",
            "drag": "drag",
            "fall": "fall",
            "read": "read",
            "eat": "eat",
            "happy": "happy",
        }.get(self.state, "idle")

    def _tick(self) -> None:
        now = time.monotonic()
        dt = min(0.08, now - self._last_tick)
        self._last_tick = now
        self.anim_time += dt
        self.state_age += dt

        if self.state == "walk":
            self._tick_walk(dt, now)
        elif self.state == "idle":
            self._tick_idle(now)
        elif self.state == "fall":
            self._tick_fall(dt)
        elif self.state == "drag":
            self._tick_drag()
        elif self.state == "land":
            if self.state_age >= 0.36:
                self._set_state("idle")
                self.idle_until = now + random.uniform(0.8, 2.2)
        elif self.state == "turn":
            if self.state_age >= 0.27:
                if self.turn_resume == "walk":
                    self._begin_walk(self.facing, new_target=True)
                else:
                    self._set_state("idle")
                    self.idle_until = now + random.uniform(1.6, 4.0)
        elif self.state == "sleep":
            if self.state_age > 2.0 and random.random() < 0.004:
                self.anim_time += 0.0
        elif self.state == "wake":
            if self.state_age >= 0.8:
                self._set_state("idle")
                self.idle_until = now + random.uniform(1.0, 2.8)
        elif self.state in ("read", "happy", "eat"):
            if self.state_until is not None and now >= self.state_until:
                if self.state == "eat":
                    self._start_happy_after_feed()
                else:
                    self._set_state("idle")
                    self.idle_until = now + random.uniform(1.2, 3.2)

        if self.state != "drag":
            self._apply_position()
        self._tick_puffs(dt)
        self._process_pending()
        self._update_bubble(dt)
        self._update_hover()
        self._update_zzz()
        self.update()

    def _tick_idle(self, now: float) -> None:
        if now >= self.idle_until:
            roll = random.random()
            if roll < 0.62:
                self._begin_walk(new_target=True)
            elif roll < 0.84:
                self.idle_until = now + random.uniform(2.5, 5.5)
            else:
                self._idle_quip(now)
                self.idle_until = now + random.uniform(3.0, 6.0)

        if now >= self.next_look_check:
            self.next_look_check = now + random.uniform(2.2, 4.8)
            if now - self.last_look > 4.0 and abs(self.pet_x - QCursor.pos().x()) < 340:
                want = 1 if QCursor.pos().x() >= self.pet_x else -1
                if want != self.facing and random.random() < 0.55:
                    self.last_look = now
                    self._turn_to(want, resume="idle")

        if now >= self.next_idle_quip and self.bubble is None:
            self._idle_quip(now)

    def _idle_quip(self, now: float) -> None:
        self._show_bubble(brain.pick(brain.IDLE_QUIPS), ttl=4.2)
        self.next_idle_quip = now + random.uniform(55, 120)

    # ----------------------------------------------------------------- walk

    def _begin_walk(self, direction: int | None = None, new_target: bool = False) -> None:
        left, right, _ = self._screen_bounds()
        if direction is None:
            direction = self.facing if random.random() < 0.55 else -random.choice([1, 1, -1])
        if direction > 0 and self.pet_x >= right - 20:
            direction = -1
        if direction < 0 and self.pet_x <= left + 20:
            direction = 1
        self.facing = direction
        self.walk_speed = random.uniform(52, 86)
        self.cur_speed = 6.0
        span = random.uniform(130, 460)
        self.walk_target = max(left, min(right, self.pet_x + direction * span))
        if abs(self.walk_target - self.pet_x) < 50:
            self.walk_target = max(left, min(right, self.pet_x - direction * span))
            self.facing = -direction
        self.walk_phase = random.random()
        self.next_decision = time.monotonic() + random.uniform(1.6, 3.4)
        self._set_state("walk")
        logging.info("walk %s speed %.0f target %.0f", self.facing, self.walk_speed, self.walk_target)

    def _tick_walk(self, dt: float, now: float) -> None:
        left, right, _ = self._screen_bounds()
        ground, screen = self._ground_info(self.pet_x, 200)
        if self.screen_now is None or screen.name() != self.screen_now.name():
            self.screen_now = screen
            left, right, _ = self._screen_bounds()
        self.ground_now = ground
        self.pet_y = float(ground)

        dist = abs(self.walk_target - self.pet_x)
        desired = self.walk_speed * (0.3 + 0.7 * min(1.0, dist / 55.0))
        self.cur_speed += (desired - self.cur_speed) * min(1.0, dt * 9.0)
        self.pet_x += self.facing * self.cur_speed * dt
        self.walk_phase += dt * max(2.0, self.cur_speed) / 17.0

        if self.pet_x <= left and self.facing < 0:
            self.pet_x = left
            self._turn_to(1, resume="walk")
            return
        if self.pet_x >= right and self.facing > 0:
            self.pet_x = right
            self._turn_to(-1, resume="walk")
            return
        if dist < 10:
            # Reaching a target that sits on the screen edge means turning around,
            # not stopping nose-first against the edge.
            if self.pet_x > right - 30 and self.facing > 0:
                self._turn_to(-1, resume="walk")
            elif self.pet_x < left + 30 and self.facing < 0:
                self._turn_to(1, resume="walk")
            else:
                self._set_state("idle")
                self.idle_until = now + random.uniform(1.8, 4.6)
            return

        if now >= self.next_decision:
            self.next_decision = now + random.uniform(1.6, 3.4)
            roll = random.random()
            if roll < 0.12:
                self._turn_to(-self.facing, resume="walk")
            elif roll < 0.23:
                self._set_state("idle")
                self.idle_until = now + random.uniform(1.2, 3.8)
            elif roll < 0.35:
                self.walk_target = max(left, min(right, self.pet_x + self.facing * random.uniform(120, 420)))
            elif roll < 0.42:
                self.walk_speed = random.uniform(48, 92)

        if random.random() < dt * 6.0 and self.cur_speed > 25:
            self._spawn_dust(1)

    def _turn_to(self, new_facing: int, resume: str) -> None:
        if new_facing == self.facing:
            if resume == "walk":
                self._begin_walk(self.facing, new_target=True)
            return
        self.turn_old_facing = self.facing
        self.facing = new_facing
        self.turn_resume = resume
        self._set_state("turn", 0.27)

    # --------------------------------------------------------------- physics

    def _tick_drag(self) -> None:
        self.drag_vx = self._recent_drag_velocity().x()
        self._apply_x_y_from_window()

    def _apply_x_y_from_window(self) -> None:
        self.pet_x = self.pos().x() + WIN_W / 2.0
        self.pet_y = self.pos().y() + self.ground_local

    def _tick_fall(self, dt: float) -> None:
        if self.state_age > 5.0:
            self._land()
            return
        self.vy += GRAVITY * dt
        self.pet_x += self.vx * dt
        self.pet_y += self.vy * dt
        primary = QGuiApplication.primaryScreen()
        vr = primary.virtualGeometry() if primary else self.screen_now.geometry()
        if self.pet_x < vr.left() + 40:
            self.pet_x = vr.left() + 40
            self.vx = abs(self.vx) * 0.45
        if self.pet_x > vr.right() - 40:
            self.pet_x = vr.right() - 40
            self.vx = -abs(self.vx) * 0.45
        ground, screen = self._ground_info(self.pet_x, max(100, self.pet_y - 40))
        self.ground_now = ground
        self.screen_now = screen
        if self.pet_y >= ground and self.vy > 0:
            self.pet_y = float(ground)
            self._land()

    def _land(self) -> None:
        self.vy = 0.0
        self._set_state("land", 0.36)
        self._spawn_dust(8)
        if abs(self.vx) > 240 or self.pet_y < self.ground_now - 90:
            if random.random() < 0.5:
                self._show_bubble(brain.pick(brain.LAND_QUIPS), ttl=2.6)
        self.vx *= 0.35
        logging.info("landed at %.0f,%.0f", self.pet_x, self.pet_y)

    # ----------------------------------------------------------------- mouse

    def mousePressEvent(self, event) -> None:  # noqa: N802
        if event.button() != Qt.MouseButton.LeftButton:
            return
        if self.state == "sleep":
            self._wake(manual=True, quip=True)
            return
        cursor = event.globalPosition().toPoint()
        self.drag_started = time.monotonic()
        self.drag_moved = False
        self.drag_offset = cursor - self.pos()
        self.drag_last_global = cursor
        self.drag_samples.clear()
        self.drag_samples.append((time.monotonic(), cursor))
        self.vy = 0.0
        self.vx = 0.0
        self.bubble = None
        self._hide_bubble()
        self._set_state("drag")
        self.setCursor(Qt.CursorShape.ClosedHandCursor)
        self.grabMouse()
        event.accept()

    def mouseMoveEvent(self, event) -> None:  # noqa: N802
        if self.state != "drag":
            return
        cursor = event.globalPosition().toPoint()
        if (cursor - self.drag_last_global).manhattanLength() > 2:
            self.drag_moved = True
        self.drag_last_global = cursor
        self.drag_samples.append((time.monotonic(), cursor))
        while self.drag_samples and time.monotonic() - self.drag_samples[0][0] > 0.16:
            self.drag_samples.popleft()
        self.move(cursor - self.drag_offset)
        self.drag_vx = self._recent_drag_velocity().x()
        self._apply_x_y_from_window()
        event.accept()

    def mouseReleaseEvent(self, event) -> None:  # noqa: N802
        if event.button() != Qt.MouseButton.LeftButton or self.state != "drag":
            return
        self.releaseMouse()
        self.setCursor(Qt.CursorShape.OpenHandCursor)
        held = time.monotonic() - self.drag_started
        vel = self._recent_drag_velocity()
        if not self.drag_moved and held < 0.45:
            self._set_state("happy", 1.35)
            self._show_bubble(brain.pick(brain.POKE_QUIPS), ttl=2.2)
            self._set_click_through(False)
            event.accept()
            return
        self.vx = max(-1300.0, min(1300.0, vel.x() * 0.58))
        self.vy = max(-1500.0, min(1500.0, vel.y() * 0.58))
        self._set_state("fall")
        ground, _ = self._ground_info(self.pet_x, max(60, self.pet_y - 30))
        if self.pet_y >= ground and self.vy >= 0:
            self._land()
        logging.info("throw v=(%.0f, %.0f)", self.vx, self.vy)
        event.accept()

    def _recent_drag_velocity(self) -> QPoint:
        if len(self.drag_samples) < 2:
            return QPoint(0, 0)
        t0, p0 = self.drag_samples[0]
        t1, p1 = self.drag_samples[-1]
        dt = max(0.001, t1 - t0)
        nx = max(-1400, min(1400, int((p1.x() - p0.x()) / dt)))
        ny = max(-1600, min(1600, int((p1.y() - p0.y()) / dt)))
        return QPoint(nx, ny)

    def _hit_test(self, global_pos: QPoint) -> bool:
        local = self.mapFromGlobal(global_pos)
        if self.state == "turn":
            facing = -self.facing if self.state_age < 0.135 else self.facing
        else:
            facing = self.facing
        x = local.x() - self.canvas_x
        y = local.y() - self.canvas_y
        if not (0 <= x < DISPLAY_PX and 0 <= y < DISPLAY_PX):
            return False
        pose = self._pose()
        return self.assets.alpha_at(pose, int(x), int(y), mirrored=facing < 0) > 60

    def _update_hover(self) -> None:
        if self.state == "drag":
            self._set_click_through(False)
            return
        over = self._hit_test(QCursor.pos())
        if over != self._over_pet:
            self._over_pet = over
            if over:
                self.setCursor(Qt.CursorShape.OpenHandCursor)
            else:
                self.unsetCursor()
        self._set_click_through(not over)

    def _set_click_through(self, enabled: bool) -> None:
        if not self._hwnd:
            return
        if enabled == self._click_through:
            return
        self._click_through = enabled
        win32.set_click_through(self._hwnd, enabled)

    def enterEvent(self, event) -> None:  # noqa: N802
        super().enterEvent(event)

    def leaveEvent(self, event) -> None:  # noqa: N802
        super().leaveEvent(event)

    # ------------------------------------------------------------------ sleep

    def _enter_sleep(self, manual: bool) -> None:
        if self.state in BUSY_STATES:
            return
        if self.state == "sleep":
            return
        ground, screen = self._ground_info(self.pet_x, 200)
        self.ground_now = ground
        self.screen_now = screen
        self.pet_y = float(ground)
        self.vx = self.vy = 0.0
        self.manual_sleep = manual
        self.auto_asleep = not manual
        self._hide_bubble()
        self._set_state("sleep")
        self._refresh_tray_text()
        logging.info("sleep manual=%s", manual)

    def _wake(self, manual: bool = False, quip: bool = True) -> None:
        if self.state != "sleep":
            return
        self.manual_sleep = False
        self.auto_asleep = False
        self._set_state("wake", 0.8)
        if quip:
            self._show_bubble(brain.pick(brain.WAKE_QUIPS), ttl=3.2)
        logging.info("wake manual=%s", manual)

    def toggle_sleep(self) -> None:
        if self.state == "sleep":
            self._wake(manual=True, quip=True)
        else:
            self._enter_sleep(manual=True)

    def feed(self) -> None:
        if self.state == "sleep":
            self.pending_feed = True
            self._wake(manual=True, quip=False)
            return
        if self.state in BUSY_STATES:
            self.pending_feed = True
            return
        self._start_eat()

    def _start_eat(self) -> None:
        if self.state == "eat":
            return
        self.pending_feed = False
        self._set_state("eat", 2.9)
        self._show_bubble("nom nom nom", ttl=2.6)
        logging.info("eating")

    def _start_happy_after_feed(self) -> None:
        self._set_state("happy", 2.0)
        self._show_bubble(brain.pick(brain.EAT_QUIPS), ttl=3.0)
        for _ in range(3):
            self._spawn_crumb()

    def quit_app(self) -> None:
        logging.info("quit requested")
        self._quitting = True
        self.tick_timer.stop()
        self.poll_timer.stop()
        if self.ctrl is not None:
            self.ctrl.close()
        self.tray.hide()
        self.close()
        QApplication.instance().quit()

    # --------------------------------------------------------------- clipboard

    def _poll(self) -> None:
        now = time.monotonic()
        try:
            idle = win32.idle_seconds()
        except Exception:  # noqa: BLE001
            idle = 0.0

        if (
            idle >= SLEEP_AFTER_SECONDS
            and not self.manual_sleep
            and self.state in GROUND_STATES
            and now - self._started_at > 2.0
        ):
            if self.state not in {"land", "wake"}:
                self._enter_sleep(manual=False)
        elif self.state == "sleep" and self.auto_asleep and idle < 1.5:
            self._wake(manual=False, quip=True)

        try:
            seq = win32.clipboard_sequence()
        except Exception:  # noqa: BLE001
            seq = self._last_clip_seq
        if seq != self._last_clip_seq:
            self._last_clip_seq = seq
            try:
                clipboard = QApplication.clipboard()
                text = clipboard.text() if clipboard else ""
            except Exception:  # noqa: BLE001
                text = ""
            if text and text.strip() and text != self._last_clip_text:
                self._last_clip_text = text
                logging.info("clipboard changed, %d chars", len(text))
                self._handle_clipboard(text)

        if self.state in {"idle", "walk", "sleep"} and not self.manual_sleep:
            ground, screen = self._ground_info(self.pet_x, 200)
            if (
                ground != self.ground_now
                or self.screen_now is None
                or screen.name() != self.screen_now.name()
            ):
                self.ground_now = ground
                self.screen_now = screen
                if self.state != "sleep":
                    self.pet_y = float(ground)
        self._refresh_tray_text()

    def _handle_clipboard(self, text: str) -> None:
        if self.state == "sleep":
            if self.manual_sleep:
                return
            self.pending_clip = text
            self._wake(manual=False, quip=False)
            return
        if self.state in BUSY_STATES:
            self.pending_clip = text
            return
        self._react_to_clipboard(text)

    def _react_to_clipboard(self, text: str) -> None:
        reaction = brain.classify(text)
        if reaction is None:
            return
        self.pending_clip = None
        self._set_state("read", 5.7)
        self.bubble_kind = reaction.kind
        self.bubble_snippet = reaction.snippet
        self._show_bubble(reaction.text, ttl=5.7, snippet=reaction.snippet)
        self._last_reaction_kind = reaction.kind
        logging.info("reading clipboard kind=%s", reaction.kind)

    def _process_pending(self) -> None:
        if self.state not in {"idle", "walk"}:
            return
        if self.pending_clip:
            text = self.pending_clip
            self.pending_clip = None
            self._react_to_clipboard(text)
            return
        if self.pending_feed:
            self.pending_feed = False
            self._start_eat()

    # ---------------------------------------------------------------- bubble

    def _show_bubble(self, text: str, ttl: float, snippet: str = "") -> None:
        self.bubble = SpeechBubble(text, snippet, ttl)
        self.bubble_kind = ""

    def _hide_bubble(self) -> None:
        self.bubble = None

    def _update_bubble(self, dt: float) -> None:
        if self.bubble is not None:
            if not self.bubble.update(dt):
                self.bubble = None

    def _update_zzz(self) -> None:
        pass  # drawn on demand from anim_time

    # --------------------------------------------------------------- particles

    def _spawn_dust(self, count: int) -> None:
        for _ in range(count):
            self.puffs.append(
                Puff(
                    x=random.uniform(-22, 22),
                    y=random.uniform(-2, 2),
                    vx=random.uniform(-28, 28),
                    vy=random.uniform(-38, -8),
                    life=random.uniform(0.45, 0.85),
                    age=0.0,
                    size=random.uniform(1.6, 3.4),
                    color=QColor(160, 150, 135),
                )
            )

    def _spawn_crumb(self) -> None:
        self.puffs.append(
            Puff(
                x=random.uniform(-6, 6),
                y=-140 + random.uniform(-4, 4),
                vx=random.uniform(-18, 18),
                vy=random.uniform(-10, 10),
                life=random.uniform(0.4, 0.7),
                age=0.0,
                size=random.uniform(1.5, 2.4),
                color=QColor(110, 74, 34),
            )
        )

    def _tick_puffs(self, dt: float) -> None:
        alive = []
        for puff in self.puffs:
            puff.age += dt
            if puff.age >= puff.life:
                continue
            puff.x += puff.vx * dt
            puff.y += puff.vy * dt
            puff.vx *= 0.96
            puff.vy += 22 * dt
            alive.append(puff)
        self.puffs = alive

    # ------------------------------------------------------------------ paint

    def paintEvent(self, event) -> None:  # noqa: N802
        p = QPainter(self)
        p.setRenderHints(
            QPainter.RenderHint.Antialiasing | QPainter.RenderHint.SmoothPixmapTransform,
            True,
        )
        p.setCompositionMode(QPainter.CompositionMode.CompositionMode_Source)
        p.fillRect(self.rect(), QColor(0, 0, 0, 0))
        p.setCompositionMode(QPainter.CompositionMode.CompositionMode_SourceOver)
        self._draw_pet(p)
        self._draw_puffs(p)
        if self.state == "sleep":
            self._draw_zzz(p)
        self._draw_bubble(p)
        p.end()

    def _visual(self):
        pose = self._pose()
        facing = self.facing
        sx = sy = 1.0
        rot = 0.0
        bob = 0.0
        t = self.anim_time

        if self.state == "idle":
            breath = math.sin(t * 2.0) * 0.012
            sy = 1.0 + breath
            sx = 1.0 - breath * 0.5
            bob = -abs(math.sin(t * 2.0)) * 0.6
        elif self.state == "walk":
            stride = math.sin(self.walk_phase * math.pi)
            bob = -abs(stride) * 3.0
            rot = -self.facing * stride * 1.2
            sy = 1.0 + abs(stride) * 0.012
        elif self.state == "turn":
            width = abs(math.cos(min(1.0, self.state_age / 0.27) * math.pi))
            sx = max(0.06, width)
            if self.state_age < 0.135:
                facing = self.turn_old_facing
            bob = -abs(math.sin(self.state_age / 0.27 * math.pi)) * 4.0
        elif self.state == "happy":
            hop = abs(math.sin(self.state_age * math.pi * 1.5))
            bob = -hop * 11.0
            sy = 1.0 + hop * 0.02
            sx = 1.0 - hop * 0.012
            rot = math.sin(self.state_age * 9.0) * 2.0
        elif self.state == "read":
            bob = -0.7 + math.sin(t * 1.8) * 0.7
            rot = math.sin(t * 0.9) * 0.5
        elif self.state == "eat":
            chew = math.sin(self.state_age * math.pi * 6.0)
            sy = 1.0 + chew * 0.013
            sx = 1.0 - chew * 0.007
            bob = -abs(chew) * 1.3
        elif self.state == "sleep":
            breath = math.sin(t * 1.25) * 0.007
            sy = 1.0 + breath
            sx = 1.0 - breath * 0.4
        elif self.state == "wake":
            k = max(0.0, 1.0 - self.state_age / 0.8)
            rot = math.sin(self.state_age * 55.0) * 5.5 * k
            bob = -abs(math.sin(self.state_age * math.pi * 2.0)) * 4.0 * k
        elif self.state == "land":
            e = math.exp(-self.state_age * 9.0)
            squash = math.cos(self.state_age * 24.0) * e
            sx = 1.0 + 0.22 * squash
            sy = 1.0 - 0.22 * squash
            rot = math.sin(self.state_age * 34.0) * 3.0 * e
        elif self.state == "drag":
            rot = max(-12.0, min(12.0, self.drag_vx * 0.012))
            sx = 1.0 + min(0.03, abs(self.drag_vx) / 40000.0)
        elif self.state == "fall":
            rot = max(-14.0, min(14.0, self.vx * 0.014))
            sy = 1.0 - max(-0.03, min(0.03, self.vy / 30000.0))
        return pose, facing, sx, sy, rot, bob

    def _draw_pet(self, p: QPainter) -> None:
        pose, facing, sx, sy, rot, bob = self._visual()
        p.save()
        p.translate(self.feet_local_x, self.ground_local + bob)
        p.rotate(rot)
        p.scale(facing * sx, sy)
        p.translate(-DISPLAY_PX / 2.0, -self.assets.ground_y * self.assets.scale)
        p.drawPixmap(0, 0, self.assets.pixmap(pose))
        p.restore()

    def _draw_puffs(self, p: QPainter) -> None:
        p.setPen(Qt.PenStyle.NoPen)
        for puff in self.puffs:
            alpha = int(90 * max(0.0, 1.0 - puff.age / puff.life))
            if alpha <= 0:
                continue
            color = QColor(puff.color)
            color.setAlpha(alpha)
            p.setBrush(color)
            p.drawEllipse(
                QPointF(self.feet_local_x + puff.x, self.ground_local + puff.y),
                puff.size,
                puff.size,
            )

    def _head_window_point(self) -> QPointF:
        pose = self._pose()
        hx, hy = self.assets.head_point(pose)
        return QPointF(
            self.canvas_x + hx * self.assets.scale,
            self.canvas_y + hy * self.assets.scale,
        )

    def _draw_zzz(self, p: QPainter) -> None:
        head = self._head_window_point()
        font = QFont("Segoe UI", 8)
        font.setItalic(True)
        font.setBold(True)
        for i in range(3):
            phase = (self.anim_time * 0.42 + i * 0.31) % 1.0
            alpha = int(170 * (1.0 - phase))
            if alpha <= 0:
                continue
            font.setPointSizeF(7.0 + phase * 6.5)
            p.setFont(font)
            p.setPen(QColor(92, 116, 134, alpha))
            x = head.x() + 48 + phase * 34 + i * 5
            y = head.y() - 6 - phase * 54
            p.drawText(QPointF(x, y), "Z")

    def _draw_bubble(self, p: QPainter) -> None:
        if self.bubble is None:
            return
        head = self._head_window_point()
        screen = self.screen_now or QGuiApplication.primaryScreen()
        full = screen.geometry()
        left_limit = max(6.0, full.left() - self.pos().x() + 8)
        right_limit = min(WIN_W - 6.0, full.right() - self.pos().x() - 8)
        self.bubble.paint(p, head.x(), head.y() - 2, WIN_W, left_limit, right_limit)

    # ------------------------------------------------------------ test hook

    def handle_command(self, cmd: dict) -> dict:
        action = str(cmd.get("cmd", "state")).lower()
        if action == "state":
            return self._state_payload()
        if action == "feed":
            self.feed()
            return {"ok": True, "state": self.state}
        if action == "sleep":
            self._enter_sleep(manual=True)
            return {"ok": True, "state": self.state}
        if action == "wake":
            self._wake(manual=True, quip=True)
            return {"ok": True, "state": self.state}
        if action == "toggle_sleep":
            self.toggle_sleep()
            return {"ok": True, "state": self.state}
        if action == "walk":
            direction = cmd.get("dir")
            self._begin_walk(int(direction) if direction in (-1, 1) else None, new_target=True)
            return {"ok": True, "state": self.state}
        if action == "warp":
            left, right, _ = self._screen_bounds()
            self.pet_x = max(left, min(right, float(cmd.get("x", self.pet_x))))
            self.ground_now, self.screen_now = self._ground_info(self.pet_x, 200)
            self.pet_y = float(self.ground_now)
            self._set_state("idle")
            self.idle_until = time.monotonic() + 3600.0
            self._apply_position()
            return {"ok": True, "x": self.pet_x, "y": self.pet_y}
        if action == "walk_to":
            left, right, _ = self._screen_bounds()
            target = max(left, min(right, float(cmd.get("x", self.pet_x))))
            direction = 1 if target >= self.pet_x else -1
            self.facing = direction
            self.walk_speed = float(cmd.get("speed", 72.0))
            self.cur_speed = 6.0
            self.walk_target = target
            self.walk_phase = 0.0
            self.next_decision = time.monotonic() + 4.0
            self._set_state("walk")
            return {"ok": True, "target": target, "facing": self.facing}
        if action == "poke":
            self._set_state("happy", 1.35)
            self._show_bubble(brain.pick(brain.POKE_QUIPS), ttl=2.4)
            return {"ok": True, "state": self.state}
        if action == "copy":
            QApplication.clipboard().setText(str(cmd.get("text", "")))
            return {"ok": True}
        if action == "tray_menu":
            rect = self.tray.geometry()
            pos = rect.center() if rect.isValid() and not rect.isEmpty() else QCursor.pos()
            self.tray_menu.popup(pos)
            return {"ok": True, "tray": [rect.x(), rect.y(), rect.width(), rect.height()]}
        if action == "quit":
            self._quitting = True
            QTimer.singleShot(120, self.quit_app)
            return {"ok": True}
        return {"ok": False, "error": f"unknown command {action}"}

    def _state_payload(self) -> dict:
        rect = self.tray.geometry()
        try:
            idle = win32.idle_seconds()
        except Exception:  # noqa: BLE001
            idle = 0.0
        return {
            "ok": True,
            "state": self.state,
            "pose": self._pose(),
            "x": round(self.pet_x, 1),
            "y": round(self.pet_y, 1),
            "ground": self.ground_now,
            "facing": self.facing,
            "bubble": self.bubble.text if self.bubble else "",
            "bubble_snippet": self.bubble_snippet if self.bubble else "",
            "bubble_kind": self._last_reaction_kind,
            "tray": [rect.x(), rect.y(), rect.width(), rect.height()],
            "tray_visible": self.tray.isVisible(),
            "hwnd": self._hwnd,
            "click_through": self._click_through,
            "over_pet": self._over_pet,
            "idle_secs": round(idle, 2),
            "manual_sleep": self.manual_sleep,
            "pending_clip": bool(self.pending_clip),
            "pending_feed": self.pending_feed,
            "wx": self.pos().x(),
            "wy": self.pos().y(),
            "screen": self.screen_now.name() if self.screen_now else "",
        }
