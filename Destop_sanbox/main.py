import sys
import json
from pathlib import Path

from PySide6.QtCore import Qt, QPoint, QTimer, QRect
from PySide6.QtGui import QPainter, QPixmap, QColor, QPen, QShortcut, QKeySequence
from PySide6.QtWidgets import QApplication, QWidget, QLabel, QPushButton, QHBoxLayout, QVBoxLayout

TILE = 32
WORLD_FILE = Path(__file__).resolve().parent / "elanore_world.json"
MATERIALS = {
    "Rumput": (QColor("#78b83f"), QColor("#4f8e2c")),
    "Tanah": (QColor("#9a6336"), QColor("#704322")),
    "Batu": (QColor("#a7adb4"), QColor("#777f88")),
    "Kayu": (QColor("#b98249"), QColor("#80512d")),
}


class DesktopBlocks(QWidget):
    """Full-screen transparent desktop overlay. F8 toggles build mode."""
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Elanore Desktop Blocks")
        self.setWindowFlags(
            Qt.WindowType.FramelessWindowHint
            | Qt.WindowType.WindowStaysOnTopHint
            | Qt.WindowType.Tool
        )
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)
        self.setAttribute(Qt.WidgetAttribute.WA_ShowWithoutActivating)
        self.blocks = {}
        self.material = "Rumput"
        self.build_mode = True
        self.screen_geo = QApplication.primaryScreen().geometry()
        self.setGeometry(self.screen_geo)
        self.load_blocks()
        self.setFocusPolicy(Qt.FocusPolicy.StrongFocus)
        self.setMouseTracking(True)
        self.shortcut = QShortcut(QKeySequence("F8"), self)
        self.shortcut.setContext(Qt.ShortcutContext.ApplicationShortcut)
        self.shortcut.activated.connect(self.toggle_build_mode)
        self.apply_click_mode()

    def apply_click_mode(self):
        # In normal mode, allow mouse clicks to pass through to desktop/apps.
        # In build mode, this overlay receives clicks to place/remove blocks.
        try:
            import ctypes
            hwnd = int(self.winId())
            GWL_EXSTYLE = -20
            WS_EX_TRANSPARENT = 0x00000020
            WS_EX_LAYERED = 0x00080000
            get_long = ctypes.windll.user32.GetWindowLongW
            set_long = ctypes.windll.user32.SetWindowLongW
            style = get_long(hwnd, GWL_EXSTYLE)
            style |= WS_EX_LAYERED
            if self.build_mode:
                style &= ~WS_EX_TRANSPARENT
            else:
                style |= WS_EX_TRANSPARENT
            set_long(hwnd, GWL_EXSTYLE, style)
            self.update()
        except Exception as exc:
            print("Catatan mode klik desktop:", exc)

    def toggle_build_mode(self):
        self.build_mode = not self.build_mode
        self.apply_click_mode()
        if self.build_mode:
            print("MODE MEMBANGUN: aktif — klik kiri pasang, klik kanan hapus. F8 untuk selesai.")
        else:
            print("MODE DESKTOP: aktif — klik mouse diteruskan ke desktop/aplikasi. F8 untuk membangun lagi.")

    def load_blocks(self):
        try:
            data = json.loads(WORLD_FILE.read_text(encoding="utf-8"))
            self.blocks = {(int(b["x"]), int(b["y"])): b["type"] for b in data}
        except (OSError, ValueError, KeyError, TypeError):
            self.blocks = {}

    def save_blocks(self):
        data = [{"x": c, "y": r, "type": t} for (c, r), t in self.blocks.items()]
        WORLD_FILE.write_text(json.dumps(data, indent=2), encoding="utf-8")

    def paintEvent(self, event):
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing, False)
        for (c, r), kind in sorted(self.blocks.items(), key=lambda item: (item[0][1], item[0][0])):
            x, y = c * TILE, r * TILE
            top, side = MATERIALS.get(kind, MATERIALS["Rumput"])
            p.fillRect(x, y, TILE, TILE, side)
            p.fillRect(x, y, TILE, 8, top)
            p.setPen(QPen(QColor(20, 30, 20, 130), 1))
            p.drawRect(x, y, TILE - 1, TILE - 1)
        p.end()

    def mousePressEvent(self, event):
        if not self.build_mode:
            return
        pos = event.position().toPoint()
        key = (pos.x() // TILE, pos.y() // TILE)
        if event.button() == Qt.MouseButton.LeftButton:
            self.blocks[key] = self.material
            self.save_blocks()
            self.update()
        elif event.button() == Qt.MouseButton.RightButton:
            self.blocks.pop(key, None)
            self.save_blocks()
            self.update()

    def collides(self, rect):
        # Pet coordinates are screen coordinates; overlay origin can be nonzero.
        origin = self.screen_geo.topLeft()
        local_rect = QRect(rect.x() - origin.x(), rect.y() - origin.y(), rect.width(), rect.height())
        for (c, r), _kind in self.blocks.items():
            block = QRect(c * TILE, r * TILE, TILE, TILE)
            if local_rect.intersects(block):
                return QRect(block.x() + origin.x(), block.y() + origin.y(), TILE, TILE)
        return None

    def block_items_screen(self):
        origin = self.screen_geo.topLeft()
        return [(QRect(c*TILE+origin.x(), r*TILE+origin.y(), TILE, TILE), kind)
                for (c, r), kind in self.blocks.items()]


class BlockEditor(QWidget):
    def __init__(self, layer):
        super().__init__()
        self.layer = layer
        self.setWindowTitle("Sandbox controls")
        self.setWindowFlags(Qt.WindowType.WindowStaysOnTopHint | Qt.WindowType.Tool)
        self.setFixedSize(300, 112)
        self.setStyleSheet("""
            QWidget { background: #f4f7f5; color: #203020; }
            QPushButton { padding: 5px; border: 1px solid #b5c5b5; border-radius: 4px; background: white; }
            QPushButton:checked { background: #cde8b5; border: 2px solid #4f8e2c; }
        """)
        root = QVBoxLayout(self)
        root.addWidget(QLabel("ELANORE SANDBOX 2D  •  F8: mode desktop/bangun"))
        row = QHBoxLayout()
        self.buttons = []
        for name in MATERIALS:
            btn = QPushButton(name)
            btn.setCheckable(True)
            btn.setChecked(name == "Rumput")
            btn.clicked.connect(lambda checked=False, n=name: self.choose(n))
            row.addWidget(btn)
            self.buttons.append(btn)
        root.addLayout(row)
        root.addWidget(QLabel("Mode bangun: kiri pasang, kanan hapus | F8: klik-tembus"))
        self.choose("Rumput")

    def choose(self, name):
        self.layer.material = name
        for btn in self.buttons:
            btn.setChecked(btn.text() == name)


class DesktopPet(QWidget):
    def __init__(self, layer):
        super().__init__()
        self.layer = layer
        self.setWindowTitle("Elanore Desktop Pet")
        self.setWindowFlags(Qt.WindowType.FramelessWindowHint | Qt.WindowType.WindowStaysOnTopHint)
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)
        self.setAttribute(Qt.WidgetAttribute.WA_ShowWithoutActivating)
        self.project_dir = Path(__file__).resolve().parent
        self.frames = {"right": self.load_frames("walk_right", 12), "left": self.load_frames("walk_left", 12)}
        self.pickup_frames = self.load_frames("picked_up", 8)
        self.resize(128, 128)
        self.area = QApplication.primaryScreen().availableGeometry()
        self.x = float(self.area.left() + 100)
        self.ground_y = float(self.area.bottom() - self.height() + 1)
        self.x_min = self.area.left()
        self.x_max = self.area.right() - self.width() + 1
        self.y = self.ground_y
        self.speed_x, self.direction = 1.5, 1
        self.velocity_y, self.gravity = 0.0, 0.65
        self.dragging = False
        self.drag_offset = QPoint()
        self.frame_index = self.frame_elapsed = 0
        self.paused_by_click = False
        self.pickup_frame_index = self.pickup_elapsed = 0
        self.timer = QTimer(self)
        self.timer.timeout.connect(self.update_physics)
        self.timer.start(16)
        self.resume_timer = QTimer(self)
        self.resume_timer.setSingleShot(True)
        self.resume_timer.timeout.connect(self.resume_walking)

    def load_frames(self, folder_name, count):
        folder = self.project_dir / "assets" / folder_name
        frames = []
        for i in range(1, count + 1):
            path = folder / f"{folder_name}_{i:02d}.png"
            pixmap = QPixmap(str(path))
            if not pixmap.isNull():
                frames.append(pixmap)
            else:
                print(f"WARNING: sprite tidak ditemukan: {path}")
        print(f"{folder_name}: {len(frames)}/{count} frame dimuat")
        return frames

    def current_frame(self):
        if self.dragging and self.pickup_frames:
            return self.pickup_frames[self.pickup_frame_index % len(self.pickup_frames)]
        frames = self.frames["right" if self.direction > 0 else "left"]
        return frames[self.frame_index % len(frames)] if frames else None

    def update_physics(self):
        if self.dragging:
            self.pickup_elapsed += 16
            if self.pickup_elapsed >= 100:
                self.pickup_elapsed = 0
                if self.pickup_frames:
                    self.pickup_frame_index = (self.pickup_frame_index + 1) % len(self.pickup_frames)
            self.update()
            return
        if self.paused_by_click:
            return

        proposed_x = self.x + self.speed_x * self.direction
        if proposed_x >= self.x_max:
            proposed_x = float(self.x_max); self.direction = -1; self.frame_index = self.frame_elapsed = 0
        elif proposed_x <= self.x_min:
            proposed_x = float(self.x_min); self.direction = 1; self.frame_index = self.frame_elapsed = 0

        # Stop at side of a block and turn around.
        next_rect = QRect(round(proposed_x), round(self.y), self.width(), self.height())
        hit = self.layer.collides(next_rect)
        if hit:
            if self.direction > 0:
                self.x = float(hit.left() - self.width())
            else:
                self.x = float(hit.right() + 1)
            self.direction *= -1
            self.frame_index = self.frame_elapsed = 0
        else:
            self.x = proposed_x

        current_rect = QRect(round(self.x), round(self.y), self.width(), self.height())
        self.velocity_y += self.gravity
        proposed_y = self.y + self.velocity_y
        next_rect_y = QRect(round(self.x), round(proposed_y), self.width(), self.height())
        if self.velocity_y >= 0:
            for block, _kind in self.layer.block_items_screen():
                if current_rect.right() >= block.left() and current_rect.left() <= block.right():
                    if current_rect.bottom() <= block.top() and next_rect_y.bottom() >= block.top():
                        proposed_y = float(block.top() - self.height())
                        self.velocity_y = 0.0
                        break
        if proposed_y >= self.ground_y:
            proposed_y = self.ground_y
            self.velocity_y = 0.0
        self.y = proposed_y

        self.frame_elapsed += 16
        if self.frame_elapsed >= 75:
            self.frame_elapsed = 0
            frames = self.frames["right" if self.direction > 0 else "left"]
            if frames:
                self.frame_index = (self.frame_index + 1) % len(frames)
        self.move(round(self.x), round(self.y))
        self.update()

    def resume_walking(self):
        self.paused_by_click = False
        self.frame_index = self.frame_elapsed = 0
        self.update()

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform)
        pixmap = self.current_frame()
        if pixmap:
            painter.drawPixmap(self.rect(), pixmap)
        else:
            painter.setBrush(QColor("#91C8FF")); painter.setPen(Qt.PenStyle.NoPen)
            painter.drawRoundedRect(10, 10, 108, 108, 20, 20)
            painter.setPen(QColor("#17365D"))
            painter.drawText(self.rect(), Qt.AlignmentFlag.AlignCenter, "ELANORE")

    def mousePressEvent(self, event):
        if event.button() == Qt.MouseButton.LeftButton:
            self.dragging = True
            self.resume_timer.stop()
            self.paused_by_click = True
            self.pickup_frame_index = self.pickup_elapsed = 0
            self.drag_offset = event.globalPosition().toPoint() - self.frameGeometry().topLeft()
            event.accept()

    def mouseMoveEvent(self, event):
        if self.dragging and (event.buttons() & Qt.MouseButton.LeftButton):
            pos = event.globalPosition().toPoint() - self.drag_offset
            self.x, self.y = float(pos.x()), float(pos.y())
            self.move(pos)
            event.accept()

    def mouseReleaseEvent(self, event):
        if event.button() == Qt.MouseButton.LeftButton:
            self.dragging = False
            self.pickup_frame_index = 0
            self.paused_by_click = False
            self.velocity_y = max(self.velocity_y, 0.0)
            self.move(round(self.x), round(self.y))
            event.accept()


def main():
    app = QApplication(sys.argv)
    layer = DesktopBlocks()
    editor = BlockEditor(layer)
    pet = DesktopPet(layer)
    layer.show()
    layer.raise_()
    editor.move(20, 60)
    editor.show()
    pet.show()
    sys.exit(app.exec())


if __name__ == "__main__":
    main()
