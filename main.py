"""OpenAudio Transcriber – entry point."""
from __future__ import annotations

import logging
import os
import platform
import sys
import traceback
from pathlib import Path

from PyQt6.QtGui import QIcon
from PyQt6.QtWidgets import QApplication, QMessageBox

from core.model_manager import MODELS, is_downloaded


def _log_dir() -> Path:
    """Return the directory for log files."""
    if platform.system() == "Windows":
        base = Path(os.environ.get("APPDATA", Path.home() / "AppData" / "Roaming"))
    else:
        base = Path.home() / ".local" / "share"
    d = base / "Transcriber" / "logs"
    d.mkdir(parents=True, exist_ok=True)
    return d


def _setup_logging():
    """Configure file-based logging for unhandled exceptions."""
    log_file = _log_dir() / "error.log"
    logging.basicConfig(
        filename=str(log_file),
        level=logging.ERROR,
        format="%(asctime)s [%(levelname)s] %(message)s",
        datefmt="%Y-%m-%d %H:%M:%S",
    )


def _install_exception_hook():
    """Replace sys.excepthook to log crashes and show a dialog."""

    def _hook(exc_type, exc_value, exc_tb):
        msg = "".join(traceback.format_exception(exc_type, exc_value, exc_tb))
        logging.error("Unhandled exception:\n%s", msg)
        QMessageBox.critical(
            None,
            "Unexpected Error",
            "An unexpected error occurred:\n\n"
            + msg
            + "\n\nDetails have been saved to the error log.\nLog: "
            + str(_log_dir() / "error.log"),
        )

    sys.excepthook = _hook


def _load_stylesheet(app):
    qss = Path(__file__).parent / "ui" / "styles.qss"
    if qss.exists():
        app.setStyleSheet(qss.read_text("utf-8"))


def _any_model_downloaded() -> bool:
    return any(is_downloaded(m.name) for m in MODELS)


def main():
    _setup_logging()
    _install_exception_hook()

    app = QApplication(sys.argv)
    app.setApplicationName("OpenAudio Transcriber")
    app.setApplicationVersion("1.0.0")
    app.setOrganizationName("OpenAudio")

    icon_path = Path(__file__).parent / "resources" / "icon.ico"
    if icon_path.exists():
        app.setWindowIcon(QIcon(str(icon_path)))

    _load_stylesheet(app)

    ready_model = None
    if not _any_model_downloaded():
        from ui.setup_wizard import SetupWizard

        wizard = SetupWizard()
        wizard.exec()
        ready_model = wizard.chosen_model
        if not ready_model:
            choice = QMessageBox.question(
                None,
                "No model downloaded",
                "No transcription model was downloaded. You can open the app "
                "and download a model later via Change Model. Continue anyway?",
                QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
            )
            if choice == QMessageBox.StandardButton.No:
                return

    from ui.main_window import MainWindow

    window = MainWindow()
    if ready_model:
        window.set_initial_model(ready_model)
    window.show()
    sys.exit(app.exec())


if __name__ == "__main__":
    main()
