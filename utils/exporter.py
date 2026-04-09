"""
Export transcription segments to TXT, SRT, and VTT formats.

Each segment is a dict: {"start": float, "end": float, "text": str}
"""

from __future__ import annotations

from pathlib import Path
from typing import Callable


def _fmt_srt(seconds: float) -> str:
    """Format seconds as HH:MM:SS,mmm (SRT spec)."""
    ms = round(seconds * 1000)
    h, ms = divmod(ms, 3_600_000)
    m, ms = divmod(ms, 60_000)
    s, ms = divmod(ms, 1000)
    return f'{h:02d}:{m:02d}:{s:02d},{ms:03d}'


def _fmt_vtt(seconds: float) -> str:
    """Format seconds as HH:MM:SS.mmm (WebVTT spec)."""
    return _fmt_srt(seconds).replace(',', '.')


def write_txt(segments: list, path) -> None:
    """Write plain text — one line per segment, no timestamps."""
    with open(path, 'w', encoding='utf-8') as f:
        for seg in segments:
            text = seg['text'].strip()
            if not text:
                continue
            f.write(text + '\n')


def write_srt(segments: list, path) -> None:
    """Write SubRip (.srt) subtitle file."""
    with open(path, 'w', encoding='utf-8') as f:
        idx = 1
        for seg in segments:
            text = seg['text'].strip()
            if not text:
                continue
            f.write(str(idx) + '\n')
            f.write(_fmt_srt(seg['start']) + ' --> ' + _fmt_srt(seg['end']) + '\n')
            f.write(text + '\n\n')
            idx += 1


def write_vtt(segments: list, path) -> None:
    """Write WebVTT (.vtt) subtitle file."""
    with open(path, 'w', encoding='utf-8') as f:
        f.write('WEBVTT\n\n')
        idx = 1
        for seg in segments:
            text = seg['text'].strip()
            if not text:
                continue
            f.write(str(idx) + '\n')
            f.write(_fmt_vtt(seg['start']) + ' --> ' + _fmt_vtt(seg['end']) + '\n')
            f.write(text + '\n\n')
            idx += 1


EXTENSION_MAP: dict[str, Callable] = {'.txt': write_txt, '.srt': write_srt, '.vtt': write_vtt}


def export(segments: list, path) -> None:
    """Detect format from extension, call writer, raise ValueError for unsupported."""
    ext = Path(path).suffix.lower()
    writer = EXTENSION_MAP.get(ext)
    if writer is None:
        raise ValueError(
            "Unsupported export format: '" + ext + "'. Supported: " + ', '.join(EXTENSION_MAP)
        )
    writer(segments, path)
