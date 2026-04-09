"""Shared pytest fixtures for OpenAudio test suite."""

from __future__ import annotations

from pathlib import Path

import pytest

FIXTURES_DIR = Path(__file__).parent / 'fixtures'


@pytest.fixture
def short_wav():
    """1-second 16kHz mono WAV (440 Hz tone)."""
    return FIXTURES_DIR / 'short_speech.wav'


@pytest.fixture
def silent_wav():
    """2-second silent WAV."""
    return FIXTURES_DIR / 'silent.wav'


@pytest.fixture
def corrupt_mp3():
    """File with .mp3 extension containing random bytes (not valid audio)."""
    return FIXTURES_DIR / 'corrupt.mp3'


@pytest.fixture
def empty_wav():
    """0-byte file with .wav extension."""
    return FIXTURES_DIR / 'empty.wav'
