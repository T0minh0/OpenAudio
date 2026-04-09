"""Unit tests for utils/exporter.py."""

from __future__ import annotations

import tempfile
from pathlib import Path

import pytest

from utils.exporter import _fmt_srt, _fmt_vtt, export, write_srt, write_txt, write_vtt

SEGMENTS = [
    {"start": 0.0, "end": 2.5, "text": "Hello world"},
    {"start": 3.0, "end": 5.0, "text": ""},
    {"start": 3.0, "end": 5.0, "text": "Second line"},
    {"start": 5.0, "end": 7.123, "text": "Third line"},
]

UNICODE_SEGMENTS = [
    {"start": 0.0, "end": 1.0, "text": "café"},
    {"start": 1.0, "end": 2.0, "text": "中文"},
    {"start": 2.0, "end": 3.0, "text": "العربية"},
]


class TestFmtSrt:
    def test_zero(self):
        assert _fmt_srt(0) == '00:00:00,000'

    def test_milliseconds(self):
        assert _fmt_srt(0.5) == '00:00:00,500'

    def test_seconds(self):
        assert _fmt_srt(65.0) == '00:01:05,000'

    def test_hours(self):
        assert _fmt_srt(3661.5) == '01:01:01,500'

    def test_rounding(self):
        assert _fmt_srt(0.9999) == '00:00:01,000'


class TestFmtVtt:
    def test_uses_dot_separator(self):
        result = _fmt_vtt(3661.5)
        assert result == '01:01:01.500'
        assert ',' not in result


class TestWriteTxt:
    def test_basic(self, tmp_path):
        p = tmp_path / 'out.txt'
        write_txt(SEGMENTS, str(p))
        lines = p.read_text(encoding='utf-8').splitlines()
        assert len(lines) == 3

    def test_empty_segments_skipped(self, tmp_path):
        p = tmp_path / 'out.txt'
        write_txt([{"start": 0.0, "end": 1.0, "text": ""}], str(p))
        content = p.read_text(encoding='utf-8')
        assert content == ''

    def test_unicode(self, tmp_path):
        p = tmp_path / 'out.txt'
        write_txt(UNICODE_SEGMENTS, str(p))
        content = p.read_text(encoding='utf-8')
        assert 'café' in content
        assert '中文' in content
        assert 'العربية' in content

    def test_empty_list(self, tmp_path):
        p = tmp_path / 'out.txt'
        write_txt([], str(p))
        content = p.read_text(encoding='utf-8')
        assert content == ''


class TestWriteSrt:
    def test_sequential_numbering_no_gaps(self, tmp_path):
        p = tmp_path / 'out.srt'
        write_srt(SEGMENTS, str(p))
        content = p.read_text(encoding='utf-8')
        assert '1\n00:00:00,000 --> 00:00:02,500\nHello world' in content
        assert '2\n' in content
        assert 'Second line' in content
        assert '3\n' in content
        assert 'Third line' in content
        assert '4\n' not in content

    def test_timestamp_format(self, tmp_path):
        p = tmp_path / 'out.srt'
        write_srt([{"start": 3661.5, "end": 3663.0, "text": "Test"}], str(p))
        content = p.read_text(encoding='utf-8')
        assert '01:01:01,500 --> 01:01:03,000' in content

    def test_unicode(self, tmp_path):
        p = tmp_path / 'out.srt'
        write_srt(UNICODE_SEGMENTS, str(p))
        content = p.read_text(encoding='utf-8')
        assert 'café' in content

    def test_empty_list(self, tmp_path):
        p = tmp_path / 'out.srt'
        write_srt([], str(p))
        content = p.read_text(encoding='utf-8')
        assert content == ''


class TestWriteVtt:
    def test_webvtt_header(self, tmp_path):
        p = tmp_path / 'out.vtt'
        write_vtt(SEGMENTS, str(p))
        content = p.read_text(encoding='utf-8')
        assert content.startswith('WEBVTT\n\n')

    def test_dot_timestamp_separator(self, tmp_path):
        p = tmp_path / 'out.vtt'
        write_vtt(SEGMENTS, str(p))
        content = p.read_text(encoding='utf-8')
        assert '.' in content
        # Timestamps should use dot, not comma
        lines = content.splitlines()
        for line in lines:
            if ' --> ' in line:
                assert ',' not in line

    def test_sequential_numbering_no_gaps(self, tmp_path):
        p = tmp_path / 'out.vtt'
        write_vtt(SEGMENTS, str(p))
        content = p.read_text(encoding='utf-8')
        assert '1\n00:00:00.000 --> 00:00:02.500\nHello world' in content
        assert '2\n' in content
        assert 'Second line' in content
        assert '3\n' in content
        assert 'Third line' in content


class TestExport:
    def test_txt_by_extension(self, tmp_path):
        p = tmp_path / 'out.txt'
        export(SEGMENTS, str(p))
        assert p.exists()

    def test_srt_by_extension(self, tmp_path):
        p = tmp_path / 'out.srt'
        export(SEGMENTS, str(p))
        assert p.exists()

    def test_vtt_by_extension(self, tmp_path):
        p = tmp_path / 'out.vtt'
        export(SEGMENTS, str(p))
        assert p.exists()

    def test_unsupported_extension(self, tmp_path):
        with pytest.raises(ValueError):
            export(SEGMENTS, str(tmp_path / 'out.xyz'))
