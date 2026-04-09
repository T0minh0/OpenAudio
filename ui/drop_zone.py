"""
DragDropWidget — accepts audio/video files via drag-and-drop or click-to-browse.

Emits:
  file_selected(str)  — absolute path to the chosen file
"""

from __future__ import annotations

from pathlib import Path

from PyQt6.QtCore import Qt, pyqtSignal
from PyQt6.QtGui import QDragEnterEvent, QDropEvent
from PyQt6.QtWidgets import QLabel, QSizePolicy, QVBoxLayout, QWidget

from core.audio_utils import supported_extensions


class DropZone(QWidget):
    file_selected = pyqtSignal(str)

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setAcceptDrops(True)
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)
        self.setObjectName('DropZone')
        self.setMinimumHeight(160)

        self._label = QLabel('Drop an audio or video file here\n\nor click to browse')
        self._label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self._label.setObjectName('DropZoneLabel')

        layout = QVBoxLayout(self)
        layout.addWidget(self._label)
        layout.setContentsMargins(20, 20, 20, 20)

    def mousePressEvent(self, event):
        self._open_file_dialog()

    def _open_file_dialog(self):
        from PyQt6.QtWidgets import QFileDialog

        exts = supported_extensions()
        filter_str = 'Audio/Video files (' + ' '.join(f'*{e}' for e in exts) + ')'
        path, _ = QFileDialog.getOpenFileName(self, 'Open audio or video file', '', filter_str)
        if path:
            self._accept_file(path)

    def dragEnterEvent(self, event):
        if event.mimeData().hasUrls():
            urls = event.mimeData().urls()
            path = urls[0].toLocalFile()
            if self._is_supported(path):
                event.acceptProposedAction()
                self._set_dragover(True)
            else:
                event.ignore()
        else:
            event.ignore()

    def dragLeaveEvent(self, event):
        self._set_dragover(False)
        self._label.setText('Drop an audio or video file here\n\nor click to browse')

    def dropEvent(self, event):
        self._set_dragover(False)
        urls = event.mimeData().urls()
        path = urls[0].toLocalFile()
        if self._is_supported(path):
            self._accept_file(path)
        else:
            ext = Path(path).suffix.lower() or '(no extension)'
            self._label.setText('Unsupported file type: ' + ext + '\n\nClick to browse for a supported file')

    def _set_dragover(self, active, rejected=False):
        self.setProperty('dragover', 'true' if active else 'false')
        self.setProperty('rejected', 'true' if rejected else 'false')
        self.style().polish(self)

    def _is_supported(self, path) -> bool:
        return Path(path).suffix.lower() in supported_extensions()

    def _accept_file(self, path):
        name = Path(path).name
        self._label.setText('Selected:\n' + name)
        self.file_selected.emit(path)

    def reset(self):
        self._label.setText('Drop an audio or video file here\n\nor click to browse')
