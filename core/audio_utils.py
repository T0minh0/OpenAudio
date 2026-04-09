"""
Audio utilities: probe files with ffprobe, convert to 16 kHz mono WAV for Whisper.

ffmpeg/ffprobe binaries are resolved from:
  1. resources/ffmpeg/ inside the PyInstaller bundle (sys._MEIPASS)
  2. resources/ffmpeg/ relative to this source file (dev mode)
  3. System PATH as a last resort
"""

import json
import os
import subprocess
import sys
import tempfile
from pathlib import Path


def _ffmpeg_dir() -> Path:
    """Return the directory containing bundled ffmpeg/ffprobe binaries."""
    if hasattr(sys, '_MEIPASS'):
        return Path(sys._MEIPASS) / 'resources' / 'ffmpeg'
    return Path(__file__).resolve().parent.parent / 'resources' / 'ffmpeg'


def _bin(name: str) -> str:
    """Return absolute path to ffmpeg or ffprobe, falling back to PATH."""
    candidate = _ffmpeg_dir() / (name + '.exe')
    if candidate.exists():
        return str(candidate)
    return name


def probe(path: str) -> dict:
    """
    Return basic metadata for an audio/video file via ffprobe.

    Returns a dict with keys: duration (float seconds), codec, channels, sample_rate.
    Raises RuntimeError if the file cannot be probed.
    """
    file_path = Path(path)
    if not file_path.exists():
        raise RuntimeError('File not found: ' + str(file_path))
    if file_path.stat().st_size == 0:
        raise RuntimeError('File is empty (0 bytes): ' + str(file_path))

    cmd = [
        _bin('ffprobe'),
        '-v', 'quiet',
        '-print_format', 'json',
        '-show_streams',
        '-show_format',
        str(file_path),
    ]

    kwargs = {}
    if sys.platform == 'win32':
        kwargs['creationflags'] = subprocess.CREATE_NO_WINDOW

    try:
        result = subprocess.run(
            cmd,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            timeout=30,
            **kwargs,
        )
    except FileNotFoundError:
        raise RuntimeError(
            'ffprobe not found. Run scripts/download_ffmpeg.py to fetch the binaries.'
        )
    except subprocess.TimeoutExpired:
        raise RuntimeError('ffprobe timed out probing the file.')

    if result.returncode != 0:
        raise RuntimeError('ffprobe error:\n' + result.stderr.decode().strip())

    try:
        data = json.loads(result.stdout)
    except json.JSONDecodeError:
        raise RuntimeError(
            'Could not parse ffprobe output — the file may be corrupt or not a valid media file.'
        )

    fmt = data.get('format', {})
    streams = data.get('streams', [])

    audio_stream = next(
        (s for s in streams if s.get('codec_type') == 'audio'),
        None,
    )
    if audio_stream is None:
        raise RuntimeError(
            'No audio stream found in the file. The file may be a video-only file or may be corrupt.'
        )

    raw_duration = audio_stream.get('duration') or fmt.get('duration', '0')
    try:
        duration = float(raw_duration)
    except (ValueError, TypeError):
        duration = 0.0

    raw_sample_rate = audio_stream.get('sample_rate', '0')
    try:
        sample_rate = int(raw_sample_rate)
    except (ValueError, TypeError):
        sample_rate = 0

    return {
        'duration': duration,
        'codec': audio_stream.get('codec_name', 'unknown'),
        'channels': audio_stream.get('channels', 0),
        'sample_rate': sample_rate,
        'format_name': fmt.get('format_name', 'unknown'),
    }


def to_wav(src: str, out_path=None) -> str:
    """
    Convert *src* to a 16 kHz mono PCM WAV suitable for Whisper.

    If *out_path* is None, a temporary file is created (caller must delete it).
    Returns the absolute path to the resulting WAV file.
    """
    src_path = Path(src)
    if not src_path.exists():
        raise RuntimeError('File not found: ' + str(src_path))
    if src_path.stat().st_size == 0:
        raise RuntimeError('File is empty (0 bytes): ' + str(src_path))

    if out_path is None:
        tmp = tempfile.NamedTemporaryFile(suffix='.wav', delete=False)
        out_path = tmp.name
        tmp.close()

    cmd = [
        _bin('ffmpeg'),
        '-y',
        '-i', str(src_path),
        '-ac', '1',
        '-ar', '16000',
        '-vn',
        '-f', 'wav',
        str(out_path),
    ]

    kwargs = {}
    if sys.platform == 'win32':
        kwargs['creationflags'] = subprocess.CREATE_NO_WINDOW

    try:
        result = subprocess.run(
            cmd,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            timeout=300,
            **kwargs,
        )
    except FileNotFoundError:
        raise RuntimeError(
            'ffmpeg not found. Run scripts/download_ffmpeg.py to fetch the binaries.'
        )
    except subprocess.TimeoutExpired:
        raise RuntimeError('ffmpeg timed out converting the file.')

    if result.returncode != 0:
        raise RuntimeError(
            'Could not convert audio file. The file may be corrupt or in an unsupported format.\nDetails: '
            + result.stderr.decode().strip()
        )

    return str(out_path)


def supported_extensions() -> list:
    """Return a list of file extensions the app accepts."""
    return [
        '.mp3', '.mp4', '.m4a', '.wav', '.flac', '.ogg', '.aac',
        '.mkv', '.webm', '.mov', '.avi', '.opus', '.aiff', '.wma',
    ]
