import sys
import json
from pathlib import Path

from PySide6.QtCore import Qt, QRect
from PySide6.QtGui import QPainter, QColor, QPen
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


class GridWorld(QWidget):
    """A visible desktop-sized grid canvas: place blocks in fixed cells."""
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Desktop Grid World")
        self.setWindowFlags(
            Qt.WindowType.FramelessWindowHint
            | Qt.WindowType.WindowStaysOnTopHint
            | Qt.WindowType.Tool
        )
        self.setAttribute(Qt.WidgetAttribute.WA_ShowWithoutActivating)
        self.setAutoFillBackground(False)
        self.screen = QApplication.primaryScreen().geometry()
        self.setGeometry(self.screen)
        self.blocks = {}
        self.material = "Rumput"
        self.load_world()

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
            print("Tidak bisa menyimpan dunia:", exc)

    def paintEvent(self, event):
        p = QPainter(self)
        # Background imitates a simple sky/grass world; this avoids a transparent
        # click-through issue while validating the grid/build mechanic first.
        p.fillRect(self.rect(), QColor("#eaf2f8"))
        ground_y = int(self.height() * 0.72)
        p.fillRect(0, ground_y, self.width(), self.height() - ground_y, QColor("#d8e8c8"))

        p.setPen(QPen(QColor(120, 140, 150, 65), 1))
        for x in range(0, self.width(), TILE):
            p.drawLine(x, 0, x, self.height())
        for y in range(0, self.height(), TILE):
            p.drawLine(0, y, self.width(), y)

        for (col, row), kind in sorted(self.blocks.items(), key=lambda item: (item[0][1], item[0][0])):
            x, y = col * TILE, row * TILE
            top, side = COLORS.get(kind, COLORS["Rumput"])
            p.fillRect(QRect(x + 1, y + 1, TILE - 2, TILE - 2), side)
            p.fillRect(QRect(x + 1, y + 1, TILE - 2, 9), top)
            p.setPen(QPen(QColor(30, 40, 30, 150), 1))
            p.drawRect(x + 1, y + 1, TILE - 2, TILE - 2)
        p.end()

    def mousePressEvent(self, event):
        pos = event.position().toPoint()
        key = (pos.x() // TILE, pos.y() // TILE)
        if event.button() == Qt.MouseButton.LeftButton:
            self.blocks[key] = self.material
            self.save_world()
            self.update()
        elif event.button() == Qt.MouseButton.RightButton:
            self.blocks.pop(key, None)
            self.save_world()
            self.update()


class Controls(QMainWindow):
    def __init__(self, world):
        super().__init__()
        self.world = world
        self.setWindowTitle("Block controls")
        self.setWindowFlags(Qt.WindowType.WindowStaysOnTopHint | Qt.WindowType.Tool)
        self.setFixedSize(360, 125)
        self.setStyleSheet("""
            QMainWindow, QWidget { background: #f4f7f5; color: #203020; }
            QPushButton { padding: 6px; border: 1px solid #b5c5b5; border-radius: 4px; background: white; }
            QPushButton:checked { background: #cde8b5; border: 2px solid #4f8e2c; }
        """)
        root = QWidget()
        layout = QVBoxLayout(root)
        layout.addWidget(QLabel("DESKTOP GRID WORLD — TEST V0.1"))
        row = QHBoxLayout()
        self.buttons = []
        for material in COLORS:
            btn = QPushButton(material)
            btn.setCheckable(True)
            btn.setChecked(material == "Rumput")
            btn.clicked.connect(lambda checked=False, name=material: self.choose(name))
            row.addWidget(btn)
            self.buttons.append(btn)
        layout.addLayout(row)
        layout.addWidget(QLabel("Klik kiri: pasang blok di petak • Klik kanan: hapus blok"))
        self.setCentralWidget(root)
        self.choose("Rumput")

    def choose(self, material):
        self.world.material = material
        for btn in self.buttons:
            btn.setChecked(btn.text() == material)


def main():
    app = QApplication(sys.argv)
    world = GridWorld()
    controls = Controls(world)
    world.show()
    controls.move(20, 60)
    controls.show()
    sys.exit(app.exec())


if __name__ == "__main__":
    main()
