import math
import random
from functools import lru_cache
from pathlib import Path

from PySide6.QtCore import QSize, Qt, QTimer
from PySide6.QtGui import QIcon
from PySide6.QtWidgets import QHBoxLayout, QLabel, QPushButton, QVBoxLayout, QWidget

from app.utils import resource_path


@lru_cache(maxsize=32)
def _load_icon(path: str) -> QIcon:
    return QIcon(str(resource_path(path)))

EXCLUDED_ICONS = ("app", "delete", "add-circle")


class LoadingPage(QWidget):
    def __init__(self, on_cancel=None, parent=None):
        super().__init__(parent)
        self._phase = 0.0
        self._labels: list[QLabel] = []

        layout = QVBoxLayout(self)
        layout.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.setSpacing(12)

        icons_row = QHBoxLayout()
        icons_row.setAlignment(Qt.AlignmentFlag.AlignCenter)
        icons_row.setSpacing(14)

        for _ in range(4):
            slot = QWidget()
            slot.setFixedSize(56, 80)

            lbl = QLabel(slot)
            lbl.setFixedSize(40, 40)
            lbl.setAlignment(Qt.AlignmentFlag.AlignCenter)
            lbl.move(8, 34)

            self._labels.append(lbl)
            icons_row.addWidget(slot)

        self.status_label = QLabel("Loading...")
        self.status_label.setAlignment(Qt.AlignmentFlag.AlignCenter)

        self.cancel_btn = QPushButton("Cancel")
        self.cancel_btn.setFixedWidth(120)
        if on_cancel:
            self.cancel_btn.clicked.connect(on_cancel)

        layout.addLayout(icons_row)
        layout.addWidget(self.status_label)
        layout.addWidget(self.cancel_btn, alignment=Qt.AlignmentFlag.AlignCenter)

        self._timer = QTimer(self)
        self._timer.setInterval(30)
        self._timer.timeout.connect(self._tick)

    def start(self, text: str = "Loading...", show_cancel: bool = True):
        icons_dir = Path(resource_path("icons"))
        paths = [
            f"icons/{p.name}"
            for p in icons_dir.iterdir()
            if p.suffix.lower() in {".svg", ".png", ".ico"}
            and not any(ex in p.stem.lower() for ex in EXCLUDED_ICONS)
        ]
        chosen = random.sample(paths, 4) if len(paths) >= 4 else random.choices(paths, k=4)
        for lbl, path in zip(self._labels, chosen):
            lbl.setPixmap(_load_icon(path).pixmap(QSize(40, 40)))

        self._phase = 0.0
        self.status_label.setText(text)
        self.cancel_btn.setVisible(show_cancel)
        self.cancel_btn.setEnabled(True)
        self._tick()
        self._timer.start()

    def set_status(self, text: str):
        self.status_label.setText(text)

    def stop(self):
        self._timer.stop()

    def _tick(self):
        stagger = 0.85
        pulse_len = 2 * math.pi
        cycle_len = (len(self._labels) - 1) * stagger + pulse_len + 3.0  # 3.0 ≈ 0.5s pause

        self._phase = (self._phase + 0.18) % cycle_len
        for i, lbl in enumerate(self._labels):
            t = self._phase - i * stagger
            lift = 0.5 * (1 - math.cos(t)) if 0.0 <= t <= pulse_len else 0.0
            y = int(34 - 22 * lift)
            lbl.move(8, y)