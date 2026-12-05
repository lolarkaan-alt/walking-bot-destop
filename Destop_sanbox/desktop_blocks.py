import sys
import json
from pathlib import Path

from PySide6.QtCore import Qt, QRect, QTimer
from PySide6.QtGui import QPainter, QColor, QPen, QShortcut, QKeySequence
from PySide6.QtWidgets import (
    QApplication, QWidget, QLabel, QPushButton, QHBoxLayout, QVBoxLayout,
    QMainWindow
)

TILE = 32
SAVE_FILE = Path(__file__).resolve().parent / "elanore_world.json"
COLORS = {
    "Rumput": (QColor("#78b83f"), QColor("#4f8e2c")),
    "Tanah": (QColor("#9a6336"), QColor("#704322")),
    "Batu": (QColor("#a7adb4"), QColor("#777f88")),
    "Kayu": (QColor("#b98249"), QColor("#80512d")),
}


class DesktopBlockLayer(QWidget):
    """Desktop overlay for block placement. Press B to toggle build mode."""
    def __init__(self):
        super().__init__()
        screen = QApplication.primaryScreen().geometry()
        self.setGeometry(screen)
        self.setWindowTitle("Desktop Block Layer")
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
        self.load_world()
        self.setFocusPolicy(Qt.FocusPolicy.StrongFocus)
        self.setMouseTracking(True)
        self.mode_timer = QTimer(self)
        self.mode_timer.timeout.connect(self.ensure_key_focus)
        self.mode_timer.start(250)

    def ensure_key_focus(self):
        # Key B is received while the control panel or overlay is focused.
        # Avoid repeatedly stealing focus from other apps.
        pass

    def keyPressEvent(self, event):
        if event.key() == Qt.Key.Key_B:
            self.build_mode = not self.build_mode
            print("Mode bangun aktif" if self.build_mode else "Mode bangun nonaktif")
            self.update()
            event.accept()
        else:
            super().keyPressEvent(event)

    def load_world(self):
        try:
            data = json.loads(SAVE_FILE.read_text(encoding="utf-8"))
            self.blocks = {(int(b["x"]), int(b["y"])): b["type"] for b in data}
        except (OSError, ValueError, KeyError, TypeError):
            self.blocks = {}

    def save_world(self):
        data = [{"x": x, "y": y, "type": kind} for (x, y), kind in self.blocks.items()]
        try:
            SAVE_FILE.write_text(json.dumps(data, indent=2), encoding="utf-8")
        except OSError as exc:
            print("Gagal menyimpan dunia:", exc)

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing, False)
        for (col, row), kind in sorted(self.blocks.items(), key=lambda item: (item[0][1], item[0][0])):
            x, y = col * TILE, row * TILE
            top, side = COLORS.get(kind, COLORS["Rumput"])
            painter.fillRect(QRect(x, y, TILE, TILE), side)
            if kind == "Rumput":
                painter.fillRect(QRect(x, y, TILE, 9), top)
                painter.setPen(Qt.PenStyle.NoPen)
                painter.setBrush(top.lighter(115))
                painter.drawRect(x + 5, y + 2, 5, 3)
                painter.drawRect(x + 19, y + 4, 4, 3)
            else:
                painter.setPen(Qt.PenStyle.NoPen)
                painter.setBrush(top)
                painter.drawRect(x + 3, y + 3, 5, 4)
                painter.drawRect(x + 20, y + 18, 4, 5)
            painter.setPen(QPen(QColor(30, 40, 30, 150), 1))
            painter.drawRect(x, y, TILE - 1, TILE - 1)
        painter.end()

    def mousePressEvent(self, event):
        pos = event.position().toPoint()
        key = (pos.x() // TILE, pos.y() // TILE)
        if event.button() == Qt.MouseButton.LeftButton and self.build_mode:
            self.blocks[key] = self.material
            self.save_world()
            self.update()
        elif event.button() == Qt.MouseButton.RightButton and self.build_mode:
            self.blocks.pop(key, None)
            self.save_world()
            self.update()


class Controls(QMainWindow):
    def __init__(self, layer):
        super().__init__()
        self.layer = layer
        self.setWindowTitle("Block controls")
        self.setWindowFlags(Qt.WindowType.WindowStaysOnTopHint | Qt.WindowType.Tool)
        self.setFixedSize(360, 180)
        self.setStyleSheet("""
            QMainWindow, QWidget { background: #f4f7f5; color: #203020; }
            QPushButton { padding: 6px; border: 1px solid #b5c5b5; border-radius: 4px; background: white; }
            QPushButton:checked { background: #cde8b5; border: 2px solid #4f8e2c; }
        """)
        root = QWidget()
        layout = QVBoxLayout(root)
        layout.addWidget(QLabel("DESKTOP BLOCKS 2D — TEST V0.2"))
        row = QHBoxLayout()
        self.buttons = []
        for material in COLORS:
            button = QPushButton(material)
            button.setCheckable(True)
            button.setChecked(material == "Rumput")
            button.clicked.connect(lambda checked=False, name=material: self.choose(name))
            row.addWidget(button)
            self.buttons.append(button)
        layout.addLayout(row)
        layout.addWidget(QLabel("Klik kiri desktop: pasang blok"))
        layout.addWidget(QLabel("Tekan tombol B: aktif/nonaktif mode bangun"))
        layout.addWidget(QLabel("Klik kanan: tidak digunakan lagi"))
        self.setCentralWidget(root)
        self.choose("Rumput")
        self.shortcut = QShortcut(QKeySequence("B"), self)
        self.shortcut.setContext(Qt.ShortcutContext.ApplicationShortcut)
        self.shortcut.activated.connect(self.toggle_build_mode)

    def toggle_build_mode(self):
        self.layer.build_mode = not self.layer.build_mode
        state = "AKTIF" if self.layer.build_mode else "NONAKTIF"
        self.statusBar().showMessage(f"Mode bangun {state}", 3000)
        print(f"Mode bangun {state}")

    def choose(self, material):
        self.layer.material = material
        for button in self.buttons:
            button.setChecked(button.text() == material)


def main():
    app = QApplication(sys.argv)
    layer = DesktopBlockLayer()
    controls = Controls(layer)
    layer.show()
    controls.move(20, 60)
    controls.show()
    layer.setFocus()
    sys.exit(app.exec())


if __name__ == "__main__":
    main()
