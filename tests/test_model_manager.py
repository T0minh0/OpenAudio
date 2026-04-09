"""Unit tests for core/model_manager.py."""

from __future__ import annotations

from pathlib import Path
from unittest.mock import MagicMock, patch

import pytest

from core.model_manager import (
    MODELS,
    MODEL_BY_NAME,
    HardwareInfo,
    ModelInfo,
    detect_hardware,
    get_local_model_path,
    hardware_summary,
    is_downloaded,
    recommend_model,
    _models_dir,
)


class TestModelCatalogue:
    def test_three_models(self):
        assert len(MODELS) == 3

    def test_model_names(self):
        names = [m.name for m in MODELS]
        assert 'distil-large-v3' in names
        assert 'large-v3' in names
        assert 'large-v3-turbo' in names

    def test_unique_names(self):
        names = [m.name for m in MODELS]
        assert len(names) == len(set(names))

    def test_unique_repos(self):
        repos = [m.hf_repo for m in MODELS]
        assert len(repos) == len(set(repos))

    def test_lookup(self):
        info = MODEL_BY_NAME['large-v3']
        assert isinstance(info, ModelInfo)
        assert info.name == 'large-v3'


class TestHardwareDetection:
    def test_returns_hardware_info(self):
        mock_vm = MagicMock()
        mock_vm.total = 16 * (1024 ** 3)
        with patch('core.model_manager.psutil.cpu_count', return_value=8), \
             patch('core.model_manager.psutil.virtual_memory', return_value=mock_vm):
            hw = detect_hardware()
            assert isinstance(hw, HardwareInfo)

    def test_cpu_cores_positive(self):
        mock_vm = MagicMock()
        mock_vm.total = 16 * (1024 ** 3)
        with patch('core.model_manager.psutil.cpu_count', return_value=8), \
             patch('core.model_manager.psutil.virtual_memory', return_value=mock_vm):
            hw = detect_hardware()
            assert hw.cpu_cores > 0

    def test_ram_positive(self):
        mock_vm = MagicMock()
        mock_vm.total = 16 * (1024 ** 3)
        with patch('core.model_manager.psutil.cpu_count', return_value=8), \
             patch('core.model_manager.psutil.virtual_memory', return_value=mock_vm):
            hw = detect_hardware()
            assert hw.ram_gb > 0


class TestRecommendModel:
    def test_cuda_gets_turbo(self):
        hw = HardwareInfo(cpu_cores=8, ram_gb=16.0, has_cuda=True, vram_gb=8.0)
        assert recommend_model(hw) == 'large-v3-turbo'

    def test_high_ram_no_cuda(self):
        hw = HardwareInfo(cpu_cores=8, ram_gb=16.0, has_cuda=False, vram_gb=0.0)
        assert recommend_model(hw) == 'large-v3'

    def test_low_ram_no_cuda(self):
        hw = HardwareInfo(cpu_cores=4, ram_gb=8.0, has_cuda=False, vram_gb=0.0)
        assert recommend_model(hw) == 'distil-large-v3'


class TestHardwareSummary:
    def test_with_gpu(self):
        hw = HardwareInfo(cpu_cores=8, ram_gb=16.0, has_cuda=True, vram_gb=8.0)
        s = hardware_summary(hw)
        assert '8 CPU cores' in s
        assert '16 GB RAM' in s
        assert 'NVIDIA GPU' in s
        assert '8 GB VRAM' in s

    def test_without_gpu(self):
        hw = HardwareInfo(cpu_cores=4, ram_gb=8.0, has_cuda=False, vram_gb=0.0)
        s = hardware_summary(hw)
        assert '4 CPU cores' in s
        assert '8 GB RAM' in s
        assert 'no GPU detected' in s


class TestModelsDir:
    def test_returns_path(self):
        result = _models_dir()
        assert isinstance(result, Path)


class TestIsDownloaded:
    def test_false_when_missing(self, tmp_path):
        with patch('core.model_manager._models_dir', return_value=tmp_path):
            assert is_downloaded('large-v3') is False


class TestGetLocalModelPath:
    def test_returns_path(self):
        result = get_local_model_path('large-v3')
        assert isinstance(result, Path)
        assert 'large-v3' in str(result)
