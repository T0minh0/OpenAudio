"""Unit tests for core/audio_utils.py."""

from __future__ import annotations

from pathlib import Path

import pytest

from core.audio_utils import probe, supported_extensions, to_wav


class TestSupportedExtensions:
    def test_count(self):
        assert len(supported_extensions()) >= 10

    def test_has_expected(self):
        exts = supported_extensions()
        for ext in ['.mp3', '.wav', '.flac', '.mp4', '.m4a']:
            assert ext in exts

    def test_all_start_with_dot(self):
        for ext in supported_extensions():
            assert ext.startswith('.')


class TestProbe:
    def test_file_not_found(self):
        with pytest.raises(RuntimeError, match='File not found'):
            probe('nonexistent_file.mp3')

    def test_empty_file(self, empty_wav):
        with pytest.raises(RuntimeError, match='empty'):
            probe(str(empty_wav))

    def test_corrupt_file(self, corrupt_mp3):
        with pytest.raises(RuntimeError):
            probe(str(corrupt_mp3))

    def test_valid_wav(self, short_wav):
        info = probe(str(short_wav))
        assert info['duration'] == pytest.approx(1.0, abs=0.5)
        assert info['channels'] == 1
        assert info['sample_rate'] == 16000
        assert info['codec'] == 'pcm_s16le'

    def test_silent_wav(self, silent_wav):
        info = probe(str(silent_wav))
        assert info['duration'] == pytest.approx(2.0, abs=0.5)
        assert info['channels'] == 1

    def test_returns_dict_with_expected_keys(self, short_wav):
        info = probe(str(short_wav))
        for key in ['duration', 'codec', 'channels', 'sample_rate', 'format_name']:
            assert key in info


class TestToWav:
    def test_file_not_found(self):
        with pytest.raises(RuntimeError, match='File not found'):
            to_wav('nonexistent_file.mp3')

    def test_empty_file(self, empty_wav, tmp_path):
        with pytest.raises(RuntimeError, match='empty'):
            to_wav(str(empty_wav), str(tmp_path / 'out.wav'))

    def test_corrupt_file(self, corrupt_mp3, tmp_path):
        with pytest.raises(RuntimeError):
            to_wav(str(corrupt_mp3), str(tmp_path / 'out.wav'))

    def test_wav_passthrough(self, short_wav, tmp_path):
        out = str(tmp_path / 'out.wav')
        result = to_wav(str(short_wav), out)
        assert Path(result).exists()
        assert Path(result).stat().st_size > 0

    def test_output_is_16khz_mono(self, short_wav, tmp_path):
        import wave

        out = str(tmp_path / 'out.wav')
        to_wav(str(short_wav), out)
        with wave.open(out, 'rb') as w:
            assert w.getframerate() == 16000
            assert w.getnchannels() == 1

    def test_temp_file_created_when_no_output_path(self, short_wav):
        result = to_wav(str(short_wav))
        p = Path(result)
        assert p.exists()
        assert p.suffix == '.wav'
        p.unlink()
