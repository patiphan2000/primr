from collections.abc import Callable
from functools import lru_cache

from PySide6.QtCore import QLocale, QSize, Qt, Signal
from PySide6.QtGui import QDoubleValidator, QIcon, QIntValidator, QPixmap
from PySide6.QtWidgets import (
    QFrame,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QPushButton,
    QScrollArea,
    QVBoxLayout,
    QWidget,
)

from app.utils import resource_path

_C_LOCALE = QLocale.c()


@lru_cache(maxsize=32)
def _load_icon(path: str) -> QIcon:
    return QIcon(str(resource_path(path)))


@lru_cache(maxsize=32)
def _load_pixmap(path: str, size: int) -> QPixmap:
    return _load_icon(path).pixmap(size)


class ActionItemWidget(QFrame):
    delete_requested = Signal(object)

    def __init__(self, action: dict, parent=None):
        super().__init__(parent)
        self.action = action
        self._drag_start_pos = None

        self.setFrameShape(QFrame.Shape.StyledPanel)
        self.setObjectName("ActionItemWidget")
        
        root_layout = QHBoxLayout(self)
        root_layout.setContentsMargins(8, 5, 8, 5)

        content_layout = self._build_content_layout(action)
        root_layout.addLayout(content_layout, stretch=1)

        delete_btn = QPushButton()
        delete_btn.setObjectName("DeleteButton")
        delete_btn.setIcon(_load_icon("icons/delete-icon.png"))
        delete_btn.setIconSize(QSize(18, 18))
        delete_btn.setToolTip("Delete action")
        delete_btn.clicked.connect(lambda: self.delete_requested.emit(self))
        root_layout.addWidget(delete_btn)

    def _build_title_layout(self, action_type: str) -> QHBoxLayout:
        title_layout = QHBoxLayout()
        title_layout.setAlignment(Qt.AlignmentFlag.AlignLeft)

        icon_label = QLabel()
        icon_label.setPixmap(_load_pixmap(f"icons/{action_type}-icon.png", 24))
        title_layout.addWidget(icon_label)

        text_label = QLabel(action_type.capitalize())
        font = text_label.font()
        font.setPointSize(16)
        font.setBold(True)
        text_label.setFont(font)
        title_layout.addWidget(text_label)

        return title_layout

    def _make_line_edit(
        self,
        text: str,
        on_change: Callable[[str], None],
        max_width: int | None = None,
        validator=None,
    ) -> QLineEdit:
        edit = QLineEdit(text)
        if max_width is not None:
            edit.setMaximumWidth(max_width)
        if validator is not None:
            validator.setParent(edit)
            if isinstance(validator, QDoubleValidator):
                validator.setLocale(_C_LOCALE)
            edit.setValidator(validator)
        edit.textChanged.connect(on_change)
        return edit

    def _build_content_layout(self, action: dict) -> QVBoxLayout:
        layout = QVBoxLayout()
        layout.setSpacing(4)
        layout.setContentsMargins(0, 0, 0, 0)

        action_type = str(action.get("action", "unknown"))
        layout.addLayout(self._build_title_layout(action_type))

        match action_type:
            case "wait":
                duration = float(action.get("duration", 0.0))
                row = QHBoxLayout()
                row.addWidget(QLabel("Duration :"))
                row.addWidget(
                    self._make_line_edit(
                        str(duration),
                        self._on_wait_duration_changed,
                        max_width=150,
                        validator=QDoubleValidator(0.0, 10.0, 2),
                    )
                )
                row.addWidget(QLabel("seconds"))
                layout.addLayout(row)

            case "scroll":
                _, y_target = action.get("target", (0, 0))
                row = QHBoxLayout()
                row.addWidget(QLabel("Y Target :"))
                row.addWidget(
                    self._make_line_edit(
                        str(int(y_target)),
                        self._on_y_target_changed,
                        max_width=150,
                        validator=QIntValidator(0, 999999),
                    )
                )
                layout.addLayout(row)

            case "click":
                target_row = QHBoxLayout()
                target_row.addWidget(QLabel("Target :"))
                target_row.addWidget(QLabel(str(action.get("target", ""))))
                layout.addLayout(target_row)

                x_coord, y_coord = action.get("coords", (0, 0))
                coords_row = QHBoxLayout()
                coords_row.addWidget(QLabel("X :"))
                coords_row.addWidget(
                    self._make_line_edit(
                        str(int(x_coord)),
                        self._on_click_x_changed,
                        max_width=70,
                        validator=QIntValidator(0, 999999),
                    )
                )
                coords_row.addWidget(QLabel("Y :"))
                coords_row.addWidget(
                    self._make_line_edit(
                        str(int(y_coord)),
                        self._on_click_y_changed,
                        max_width=70,
                        validator=QIntValidator(0, 999999),
                    )
                )
                layout.addLayout(coords_row)

                wait_after = float(action.get("wait_after_click", 0.0))
                wait_row = QHBoxLayout()
                wait_row.addWidget(QLabel("Wait after click for :"))
                wait_row.addWidget(
                    self._make_line_edit(
                        str(wait_after),
                        self._on_click_wait_changed,
                        max_width=60,
                        validator=QDoubleValidator(0.0, 10.0, 2),
                    )
                )
                wait_row.addWidget(QLabel("seconds"))
                layout.addLayout(wait_row)

            case "input":
                row = QHBoxLayout()
                row.addWidget(QLabel("Text :"))
                row.addWidget(
                    self._make_line_edit(
                        str(action.get("text", "")),
                        self._on_input_text_changed,
                    )
                )
                layout.addLayout(row)

        layout.addStretch()
        return layout

    def _on_wait_duration_changed(self, text: str) -> None:
        try:
            self.action["duration"] = float(text)
        except ValueError:
            pass

    def _on_y_target_changed(self, text: str) -> None:
        if text:
            try:
                x_target, _ = self.action.get("target", (0, 0))
                self.action["target"] = (x_target, int(text))
            except ValueError:
                pass

    def _on_input_text_changed(self, text: str) -> None:
        self.action["text"] = text

    def _on_click_x_changed(self, text: str) -> None:
        if text:
            try:
                _, y = self.action.get("coords", (0, 0))
                self.action["coords"] = (int(text), y)
            except ValueError:
                pass

    def _on_click_y_changed(self, text: str) -> None:
        if text:
            try:
                x, _ = self.action.get("coords", (0, 0))
                self.action["coords"] = (x, int(text))
            except ValueError:
                pass

    def _on_click_wait_changed(self, text: str) -> None:
        try:
            self.action["wait_after_click"] = float(text)
        except ValueError:
            pass

class ActionListWidget(QScrollArea):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWidgetResizable(True)

        self._container = QWidget()
        self._container.setAcceptDrops(True)
        self._layout = QVBoxLayout(self._container)
        self._layout.addStretch()
        self.setWidget(self._container)

    def set_actions(self, actions: list[dict]):
        while self._layout.count() > 1:
            item = self._layout.takeAt(0)
            if item.widget(): # type: ignore
                item.widget().deleteLater() # type: ignore

        for action in actions:
            item_widget = ActionItemWidget(action, self._container)
            item_widget.delete_requested.connect(self._remove_action_item)
            self._layout.insertWidget(self._layout.count() - 1, item_widget)

    def get_actions(self) -> list[dict]:
        return [
            self._layout.itemAt(i).widget().action # type: ignore
            for i in range(self._layout.count() - 1)
        ]

    def _remove_action_item(self, item_widget: ActionItemWidget):
        self._layout.removeWidget(item_widget)
        item_widget.deleteLater()
        