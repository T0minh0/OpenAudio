"""
Downloads a static ffmpeg Windows build into resources/ffmpeg/ffmpeg.exe.
Run once during dev setup: python scripts/download_ffmpeg.py
"""

import hashlib
import os
import sys
import urllib.request
import zipfile

FFMPEG_URL = 'https://github.com/BtbN/FFmpeg-Builds/releases/download/latest/ffmpeg-master-latest-win64-gpl.zip'
OUT_DIR = os.path.join(os.path.dirname(__file__), '..', 'resources', 'ffmpeg')
OUT_EXE = 'ffmpeg.exe'
OUT_PROBE = 'ffprobe.exe'


def _reporthook(count, block_size, total_size):
    pct = min(int(count * block_size * 100 / total_size), 100)
    sys.stdout.write(f'\r  Downloading ffmpeg… {pct}%')
    sys.stdout.flush()


def main():
    os.makedirs(OUT_DIR, exist_ok=True)
    if os.path.exists(os.path.join(OUT_DIR, OUT_EXE)) and os.path.exists(os.path.join(OUT_DIR, OUT_PROBE)):
        print('ffmpeg already present — skipping download.')
        return
    print('Fetching ffmpeg from:\n  ' + FFMPEG_URL + '\n')
    zip_path = os.path.join(OUT_DIR, 'ffmpeg_tmp.zip')
    urllib.request.urlretrieve(FFMPEG_URL, zip_path, _reporthook)
    print('Extracting…')
    with zipfile.ZipFile(zip_path, 'r') as z:
        for member in z.namelist():
            basename = os.path.basename(member)
            if basename in ('ffmpeg.exe', 'ffprobe.exe'):
                data = z.read(member)
                dest = os.path.join(OUT_DIR, basename)
                with open(dest, 'wb') as f:
                    f.write(data)
                print(f'  Extracted {basename} ({len(data) // 1024} KB)')
    os.remove(zip_path)
    print('Done. ffmpeg.exe and ffprobe.exe are ready in resources/ffmpeg/')


if __name__ == '__main__':
    main()
