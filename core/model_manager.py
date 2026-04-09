"""
Model management: hardware detection, model recommendation, download, and path resolution.

Models are cached to %APPDATA%\\Transcriber\\models (Windows) so they persist across
re-installs and are never re-downloaded unless explicitly changed.

After the initial download the app is fully offline — WhisperModel is always
initialised with a local directory path, never with a HuggingFace repo string.
"""

import os
import platform
from dataclasses import dataclass
from pathlib import Path
from typing import Callable

import psutil


@dataclass
class ModelInfo:
    name: str
    label: str
    description: str
    size_mb: int
    hf_repo: str


@dataclass
class HardwareInfo:
    cpu_cores: int
    ram_gb: float
    has_cuda: bool
    vram_gb: float


MODELS: list[ModelInfo] = [
    ModelInfo(
        name='distil-large-v3',
        label='\u26a1 Fast',
        description='Best for older PCs or machines without a graphics card. Slightly lower accuracy but still excellent.',
        size_mb=1500,
        hf_repo='Systran/faster-distil-whisper-large-v3',
    ),
    ModelInfo(
        name='large-v3',
        label='\u2605 Balanced',
        description='Great balance of speed and accuracy. Works well on modern CPUs and any graphics card.',
        size_mb=3000,
        hf_repo='Systran/faster-whisper-large-v3',
    ),
    ModelInfo(
        name='large-v3-turbo',
        label='\u2605\u2605 Highest Quality',
        description='Maximum accuracy with word-level timestamps. Best with a dedicated NVIDIA graphics card.',
        size_mb=3000,
        hf_repo='deepdml/faster-whisper-large-v3-turbo-ct2',
    ),
]

MODEL_BY_NAME: dict[str, ModelInfo] = {m.name: m for m in MODELS}


def detect_hardware() -> HardwareInfo:
    """Probe CPU, RAM, and GPU availability."""
    cpu_cores = psutil.cpu_count(logical=True)
    ram_gb = psutil.virtual_memory().total / (1024 ** 3)

    has_cuda = False
    vram_gb = 0.0

    try:
        import ctranslate2
        if ctranslate2.get_cuda_device_count() > 0:
            has_cuda = True
    except Exception:
        pass

    if has_cuda:
        try:
            import pynvml
            pynvml.nvmlInit()
            handle = pynvml.nvmlDeviceGetHandleByIndex(0)
            info = pynvml.nvmlDeviceGetMemoryInfo(handle)
            vram_gb = info.total / (1024 ** 3)
            pynvml.nvmlShutdown()
        except Exception:
            pass

    return HardwareInfo(
        cpu_cores=cpu_cores,
        ram_gb=round(ram_gb, 1),
        has_cuda=has_cuda,
        vram_gb=round(vram_gb, 1),
    )


def recommend_model(hw: HardwareInfo) -> str:
    """Return the recommended model name based on hardware."""
    if hw.has_cuda:
        return 'large-v3-turbo'
    elif hw.ram_gb >= 16:
        return 'large-v3'
    else:
        return 'distil-large-v3'


def hardware_summary(hw: HardwareInfo) -> str:
    """Return a one-line human-readable hardware description."""
    if hw.has_cuda:
        gpu_part = ', NVIDIA GPU (' + f'{hw.vram_gb:.0f}' + ' GB VRAM)'
    else:
        gpu_part = ', no GPU detected'
    return str(hw.cpu_cores) + ' CPU cores, ' + f'{hw.ram_gb:.0f}' + ' GB RAM' + gpu_part


def _models_dir() -> Path:
    """Return the directory where models are stored."""
    if platform.system() == 'Windows':
        base = Path(os.environ.get('APPDATA', Path.home() / 'AppData' / 'Roaming'))
    else:
        base = Path.home() / '.local' / 'share'
    d = base / 'Transcriber' / 'models'
    d.mkdir(parents=True, exist_ok=True)
    return d


def get_local_model_path(model_name: str) -> Path:
    """Return the local cache path for a model (may not exist yet)."""
    return _models_dir() / model_name


def is_downloaded(model_name: str) -> bool:
    """Return True if the model appears complete (model.bin + config.json present)."""
    p = get_local_model_path(model_name)
    return (p / 'model.bin').exists() and (p / 'config.json').exists()


def check_free_space(model_name: str) -> tuple[bool, float, float]:
    """Check whether there is enough free disk space for the model (1.5x required)."""
    info = MODEL_BY_NAME.get(model_name)
    if info is None:
        return (False, 0.0, 0.0)
    required_mb = info.size_mb * 1.5
    usage = psutil.disk_usage(str(_models_dir()))
    free_mb = usage.free / (1024 ** 2)
    return (free_mb >= required_mb, free_mb, required_mb)


def download_model(model_name: str, progress_callback: Callable = None) -> str:
    """Download a model from HuggingFace. Returns the local path as a string."""
    from huggingface_hub import snapshot_download
    from huggingface_hub.utils import RepositoryNotFoundError

    info = MODEL_BY_NAME.get(model_name)
    if info is None:
        raise ValueError('Unknown model: ' + model_name)

    local_dir = get_local_model_path(model_name)

    if progress_callback:
        progress_callback('Starting download of ' + info.label + ' model\u2026')

    try:
        snapshot_download(
            repo_id=info.hf_repo,
            local_dir=str(local_dir),
        )
    except RepositoryNotFoundError:
        raise RuntimeError('Model repository not found: ' + info.hf_repo)
    except Exception as exc:
        raise RuntimeError('Download failed: ' + str(exc))

    if progress_callback:
        progress_callback('Download complete!')

    return str(local_dir)
