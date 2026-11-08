"""Verify extracted-package CUDA correctness and loaded compiler DLL locations."""
import ctypes
from ctypes import wintypes
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import threading
import time

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from wartnode.installed import verify_bundle
from wartnode import __version__
from scripts.ci.prepare_cuda_runtime import FILES


def main():
    extracted = json.loads((ROOT / 'evidence/extracted-package.json').read_text(encoding='utf-8'))
    package = Path(extracted['directory']).resolve()
    if not package.is_relative_to((ROOT / 'work').resolve()):
        raise ValueError('Expected a local extracted package')
    verify_bundle(package, __version__)
    miner = package / '_internal/components/wartnode-miner.exe'
    environment = {key: value for key, value in os.environ.items()
        if not key.upper().startswith(('CUDA', 'NVRTC', 'BRMINER_', 'WART_'))}
    environment['PATH'] = os.pathsep.join((str(Path(os.environ['SystemRoot']) / 'System32'), os.environ['SystemRoot']))
    psapi = ctypes.WinDLL('psapi', use_last_error=True)
    psapi.EnumProcessModulesEx.argtypes = [wintypes.HANDLE, ctypes.POINTER(wintypes.HMODULE),
        wintypes.DWORD, ctypes.POINTER(wintypes.DWORD), wintypes.DWORD]
    psapi.GetModuleFileNameExW.argtypes = [wintypes.HANDLE, wintypes.HMODULE,
        wintypes.LPWSTR, wintypes.DWORD]
    process = subprocess.Popen([str(miner), '--benchmark', '--backend', 'cuda', '--device', '0',
        '--threads', '2', '--duration', '5', '--gpu-limit', '30'], stdout=subprocess.PIPE,
        stderr=subprocess.PIPE, env=environment, creationflags=subprocess.CREATE_NO_WINDOW)
    captured = []
    reader = threading.Thread(target=lambda: captured.append(process.communicate()), daemon=True)
    reader.start()
    modules = set()
    started = time.monotonic()
    while process.poll() is None:
        array = (wintypes.HMODULE * 1024)()
        needed = wintypes.DWORD()
        if psapi.EnumProcessModulesEx(int(process._handle), array, ctypes.sizeof(array),
                ctypes.byref(needed), 3):
            for module in array[:min(1024, needed.value // ctypes.sizeof(wintypes.HMODULE))]:
                path = ctypes.create_unicode_buffer(32768)
                if psapi.GetModuleFileNameExW(int(process._handle), module, path, len(path)):
                    if any(token in Path(path.value).name.lower() for token in ('nvrtc', 'nvcuda')):
                        modules.add(Path(path.value).resolve())
        if time.monotonic() - started > 90:
            process.kill()
            raise RuntimeError('Packaged CUDA benchmark exceeded 90 seconds')
        time.sleep(.1)
    reader.join(timeout=5)
    if not captured or process.returncode:
        raise RuntimeError('Packaged CUDA benchmark failed: ' + (captured[0][1].decode(errors='replace') if captured else 'no output'))
    output = captured[0][0].decode('utf-8', 'replace')
    result = json.loads(output[output.find('{'):])
    if result['backend'] != 'CUDA' or not result['correctness_passed'] or result['cancelled']:
        raise RuntimeError('Packaged CUDA proof check failed')
    for name in FILES:
        expected = (package / '_internal/components/cuda' / name).resolve()
        if expected not in modules:
            raise RuntimeError('Packaged miner did not load bundled ' + name)
    if any('nvcuda.dll' == path.name.lower() and path.is_relative_to(package) for path in modules):
        raise RuntimeError('A display driver DLL was bundled')
    samples = result['gpu_scan_busy_pct']
    if not samples or not 0 < sum(samples) / len(samples) < 50:
        raise RuntimeError('Packaged 30% GPU pacing is outside the expected range')
    receipt = {'all_passed': True, 'offline': True, 'backend': 'CUDA',
        'correctness_passed': True, 'gpu_limit_pct': result['gpu_limit_pct'],
        'gpu_scan_busy_mean_pct': sum(samples) / len(samples),
        'miner_sha256': hashlib.sha256(miner.read_bytes()).hexdigest(),
        'bundled_nvrtc_loaded': sorted(path.name for path in modules if 'nvrtc' in path.name.lower()),
        'driver_bundled': False, 'toolkit_environment_removed': True,
        'archive_sha256': extracted['archive_sha256']}
    target = ROOT / 'evidence/ci/bundled-cuda.json'
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(json.dumps(receipt, indent=2) + '\n', encoding='utf-8')
    print(json.dumps(receipt, indent=2))


if __name__ == '__main__':
    main()
