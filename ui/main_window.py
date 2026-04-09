"""
MainWindow -- the primary application window.

Layout (top to bottom):
  DropZone         -- drag-and-drop / click to browse
  SettingsPanel    -- model, language, export format
  Transcribe btn   -- starts TranscriberWorker
  ProgressBar      -- 0-100 during transcription, shows ETA
  QTextEdit        -- live transcript preview (segments appended as they arrive)
  Save button row  -- save to chosen formats
  StatusBar        -- device, model, file info
"""

from __future__ import annotations

import time
from pathlib import Path

from PyQt6.QtCore import QTimer, Qt
from PyQt6.QtGui import QKeySequence, QShortcut
from PyQt6.QtWidgets import (
    QFileDialog,
    QHBoxLayout,
    QLabel,
    QMainWindow,
    QMessageBox,
    QProgressBar,
    QPushButton,
    QStatusBar,
    QTextEdit,
    QVBoxLayout,
    QWidget,
)

from core.model_manager import is_downloaded
from core.transcriber import TranscriberWorker
from ui.drop_zone import DropZone
from ui.settings_panel import SettingsPanel
from utils.exporter import export


class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle('OpenAudio Transcriber')
        self.setMinimumSize(720, 680)

        self._source_path = None
        self._segments = []
        self._worker = None
        self._transcription_start = 0.0

        self._elapsed_timer = QTimer()
        self._elapsed_timer.setInterval(1000)
        self._elapsed_timer.timeout.connect(self._update_elapsed)

        self._build_ui()
        self._setup_shortcuts()

    def _build_ui(self):
        central = QWidget()
        self.setCentralWidget(central)

        root = QVBoxLayout(central)
        root.setSpacing(12)
        root.setContentsMargins(16, 16, 16, 16)

        self._drop_zone = DropZone()
        self._drop_zone.file_selected.connect(self._on_file_selected)
        root.addWidget(self._drop_zone)

        self._file_info_label = QLabel('')
        self._file_info_label.setObjectName('FileInfoLabel')
        self._file_info_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self._file_info_label.setVisible(False)
        root.addWidget(self._file_info_label)

        self._settings = SettingsPanel()
        root.addWidget(self._settings)

        btn_row = QHBoxLayout()
        self._transcribe_btn = QPushButton('Transcribe')
        self._transcribe_btn.setEnabled(False)
        self._transcribe_btn.clicked.connect(self._start_transcription)
        btn_row.addWidget(self._transcribe_btn)

        self._cancel_btn = QPushButton('Cancel')
        self._cancel_btn.setFixedWidth(90)
        self._cancel_btn.setObjectName('DangerButton')
        self._cancel_btn.clicked.connect(self._cancel_transcription)
        btn_row.addWidget(self._cancel_btn)

        self._change_model_btn = QPushButton('Change Model')
        self._change_model_btn.setFixedWidth(130)
        self._change_model_btn.clicked.connect(self._open_wizard)
        btn_row.addWidget(self._change_model_btn)

        root.addLayout(btn_row)

        self._progress = QProgressBar()
        self._progress.setRange(0, 100)
        self._progress.setValue(0)
        root.addWidget(self._progress)

        self._text_preview = QTextEdit()
        self._text_preview.setReadOnly(True)
        self._text_preview.setPlaceholderText('Transcript will appear here...')
        root.addWidget(self._text_preview, 1)

        save_row = QHBoxLayout()
        self._save_btn = QPushButton('Save Transcript')
        self._save_btn.clicked.connect(self._save_transcript)
        save_row.addStretch()
        save_row.addWidget(self._save_btn)
        root.addLayout(save_row)

        self._status_bar = QStatusBar()
        self.setStatusBar(self._status_bar)
        self._status_bar.showMessage('Ready')

    def _setup_shortcuts(self):
        QShortcut(QKeySequence('Ctrl+O'), self).activated.connect(self._drop_zone._open_file_dialog)
        QShortcut(QKeySequence('Ctrl+S'), self).activated.connect(self._save_transcript)
        QShortcut(QKeySequence('Escape'), self).activated.connect(self._cancel_transcription)

    def _on_file_selected(self, path):
        self._source_path = path
        self._segments = []
        self._text_preview.clear()
        self._save_btn.setEnabled(False)
        self._progress.setValue(0)
        self._file_info_label.setVisible(False)
        self._show_file_info(path)

        model = self._settings.selected_model()
        if is_downloaded(model):
            self._transcribe_btn.setEnabled(True)
            self._status_bar.showMessage('File: ' + Path(path).name)
        else:
            self._transcribe_btn.setEnabled(False)
            self._status_bar.showMessage("Model '" + model + "' not downloaded -- click Change Model to set up.")

    def _show_file_info(self, path):
        try:
            from core.audio_utils import probe

            size_mb = Path(path).stat().st_size / 1048576
            info = probe(path)
            duration = info['duration']
            mins = int(duration) // 60
            secs = int(duration) % 60
            self._file_info_label.setText(f'{size_mb:.1f}' + ' MB  |  ' + str(mins) + ':' + f'{secs:02d}')
            self._file_info_label.setVisible(True)
        except Exception:
            self._file_info_label.setVisible(False)

    def _start_transcription(self):
        if not self._source_path:
            return

        model = self._settings.selected_model()
        if not is_downloaded(model):
            QMessageBox.warning(
                self,
                'Model not ready',
                "The model '" + model + "' has not been downloaded yet.\nPlease use 'Change Model' to download it first.",
            )
            return

        self._segments = []
        self._text_preview.clear()
        self._progress.setValue(0)
        self._progress.setFormat('%p%')
        self._progress.setVisible(True)
        self._transcribe_btn.setEnabled(False)
        self._cancel_btn.setVisible(True)
        self._save_btn.setEnabled(False)

        self._transcription_start = time.monotonic()
        self._elapsed_timer.start()

        self._worker = TranscriberWorker(self._source_path, model, self._settings.selected_language())
        self._worker.progress.connect(self._on_progress)
        self._worker.segment_ready.connect(self._on_segment)
        self._worker.status_update.connect(self._status_bar.showMessage)
        self._worker.finished.connect(self._on_finished)
        self._worker.error.connect(self._on_error)
        self._worker.start()

    def _cancel_transcription(self):
        if self._worker and self._worker.isRunning():
            self._worker.requestInterruption()
            self._worker.quit()
            self._worker.wait(3000)
        self._elapsed_timer.stop()
        self._cancel_btn.setVisible(False)
        self._transcribe_btn.setEnabled(True)
        self._progress.setValue(0)
        self._status_bar.showMessage('Transcription cancelled.')

    def _on_progress(self, pct):
        self._progress.setValue(pct)
        if pct > 0:
            elapsed = time.monotonic() - self._transcription_start
            total_est = elapsed / max(pct, 1) * 100
            remaining = total_est - elapsed
            mins = int(remaining) // 60
            secs = int(remaining) % 60
            self._progress.setFormat(str(pct) + '%  \u2014 ETA ' + str(mins) + ':' + f'{secs:02d}')

    def _on_segment(self, seg):
        self._segments.append(seg)
        self._text_preview.append(seg['text'])
        sb = self._text_preview.verticalScrollBar()
        sb.setValue(sb.maximum())

    def _on_finished(self, segments):
        self._segments = segments
        self._elapsed_timer.stop()
        self._cancel_btn.setVisible(False)
        self._progress.setValue(100)
        self._progress.setFormat('100%  \u2014 Done')
        self._transcribe_btn.setEnabled(True)
        self._save_btn.setEnabled(True)
        self._cleanup_worker()

    def _on_error(self, msg):
        self._elapsed_timer.stop()
        self._cancel_btn.setVisible(False)
        self._progress.setValue(0)
        self._transcribe_btn.setEnabled(True)
        self._cleanup_worker()
        QMessageBox.critical(self, 'Transcription Error', msg)
        self._status_bar.showMessage('Error -- see dialog for details.')

    def _cleanup_worker(self):
        """Disconnect and schedule safe Qt deletion of the finished worker."""
        if self._worker is None:
            return
        try:
            self._worker.progress.disconnect()
            self._worker.segment_ready.disconnect()
            self._worker.status_update.disconnect()
            self._worker.finished.disconnect()
            self._worker.error.disconnect()
        except RuntimeError:
            pass
        self._worker.deleteLater()
        self._worker = None

    def _update_elapsed(self):
        elapsed = time.monotonic() - self._transcription_start
        mins = int(elapsed) // 60
        secs = int(elapsed) % 60
        self._status_bar.showMessage('Transcribing... ' + str(mins) + ':' + f'{secs:02d}' + ' elapsed')

    def _save_transcript(self):
        if not self._segments:
            return

        formats = self._settings.selected_formats()
        if not formats:
            QMessageBox.information(self, 'No format selected', 'Please select at least one export format.')
            return

        src = Path(str(self._source_path))
        default_path = src.parent / (src.stem + '_transcript')

        path, _ = QFileDialog.getSaveFileName(
            self,
            'Save Transcript',
            str(default_path),
            'Text files (*.txt);;SRT subtitles (*.srt);;WebVTT (*.vtt);;All files (*)',
        )
        if not path:
            return

        out_stem = Path(path)
        saved = []
        for fmt in formats:
            out_path = out_stem.with_suffix(fmt)
            try:
                export(self._segments, out_path.as_posix())
                saved.append(str(out_path))
            except Exception as e:
                QMessageBox.critical(self, 'Export Error', str(e))
                return

        self._status_bar.showMessage('Saved: ' + ', '.join(saved))

    def _open_wizard(self):
        from ui.setup_wizard import SetupWizard

        wizard = SetupWizard(self)
        wizard.exec()
        chosen = wizard.chosen_model()
        if chosen:
            self._settings.set_model(chosen)
            if self._source_path:
                self._on_file_selected(self._source_path)

    def set_initial_model(self, model_name):
        self._settings.set_model(model_name)

    def closeEvent(self, event):
        """Stop the transcription worker before closing to avoid dangling threads."""
        if self._worker and self._worker.isRunning():
            self._elapsed_timer.stop()
            self._worker.requestInterruption()
            self._worker.quit()
            self._worker.wait(4000)
        event.accept()
