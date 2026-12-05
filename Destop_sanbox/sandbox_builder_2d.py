import sys, json
from pathlib import Path
from PySide6.QtCore import Qt, QPoint
from PySide6.QtGui import QPainter, QColor, QPen, QFont
from PySide6.QtWidgets import QApplication, QWidget, QMainWindow, QVBoxLayout, QHBoxLayout, QPushButton, QLabel, QFileDialog, QMessageBox

TILE = 32
COLORS = {
    'Rumput': (QColor('#78b83f'), QColor('#4f8e2c')),
    'Tanah': (QColor('#9a6336'), QColor('#704322')),
    'Batu': (QColor('#a7adb4'), QColor('#777f88')),
    'Kayu': (QColor('#b98249'), QColor('#80512d')),
}

class WorldCanvas(QWidget):
    def __init__(self):
        super().__init__()
        self.setMinimumSize(760, 500)
        self.blocks = {}  # (col,row) -> material
        self.material = 'Rumput'
        self.grid_visible = True
        self.setMouseTracking(True)

    def paintEvent(self, event):
        p = QPainter(self)
        p.fillRect(self.rect(), QColor('#eaf2f8'))
        # soft sky and ground guide
        p.fillRect(0, int(self.height()*0.72), self.width(), int(self.height()*0.28), QColor('#d8e8c8'))
        if self.grid_visible:
            p.setPen(QPen(QColor(120, 140, 150, 55), 1))
            for x in range(0, self.width(), TILE): p.drawLine(x, 0, x, self.height())
            for y in range(0, self.height(), TILE): p.drawLine(0, y, self.width(), y)
        for (c, r), kind in sorted(self.blocks.items(), key=lambda item: (item[0][1], item[0][0])):
            x, y = c*TILE, r*TILE
            top, side = COLORS.get(kind, COLORS['Rumput'])
            p.fillRect(x+1, y+1, TILE-2, TILE-2, side)
            p.fillRect(x+1, y+1, TILE-2, 8, top)
            # pixel details
            p.setPen(Qt.PenStyle.NoPen)
            p.setBrush(top.lighter(115))
            p.drawRect(x+5, y+3, 5, 3)
            p.drawRect(x+19, y+4, 4, 3)
            p.setBrush(side.darker(112))
            p.drawRect(x+7, y+15, 4, 4)
            p.drawRect(x+22, y+23, 5, 4)
            p.setPen(QPen(QColor(30, 40, 30, 100), 1))
            p.drawRect(x+1, y+1, TILE-2, TILE-2)
        p.end()

    def mousePressEvent(self, event):
        c, r = int(event.position().x()) // TILE, int(event.position().y()) // TILE
        key = (c, r)
        if event.button() == Qt.MouseButton.LeftButton:
            self.blocks[key] = self.material
            self.update()
        elif event.button() == Qt.MouseButton.RightButton:
            self.blocks.pop(key, None)
            self.update()

    def save_world(self):
        path, _ = QFileDialog.getSaveFileName(self, 'Simpan dunia', 'elanore_world.json', 'World JSON (*.json)')
        if path:
            data = [{'x': c, 'y': r, 'type': t} for (c, r), t in self.blocks.items()]
            Path(path).write_text(json.dumps(data, indent=2), encoding='utf-8')

    def load_world(self):
        path, _ = QFileDialog.getOpenFileName(self, 'Muat dunia', '', 'World JSON (*.json)')
        if path:
            try:
                data = json.loads(Path(path).read_text(encoding='utf-8'))
                self.blocks = {(int(b['x']), int(b['y'])): b['type'] for b in data}
                self.update()
            except Exception as e:
                QMessageBox.warning(self, 'Gagal memuat', f'File dunia tidak bisa dibaca:\n{e}')

class Builder(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle('Elanore Sandbox 2D — Block Builder')
        self.resize(1000, 700)
        root = QWidget(); layout = QVBoxLayout(root)
        bar = QHBoxLayout()
        title = QLabel('🌱 ELANORE SANDBOX 2D')
        title.setFont(QFont('Segoe UI', 11, QFont.Weight.Bold))
        bar.addWidget(title)
        bar.addSpacing(12)
        bar.addWidget(QLabel('Blok:'))
        self.canvas = WorldCanvas()
        for kind in COLORS:
            btn = QPushButton(kind)
            btn.clicked.connect(lambda checked=False, k=kind: self.choose(k))
            bar.addWidget(btn)
        save = QPushButton('Simpan dunia'); save.clicked.connect(self.canvas.save_world); bar.addWidget(save)
        load = QPushButton('Muat dunia'); load.clicked.connect(self.canvas.load_world); bar.addWidget(load)
        grid = QPushButton('Tampilkan/sembunyikan grid'); grid.clicked.connect(self.toggle_grid); bar.addWidget(grid)
        layout.addLayout(bar)
        layout.addWidget(self.canvas, 1)
        hint = QLabel('Klik kiri: pasang blok  •  Klik kanan: hapus blok  •  Pilih material di atas  •  Dunia ini terpisah dari Elanore Pet')
        hint.setStyleSheet('color:#44515a; padding:5px;')
        layout.addWidget(hint)
        self.setCentralWidget(root)
        self.choose('Rumput')

    def choose(self, kind):
        self.canvas.material = kind
        self.statusBar().showMessage(f'Blok terpilih: {kind}')

    def toggle_grid(self):
        self.canvas.grid_visible = not self.canvas.grid_visible
        self.canvas.update()

if __name__ == '__main__':
    app = QApplication(sys.argv)
    win = Builder(); win.show()
    sys.exit(app.exec())
