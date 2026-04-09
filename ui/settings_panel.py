"""
SettingsPanel — model selector, language dropdown, output format checkboxes.
"""

from __future__ import annotations

from PyQt6.QtCore import pyqtSignal
from PyQt6.QtWidgets import (
    QCheckBox,
    QComboBox,
    QFormLayout,
    QGroupBox,
    QHBoxLayout,
    QLabel,
    QWidget,
)

from core.model_manager import MODELS

LANGUAGES: list[tuple[str, str]] = [
    ('auto', 'Auto-detect'),
    ('en', 'English'),
    ('pt', 'Portuguese'),
    ('es', 'Spanish'),
    ('fr', 'French'),
    ('de', 'German'),
    ('it', 'Italian'),
    ('ja', 'Japanese'),
    ('ko', 'Korean'),
    ('zh', 'Chinese'),
    ('ar', 'Arabic'),
    ('ru', 'Russian'),
    ('nl', 'Dutch'),
    ('pl', 'Polish'),
    ('tr', 'Turkish'),
    ('hi', 'Hindi'),
]


class SettingsPanel(QWidget):
    model_changed = pyqtSignal(str)
    language_changed = pyqtSignal(str)

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setObjectName('SettingsPanel')

        form = QFormLayout(self)
        form.setSpacing(10)

        self._model_combo = QComboBox()
        for m in MODELS:
            self._model_combo.addItem(m.label + ' \u2014 ' + m.name, m.name)
        self._model_combo.currentIndexChanged.connect(self._on_model_changed)
        form.addRow(QLabel('Model:'), self._model_combo)

        self._lang_combo = QComboBox()
        for code, name in LANGUAGES:
            self._lang_combo.addItem(name, code)
        self._lang_combo.currentIndexChanged.connect(self._on_language_changed)
        form.addRow(QLabel('Language:'), self._lang_combo)

        fmt_widget = QWidget()
        fmt_layout = QHBoxLayout(fmt_widget)
        fmt_layout.setContentsMargins(0, 0, 0, 0)
        self._cb_txt = QCheckBox('TXT')
        self._cb_srt = QCheckBox('SRT')
        self._cb_vtt = QCheckBox('VTT')
        self._cb_srt.setChecked(True)
        fmt_layout.addWidget(self._cb_txt)
        fmt_layout.addWidget(self._cb_srt)
        fmt_layout.addWidget(self._cb_vtt)
        fmt_layout.addStretch()
        form.addRow('Export formats:', fmt_widget)

    def selected_model(self) -> str:
        return self._model_combo.currentData()

    def selected_language(self) -> str:
        return self._lang_combo.currentData()

    def selected_formats(self) -> list:
        fmts = []
        if self._cb_txt.isChecked():
            fmts.append('.txt')
        if self._cb_srt.isChecked():
            fmts.append('.srt')
        if self._cb_vtt.isChecked():
            fmts.append('.vtt')
        return fmts

    def set_model(self, model_name):
        for i in range(self._model_combo.count()):
            if self._model_combo.itemData(i) == model_name:
                self._model_combo.setCurrentIndex(i)
                return

    def _on_model_changed(self, _index):
        self.model_changed.emit(self.selected_model())

    def _on_language_changed(self, _index):
        self.language_changed.emit(self.selected_language())
