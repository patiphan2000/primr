import os
import shutil

from PySide6.QtCore import Qt, Signal
from PySide6.QtWidgets import (
    QButtonGroup,
    QCheckBox,
    QFrame,
    QGroupBox,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QMainWindow,
    QMessageBox,
    QPushButton,
    QRadioButton,
    QSplitter,
    QStackedWidget,
    QToolButton,
    QVBoxLayout,
    QWidget,
)

from .action_list_widget import ActionListWidget
from .constants import ASPECT_RATIO_RESOLUTION
from .loading_page import LoadingPage
from .playback_widget import PlaybackWidget
from .worker import RecordWorker, ReRunWorker


class CollapsibleSection(QWidget):
    def __init__(self, title: str = "", collapsed: bool = False, parent=None):
        super().__init__(parent)

        self.toggle_btn = QToolButton(self)
        self.toggle_btn.setText(title)
        self.toggle_btn.setCheckable(True)
        self.toggle_btn.setChecked(not collapsed)
        self.toggle_btn.setToolButtonStyle(Qt.ToolButtonStyle.ToolButtonTextBesideIcon)
        self.toggle_btn.setArrowType(
            Qt.ArrowType.RightArrow if collapsed else Qt.ArrowType.DownArrow
        )
        self.toggle_btn.setStyleSheet("QToolButton { border: none; font-weight: bold; }")
        self.toggle_btn.toggled.connect(self._on_toggled)

        self.content_area = QWidget(self)
        self.content_layout = QVBoxLayout(self.content_area)
        self.content_layout.setContentsMargins(12, 0, 0, 0)
        self.content_area.setVisible(not collapsed)

        main_layout = QVBoxLayout(self)
        main_layout.setContentsMargins(0, 0, 0, 0)
        main_layout.setSpacing(2)
        main_layout.addWidget(self.toggle_btn)
        main_layout.addWidget(self.content_area)

    def add_widget(self, widget: QWidget):
        self.content_layout.addWidget(widget)
        
    def set_collapsed(self, collapsed: bool):
        self.toggle_btn.setChecked(not collapsed)
        
    def _on_toggled(self, checked: bool):
        self.toggle_btn.setArrowType(
            Qt.ArrowType.DownArrow if checked else Qt.ArrowType.RightArrow
        )
        self.content_area.setVisible(checked)


class RadioSettingGroup(QWidget):
    valueChanged = Signal(str)

    def __init__(self, options, default: str, validator=None, parent=None):
        super().__init__(parent)
        self._validator = validator  # Optional function returning True/False
        self._current_btn = None

        layout = QHBoxLayout(self)
        self._group = QButtonGroup(self)

        for option in options:
            btn = QRadioButton(option)
            if option == default:
                btn.setChecked(True)
                self._current_btn = btn
            self._group.addButton(btn)
            layout.addWidget(btn)

        self._group.buttonClicked.connect(self._on_button_clicked)

    @property
    def value(self) -> str:
        return self._current_btn.text() if self._current_btn else ""

    def _on_button_clicked(self, clicked_btn: QRadioButton):
        # Ignore clicks on the already-selected button
        if clicked_btn is self._current_btn:
            return

        # Ask validator if the change is allowed; revert if canceled
        if self._validator and not self._validator():
            if self._current_btn:
                self._current_btn.setChecked(True)  # Automatically unchecks clicked_btn
            return

        self._current_btn = clicked_btn
        self.valueChanged.emit(self.value)


class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("PRIMR")

        self.worker: RecordWorker | ReRunWorker | None = None
        self.recorded_actions: list[dict] = []
        self.last_temp_dir: str | None = None

        self.stack = QStackedWidget()
        self.setCentralWidget(self.stack)

        # --- Page 0: Main Setup UI ---
        setup_page = QWidget()
        setup_layout = QHBoxLayout(setup_page)

        splitter = QSplitter(Qt.Orientation.Horizontal)
        setup_layout.addWidget(splitter)

        # Left Panel
        left_panel = QWidget()
        left_panel.setMinimumWidth(520)
        left_layout = QVBoxLayout(left_panel)

        # ======= Collapsible START =======
        self.collapsible_setup = CollapsibleSection("Page & Window Settings", collapsed=False)

        # ===== URL =====
        url_section = QWidget()
        url_sec_layout = QHBoxLayout(url_section)
        url_label = QLabel("URL")
        self.url_text_field = QLineEdit("")
        self.url_text_field.setMinimumWidth(400)
        url_sec_layout.addWidget(url_label)
        url_sec_layout.addWidget(self.url_text_field)
        self.collapsible_setup.add_widget(url_section)

        # === Window Setting ===
        # === Aspect Ratio Setting ===
        self.aspect_ratio_setting = RadioSettingGroup(
            options=ASPECT_RATIO_RESOLUTION,
            default='4:3',
            validator=lambda: self.confirm_clear_actions('Aspect Ratio'),
        )
        self.collapsible_setup.add_widget(self.aspect_ratio_setting)

        # === Orientation Setting ===
        self.orientation_setting = RadioSettingGroup(
            options=['Landscape', 'Portrait'],
            default='Portrait',
            validator=lambda: self.confirm_clear_actions('Orientation'),
        )
        self.collapsible_setup.add_widget(self.orientation_setting)

        # # ===== Control Settings =====
        # box_layout = QVBoxLayout()
        # group_box = QGroupBox("Settings")

        # # === Record Setting ===
        # self.scroll_to_click_cb = QCheckBox("Scroll to Click")
        # self.scroll_to_click_cb.setChecked(True)
        # box_layout.addWidget(self.scroll_to_click_cb)
        # group_box.setLayout(box_layout)
        # self.collapsible_setup.add_widget(group_box)
        
        # ===== Start Record =====
        rec_btn = QPushButton("Start Record Actions")
        rec_btn.clicked.connect(self.on_click_record)
        self.collapsible_setup.add_widget(rec_btn)
        
        left_layout.addWidget(self.collapsible_setup)
        # ======= Collapsible END =======

        # Horizontal separator line
        h_line = QFrame()
        h_line.setFrameShape(QFrame.Shape.HLine)
        h_line.setFrameShadow(QFrame.Shadow.Sunken)
        left_layout.addWidget(h_line)
        
        # ===== Action List =====
        recorded_section_title = QLabel("Actions Timeline")
        font = recorded_section_title.font()
        font.setPointSize(18)
        font.setBold(True)
        recorded_section_title.setFont(font)
        left_layout.addWidget(recorded_section_title)
        
        self.action_list = ActionListWidget()
        self.action_list.setMinimumHeight(250)
        left_layout.addWidget(self.action_list)
        self.record_viewport = (0, 0)

        # ===== Re-Run Button =====
        self.rerun_btn = QPushButton("Re-run Actions")
        self.rerun_btn.clicked.connect(self.on_click_rerun)
        if not self.recorded_actions: # disable if no recorded actions
            self.rerun_btn.setDisabled(True)
        left_layout.addWidget(self.rerun_btn)

        # ===== Right Panel =====
        self.playback = PlaybackWidget()
        self.playback.start_save_file.connect(lambda ft: self._on_save_file(ft))
        self.playback.complete_save_file.connect(self._on_save_file_complete)

        splitter.addWidget(left_panel)
        splitter.addWidget(self.playback)
        splitter.setStretchFactor(0, 1)
        splitter.setStretchFactor(1, 2)

        # ===== Page 1: Stop UI =====
        recording_page = QWidget()
        rec_layout = QVBoxLayout(recording_page)
        self.stop_btn = QPushButton("Stop")
        self.stop_btn.setObjectName("Danger")
        self.stop_btn.clicked.connect(self.on_click_stop)
        rec_layout.addWidget(self.stop_btn)

        # ===== Set Page in stack =====
        self._normal_size = None
        self.setup_page = setup_page
        self.recording_page = recording_page
        self.loading_page = LoadingPage(on_cancel=self.on_click_stop)

        self.stack.addWidget(self.setup_page)
        self.stack.addWidget(self.recording_page)
        self.stack.addWidget(self.loading_page)
        
    def _show_compact_page(self, page: QWidget, width: int, height: int):
        if self.stack.indexOf(self.setup_page) != -1:
            self._normal_size = self.size()
            self.stack.removeWidget(self.setup_page)
            self.setup_page.hide()
        self.stack.setCurrentWidget(page)
        self.resize(width, height)

    def _show_setup_page(self):
        if self.stack.indexOf(self.setup_page) == -1:
            self.stack.insertWidget(0, self.setup_page)
        self.stack.setCurrentWidget(self.setup_page)
        if self._normal_size is not None:
            self.resize(self._normal_size)
            
    
    # ============== On Click ==============
    # vvvvvvvvvvvvvvvvvvvvvvvvvvvvvvvvvvvvvv

    def on_click_record(self):
        url = self.url_text_field.text().strip()
        if not url or (self.worker and self.worker.isRunning()):
            return

        self.stop_btn.setEnabled(True)
        self.stop_btn.setText("Stop Record")
        self.stop_btn.setMinimumHeight(150)
        self.stack.setCurrentIndex(1)
        
        # Collapse section
        self.collapsible_setup.set_collapsed(True)

        self.worker = RecordWorker(
            url,
            aspect_ratio=self.aspect_ratio_setting.value,
            orientation=self.orientation_setting.value,
        )
        self.worker.finished_recording.connect(self.on_recording_finished)
        self.worker.error_occurred.connect(self.on_worker_error)
        self.worker.start()

    def on_click_rerun(self):
        url = self.url_text_field.text().strip()
        updated_actions = self.action_list.get_actions()
        if not url or not updated_actions or (self.worker and self.worker.isRunning()):
            return

        self._cleanup_temp_dir()
        self.loading_page.start("Simulating actions...", show_cancel=True)
        self._show_compact_page(self.loading_page, 340, 220)
        self.stack.setCurrentIndex(2)

        self.worker = ReRunWorker(
            url,
            updated_actions,
            aspect_ratio=self.aspect_ratio_setting.value,
            orientation=self.orientation_setting.value,
            record_viewport=self.record_viewport,
        )
        self.worker.status_changed.connect(self.on_rerun_status)
        self.worker.finished_rerun.connect(self.on_rerun_finished)
        self.worker.error_occurred.connect(self.on_worker_error)
        self.worker.start()
        
    def on_click_stop(self):
        if self.worker and self.worker.isRunning():
            self.stop_btn.setEnabled(False)
            self.stop_btn.setText("Stopping...")
            self.worker.stop()

    def on_recording_finished(self, actions: list, record_viewport: tuple[int, int]):
        self.recorded_actions = actions
        self.action_list.set_actions(actions)
        self.record_viewport = record_viewport
        self.rerun_btn.setDisabled(False)
        self._show_setup_page()
        self.stack.setCurrentIndex(0)

    def on_rerun_status(self, text: str):
        self.loading_page.set_status(text)

    def on_rerun_finished(self, preview_gif: str, raw_frames: list, total_duration: float):
        self.loading_page.stop()
        self._show_setup_page()
        if preview_gif:
            self.last_temp_dir = os.path.dirname(preview_gif)
            self.playback.load_recording(preview_gif, raw_frames, total_duration)
        self.stack.setCurrentIndex(0)

    def on_worker_error(self, error_msg: str):
        print("Worker error:", error_msg)
        self.loading_page.stop()
        self._show_setup_page()
        self.stack.setCurrentIndex(0)

    def confirm_clear_actions(self, setting_name: str) -> bool:
        if not self.recorded_actions:
            return True

        reply = QMessageBox.question(
            self,
            f"Change {setting_name}?",
            f"Changing {setting_name} will clear your recorded actions. Are you sure?",
            QMessageBox.StandardButton.Ok | QMessageBox.StandardButton.Cancel,
        )
        confirm_clear = reply == QMessageBox.StandardButton.Ok
        if confirm_clear:
            self.recorded_actions = []
            self.action_list.set_actions(self.recorded_actions)
            self.rerun_btn.setDisabled(True)
            
        return confirm_clear

    def _cleanup_temp_dir(self):
        if self.playback.movie:
            self.playback.movie.stop()
            self.playback.display.clear()
            self.playback.movie = None
        if self.last_temp_dir and os.path.exists(self.last_temp_dir):
            shutil.rmtree(self.last_temp_dir, ignore_errors=True)
            self.last_temp_dir = None

    def closeEvent(self, event):
        if self.worker and self.worker.isRunning():
            self.worker.stop()
            self.worker.wait()
        self._cleanup_temp_dir()
        super().closeEvent(event)
        
    def _on_save_file(self, file_type: str):
        self.loading_page.start(f"Saving result to {file_type}...", show_cancel=False)
        self._show_compact_page(self.loading_page, 340, 220)
        self.stack.setCurrentIndex(2)
        
    def _on_save_file_complete(self):
        self.loading_page.stop()
        self._show_setup_page()
        self.stack.setCurrentIndex(0)