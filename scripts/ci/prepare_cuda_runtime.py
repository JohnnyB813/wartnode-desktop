"""Stage only the hash-pinned NVIDIA NVRTC pair for the Windows miner."""
import hashlib
import json
import os
from pathlib import Path
import shutil
import urllib.request
import zipfile

ROOT = Path(__file__).resolve().parents[2]
RELEASE = '13.4.3'
VERSION = '13.4.92'
ARCHIVE_URL = ('https://developer.download.nvidia.com/compute/cuda/redist/'
    'cuda_nvrtc/windows-x86_64/cuda_nvrtc-windows-x86_64-13.4.92-archive.zip')
ARCHIVE_SIZE = 319966721
ARCHIVE_SHA256 = '92e4db6e79550665e1dbdc6cc09c934452a667881f5ed49a51681429874a8f0d'
FILES = {
    'nvrtc64_130_0.dll': 'c92027e5eae58b6f272cafb438bf59b55deb02bd326b183956e84e0a180dbd14',
    'nvrtc-builtins64_134.dll': '73768e90526e8a43d5eb356f0ffad198468e8c15e95d45a84c6c4b12fb9aa02f',
}
LICENSE_SHA256 = '088381bc2d891e719a2a9398645b00bb45f3b24231473a8283ac7e3e66b8a028'


def sha(path):
    result = hashlib.sha256()
    with Path(path).open('rb') as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b''):
            result.update(block)
    return result.hexdigest()


def verified_pair(directory):
    return all((directory / name).is_file() and sha(directory / name) == digest
        for name, digest in FILES.items())


def download_archive(path):
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_suffix('.part')
    with urllib.request.urlopen(ARCHIVE_URL, timeout=120) as response, temporary.open('wb') as output:
        total = 0
        while block := response.read(1024 * 1024):
            total += len(block)
            if total > ARCHIVE_SIZE:
                raise ValueError('NVIDIA archive exceeds its pinned size')
            output.write(block)
    if total != ARCHIVE_SIZE or sha(temporary) != ARCHIVE_SHA256:
        raise ValueError('NVIDIA archive failed pinned size or SHA-256 verification')
    temporary.replace(path)


def prepare(root=ROOT):
    license_file = root / 'notices/NVIDIA-CUDA-Toolkit.txt'
    if not license_file.is_file() or sha(license_file) != LICENSE_SHA256:
        raise ValueError('Pinned NVIDIA CUDA Toolkit license notice is missing or changed')
    target = root / 'components/cuda'
    target.mkdir(parents=True, exist_ok=True)
    origin = 'already-staged'
    if not verified_pair(target):
        toolkit = Path(os.environ.get('CUDA_PATH',
            str(Path(os.environ.get('ProgramFiles', r'C:\Program Files')) /
                'NVIDIA GPU Computing Toolkit/CUDA/v13.4')))
        candidates = (toolkit / 'bin/x64', toolkit / 'bin')
        source = next((folder for folder in candidates if verified_pair(folder)), None)
        if source:
            for name in FILES:
                shutil.copy2(source / name, target / name)
            origin = 'verified-local-toolkit'
        else:
            archive = root / 'work/cuda/cuda_nvrtc-windows-x86_64-13.4.92-archive.zip'
            if not (archive.is_file() and archive.stat().st_size == ARCHIVE_SIZE and
                    sha(archive) == ARCHIVE_SHA256):
                download_archive(archive)
            with zipfile.ZipFile(archive) as bundle:
                for name, digest in FILES.items():
                    matches = [item for item in bundle.infolist() if
                        item.filename.replace('\\', '/').lower().endswith('/bin/x64/' + name.lower())]
                    if len(matches) != 1 or matches[0].file_size > 150 * 1024 * 1024:
                        raise ValueError('Unexpected NVIDIA NVRTC archive contents')
                    with bundle.open(matches[0]) as source, (target / name).open('wb') as output:
                        shutil.copyfileobj(source, output)
                    if sha(target / name) != digest:
                        raise ValueError('NVIDIA NVRTC library hash mismatch: ' + name)
            origin = 'verified-nvidia-redist'
    if not verified_pair(target):
        raise ValueError('NVIDIA NVRTC pair is incomplete or changed')
    receipt = {'schema': 1, 'component': 'cuda-nvrtc', 'toolkit_release': RELEASE,
        'nvrtc_version': VERSION, 'archive_url': ARCHIVE_URL, 'archive_sha256': ARCHIVE_SHA256,
        'license': 'https://docs.nvidia.com/cuda/eula/index.html',
        'license_file': 'notices/NVIDIA-CUDA-Toolkit.txt', 'license_sha256': LICENSE_SHA256,
        'driver_bundled': False, 'origin': origin,
        'files': {name: {'file': 'cuda/' + name, 'sha256': digest,
            'size': (target / name).stat().st_size} for name, digest in FILES.items()}}
    output = root / 'provenance/cuda-runtime.json'
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(receipt, indent=2) + '\n', encoding='utf-8')
    return receipt


if __name__ == '__main__':
    print(json.dumps(prepare(), indent=2))
