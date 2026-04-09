"""
TranscriberWorker — QThread that runs faster-whisper transcription off the main thread.

Signals emitted:
  progress(int)          — 0-100 overall percentage (estimated from segment timestamps)
  segment_ready(dict)    — {"start": float, "end": float, "text": str}
  status_update(str)     — short status message for the status bar
  finished(list)         — all segments as list of dicts when done
  error(str)             — human-readable error message
"""

from __future__ import annotations

import gc
import os
import tempfile
import time
from typing import Optional

from PyQt6.QtCore import QThread, pyqtSignal

from core.audio_utils import to_wav
from core.model_manager import get_local_model_path, is_downloaded


class TranscriberWorker(QThread):
    progress = pyqtSignal(int)
    segment_ready = pyqtSignal(dict)
    status_update = pyqtSignal(str)
    finished = pyqtSignal(list)
    error = pyqtSignal(str)

    def __init__(self, source_path: str, model_name: str, language: str = 'auto', parent=None):
        super().__init__(parent)
        self.source_path = source_path
        self.model_name = model_name
        self.language = language
        self._wav_tmp: Optional[str] = None

    def _resolve_device_and_compute(self) -> tuple[str, str]:
        """Auto-detect best device and compute type."""
        try:
            import ctranslate2
            if ctranslate2.get_cuda_device_count() > 0:
                return ('cuda', 'float16')
        except Exception:
            pass
        return ('cpu', 'int8')

    def _cleanup_wav(self):
        if self._wav_tmp and os.path.exists(self._wav_tmp):
            try:
                os.remove(self._wav_tmp)
            except OSError:
                pass

    def run(self):
        try:
            from faster_whisper import WhisperModel

            if not is_downloaded(self.model_name):
                self.error.emit(
                    "Model '" + self.model_name
                    + "' is not downloaded. Please complete the setup wizard first."
                )
                return

            model_path = str(get_local_model_path(self.model_name))

            self.status_update.emit('Converting audio\u2026')
            self._wav_tmp = to_wav(self.source_path)

            device, compute_type = self._resolve_device_and_compute()
            device_label = 'GPU' if device == 'cuda' else 'CPU'
            self.status_update.emit('Loading model on ' + device_label + '\u2026')

            model = WhisperModel(
                model_path,
                device=device,
                compute_type=compute_type,
            )

            is_cpu = device == 'cpu'
            beam_size = 5 if is_cpu else 3
            condition_on_previous = not is_cpu

            language = None if self.language == 'auto' else self.language

            segments_gen, info = model.transcribe(
                self._wav_tmp,
                language=language,
                beam_size=beam_size,
                word_timestamps=True,
                vad_filter=True,
                condition_on_previous_text=condition_on_previous,
            )

            total_duration = info.duration
            collected = []
            transcribe_start = time.time()

            for seg in segments_gen:
                words = []
                if seg.words:
                    for w in seg.words:
                        words.append({
                            'start': w.start,
                            'end': w.end,
                            'word': w.word,
                        })

                segment_dict = {
                    'start': seg.start,
                    'end': seg.end,
                    'text': seg.text.strip(),
                    'words': words,
                }
                collected.append(segment_dict)
                self.segment_ready.emit(segment_dict)

                if total_duration > 0:
                    pct = min(int(seg.end / total_duration * 100), 99)
                    self.progress.emit(pct)

                elapsed = time.time() - transcribe_start
                if elapsed > 0 and seg.end > 0:
                    rtf_x = seg.end / elapsed
                    self.status_update.emit(
                        'Transcribing on ' + device_label + ' \u2014 '
                        + f'{rtf_x:.1f}' + 'x real-time'
                    )

            self._cleanup_wav()
            gc.collect()

            elapsed_total = time.time() - transcribe_start
            if elapsed_total > 0 and total_duration > 0:
                final_rtf = total_duration / elapsed_total
            else:
                final_rtf = 0.0

            self.status_update.emit(
                'Done \u2014 ' + f'{final_rtf:.1f}' + 'x real-time, '
                + str(len(collected)) + ' segments, '
                + f'{elapsed_total:.1f}' + 's'
            )
            self.progress.emit(100)
            self.finished.emit(collected)

        except FileNotFoundError as exc:
            self._cleanup_wav()
            self.error.emit(
                'Audio file not found: ' + str(exc)
                + '\nPlease check that the file still exists and try again.'
            )
        except MemoryError:
            self._cleanup_wav()
            self.error.emit(
                'Not enough memory to transcribe this file. '
                'Try closing other applications or using a smaller model.'
            )
        except RuntimeError as exc:
            self._cleanup_wav()
            self.error.emit(str(exc))
        except Exception as exc:
            self._cleanup_wav()
            self.error.emit('Unexpected error during transcription: ' + str(exc))
