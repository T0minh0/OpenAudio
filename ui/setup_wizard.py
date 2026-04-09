from __future__ import annotations

from PyQt6.QtCore import Qt, QThread, pyqtSignal
from PyQt6.QtWidgets import (
    QDialog,
    QDialogButtonBox,
    QHBoxLayout,
    QLabel,
    QProgressBar,
    QPushButton,
    QStackedWidget,
    QVBoxLayout,
    QWidget,
)

from core.model_manager import (
    MODELS,
    ModelInfo,
    check_free_space,
    detect_hardware,
    download_model,
    hardware_summary,
    is_downloaded,
    recommend_model,
)


class DownloadThread(QThread):
    progress = pyqtSignal(str, float)
    finished = pyqtSignal(str)
    error = pyqtSignal(str)

    def __init__(self, model_name, parent=None):
        super().__init__(parent)
        self.model_name = model_name

    def run(self):
        try:
            download_model(self.model_name, progress_callback=self.progress.emit)
            self.finished.emit(self.model_name)
        except Exception as e:
            self.error.emit(str(e))


class TierCard(QWidget):
    def __init__(self, info: ModelInfo, recommended: bool, parent=None):
        super().__init__(parent)
        self.setObjectName('TierCard')
        self.model_name = info.name
        self._selected = False

        layout = QVBoxLayout(self)
        layout.setContentsMargins(14, 12, 14, 12)
        layout.setSpacing(4)

        label_row = QHBoxLayout()
        name_lbl = QLabel(info.label + ' -- ' + info.name)
        name_lbl.setObjectName('TierLabel')
        label_row.addWidget(name_lbl)
        label_row.addStretch()
        if recommended:
            rec = QLabel('Recommended')
            rec.setStyleSheet('background: #5865F2; color: #fff; border-radius: 4px; padding: 1px 6px; font-size: 11px;')
            label_row.addWidget(rec)
        layout.addLayout(label_row)

        desc_lbl = QLabel(info.description)
        desc_lbl.setObjectName('TierDesc')
        desc_lbl.setWordWrap(True)
        layout.addWidget(desc_lbl)

        size_lbl = QLabel('Download size: ~' + str(info.size_mb) + ' MB')
        size_lbl.setObjectName('TierSize')
        layout.addWidget(size_lbl)

        if is_downloaded(info.name):
            dl_lbl = QLabel('Already downloaded')
            dl_lbl.setStyleSheet('color: #a6e3a1; font-size: 11px;')
            layout.addWidget(dl_lbl)

        self.setCursor(Qt.CursorShape.PointingHandCursor)

    def set_selected(self, selected):
        self._selected = selected
        self.setProperty('selected', selected)
        self.style().polish(self)

    def mousePressEvent(self, event):
        if hasattr(self.parent(), '_select_card'):
            self.parent()._select_card(self)


class WelcomePage(QWidget):
    def __init__(self, hw_info, parent=None):
        super().__init__(parent)

        layout = QVBoxLayout(self)
        layout.setSpacing(14)

        title = QLabel('Welcome to OpenAudio Transcriber')
        title.setObjectName('WizardTitle')
        layout.addWidget(title)

        sub = QLabel('This one-time setup downloads a transcription model.\nAfter setup the app works completely offline.')
        sub.setObjectName('WizardSubtitle')
        sub.setWordWrap(True)
        layout.addWidget(sub)

        hw_box = QLabel('Detected hardware:\n' + hardware_summary(hw_info))
        hw_box.setStyleSheet('background: #181825; border: 1px solid #313244; border-radius: 6px; padding: 10px; color: #a6adc8;')
        layout.addWidget(hw_box)

        layout.addStretch()


class ModelSelectPage(QWidget):
    def __init__(self, recommended_name, parent=None):
        super().__init__(parent)
        self._selected_card = None
        self._cards = []

        layout = QVBoxLayout(self)
        layout.setSpacing(10)

        title = QLabel('Choose your transcription model')
        title.setObjectName('WizardTitle')
        layout.addWidget(title)

        sub = QLabel('You can change this later from the main window.')
        sub.setObjectName('WizardSubtitle')
        layout.addWidget(sub)

        for info in MODELS:
            card = TierCard(info, info.name == recommended_name)
            layout.addWidget(card)
            self._cards.append(card)
            if info.name == recommended_name:
                self._select_card(card)

        layout.addStretch()

    def _select_card(self, card):
        for c in self._cards:
            c.set_selected(False)
        card.set_selected(True)
        self._selected_card = card

    def selected_model(self) -> str:
        if self._selected_card:
            return self._selected_card.model_name
        return None


class DownloadPage(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)

        layout = QVBoxLayout(self)
        layout.setSpacing(14)

        title = QLabel('Downloading model...')
        title.setObjectName('WizardTitle')
        layout.addWidget(title)

        self._msg_lbl = QLabel('Starting download...')
        self._msg_lbl.setObjectName('WizardSubtitle')
        self._msg_lbl.setWordWrap(True)
        layout.addWidget(self._msg_lbl)

        self._progress = QProgressBar()
        self._progress.setRange(0, 100)
        layout.addWidget(self._progress)

        self._cancel_btn = QPushButton('Cancel')
        self._cancel_btn.setObjectName('DangerButton')
        self._cancel_btn.setFixedWidth(90)

        btn_row = QHBoxLayout()
        btn_row.addStretch()
        btn_row.addWidget(self._cancel_btn)
        layout.addLayout(btn_row)

    def update_progress(self, message, fraction):
        self._msg_lbl.setText(message)
        self._progress.setValue(int(fraction * 100))

    def set_cancel_callback(self, cb):
        self._cancel_btn.clicked.connect(cb)


class DonePage(QWidget):
    def __init__(self, model_name, parent=None):
        super().__init__(parent)

        layout = QVBoxLayout(self)
        layout.setSpacing(14)

        title = QLabel('You are all set!')
        title.setObjectName('WizardTitle')
        layout.addWidget(title)

        sub = QLabel('Model ' + model_name + ' is ready.\n\nThe app works fully offline. Drop an audio or video file onto the main window to start transcribing.')
        sub.setObjectName('WizardSubtitle')
        sub.setWordWrap(True)
        layout.addWidget(sub)

        layout.addStretch()


class SetupWizard(QDialog):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle('OpenAudio Setup')
        self.setMinimumSize(560, 460)
        self.setModal(True)

        self._chosen_model = None
        self._download_thread = None
        self._hw = detect_hardware()
        self._recommended = recommend_model(self._hw)

        self._build_ui()

    def _build_ui(self):
        root = QVBoxLayout(self)
        root.setContentsMargins(24, 24, 24, 16)
        root.setSpacing(12)

        self._stack = QStackedWidget()
        self._welcome_page = WelcomePage(self._hw)
        self._select_page = ModelSelectPage(self._recommended)
        self._download_page = DownloadPage()
        self._done_page = DonePage(self._recommended)

        self._stack.addWidget(self._welcome_page)
        self._stack.addWidget(self._select_page)
        self._stack.addWidget(self._download_page)
        self._stack.addWidget(self._done_page)
        root.addWidget(self._stack)

        self._nav_buttons = QDialogButtonBox()
        self._back_btn = QPushButton('Back')
        self._next_btn = QPushButton('Next')
        self._finish_btn = QPushButton('Start Transcribing')
        self._finish_btn.setVisible(False)

        self._nav_buttons.addButton(self._back_btn, QDialogButtonBox.ButtonRole.RejectRole)
        self._nav_buttons.addButton(self._next_btn, QDialogButtonBox.ButtonRole.AcceptRole)
        self._nav_buttons.addButton(self._finish_btn, QDialogButtonBox.ButtonRole.AcceptRole)
        root.addWidget(self._nav_buttons)

        self._back_btn.clicked.connect(self._go_back)
        self._next_btn.clicked.connect(self._go_next)
        self._finish_btn.clicked.connect(self.accept)

        self._update_nav()
        self._download_page.set_cancel_callback(self._cancel_download)

    def _current_index(self):
        return self._stack.currentIndex()

    def _update_nav(self):
        idx = self._current_index()
        self._back_btn.setVisible(idx > 0 and idx != 2 and idx != 3)
        self._next_btn.setVisible(idx != 2 and idx != 3)
        self._finish_btn.setVisible(idx == 3)

        if idx == 1:
            model = self._select_page.selected_model()
            if is_downloaded(model):
                self._next_btn.setText('Use This Model')
            else:
                self._next_btn.setText('Download and Use')
        else:
            self._next_btn.setText('Next')

    def _go_next(self):
        idx = self._current_index()
        if idx == 0:
            self._stack.setCurrentIndex(1)
        elif idx == 1:
            model = self._select_page.selected_model()
            if not model:
                return
            self._chosen_model = model
            if is_downloaded(model):
                self._stack.setCurrentIndex(3)
            else:
                self._stack.setCurrentIndex(2)
                self._start_download(model)
        self._update_nav()

    def _go_back(self):
        idx = self._current_index()
        if idx > 0:
            self._stack.setCurrentIndex(idx - 1)
        self._update_nav()

    def _start_download(self, model_name):
        has_space, required_gb, free_gb = check_free_space(model_name)
        if not has_space:
            from PyQt6.QtWidgets import QMessageBox

            QMessageBox.warning(
                self,
                'Not enough disk space',
                'This model requires approximately ' + f'{required_gb:.1f}' + ' GB of free disk space, but only ' + f'{free_gb:.1f}' + ' GB is available.\n\nPlease free up disk space and try again.',
            )
            self._stack.setCurrentIndex(1)
            self._update_nav()
            return

        self._download_thread = DownloadThread(model_name, parent=self)
        self._download_thread.progress.connect(self._download_page.update_progress)
        self._download_thread.finished.connect(self._on_download_done)
        self._download_thread.error.connect(self._on_download_error)
        self._download_thread.start()

    def _on_download_done(self):
        model = self._chosen_model or self._recommended
        idx = self._stack.indexOf(self._done_page)
        self._stack.removeWidget(self._done_page)
        self._done_page = DonePage(model)
        self._stack.insertWidget(idx, self._done_page)
        self._stack.setCurrentIndex(3)
        self._update_nav()

    def _on_download_error(self, msg):
        from PyQt6.QtWidgets import QMessageBox

        QMessageBox.critical(self, 'Download Failed', msg)
        self._stack.setCurrentIndex(1)
        self._update_nav()

    def _cancel_download(self):
        if self._download_thread and self._download_thread.isRunning():
            self._download_thread.requestInterruption()
            if not self._download_thread.wait(2000):
                self._download_thread.terminate()
                self._download_thread.wait(1000)
        self._stack.setCurrentIndex(1)
        self._update_nav()

    def chosen_model(self) -> str:
        return self._chosen_model
