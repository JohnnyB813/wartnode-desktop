"""Exercise first-start CUDA calibration offline on a physical NVIDIA GPU."""
import argparse
import hashlib
import json
from pathlib import Path
import socket
import subprocess
import time
import uuid

ROOT = Path(__file__).resolve().parents[1]
MINER = ROOT / 'components/wartnode-miner.exe'


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--cache-only', action='store_true', help='Check the profile from the last first-start run')
    args = parser.parse_args()
    with socket.socket() as probe:
        probe.settimeout(.5)
        if probe.connect_ex(('127.0.0.1', 19456)) == 0:
            raise RuntimeError('Stop the managed node before offline calibration qualification')
    receipt_path = ROOT / 'evidence/ci/cuda-calibration.json'
    if args.cache_only:
        previous = json.loads(receipt_path.read_text(encoding='utf-8'))
        folder = (ROOT / previous['profile_file']).parents[1]
    else:
        folder = ROOT / 'work/ci' / ('cuda-calibration-' + uuid.uuid4().hex[:12])
    folder.mkdir(parents=True, exist_ok=True)
    output = folder / ('cached-console.txt' if args.cache_only else 'console.txt')
    command = [str(MINER), '--payout', '0000000000000000000000000000000000000000de47c9b2',
        '--threads', '2', '--backend', 'cuda', '--device', '0', '--gpu-limit', '30',
        '--profile-dir', str(folder / 'profiles')]
    with output.open('w', encoding='utf-8') as stream:
        process = subprocess.Popen(command, cwd=ROOT, stdout=stream, stderr=subprocess.STDOUT,
            creationflags=subprocess.CREATE_NO_WINDOW)
        try:
            deadline = time.monotonic() + (20 if args.cache_only else 360)
            profiles = []
            while time.monotonic() < deadline and process.poll() is None:
                if args.cache_only:
                    if 'Loaded adaptive quick profile' in output.read_text(encoding='utf-8', errors='replace'):
                        break
                else:
                    profiles = list((folder / 'profiles').glob('*.quick.json'))
                    if profiles:break
                time.sleep(.5)
            if not args.cache_only and not profiles:
                raise RuntimeError('CUDA calibration did not save a quick profile; inspect ' + str(output))
        finally:
            if process.poll() is None:
                process.terminate()
                process.wait(timeout=10)
    if args.cache_only:
        log = output.read_text(encoding='utf-8', errors='replace')
        if 'Loaded adaptive quick profile' not in log or 'Quick calibration measures' in log:
            raise RuntimeError('CUDA cached restart recalibrated or failed; inspect ' + str(output))
        previous['cached_restart_passed'] = True
        receipt_path.write_text(json.dumps(previous, indent=2) + '\n', encoding='utf-8')
        print(json.dumps({'cached_restart_passed': True, 'profile_file': previous['profile_file']}, indent=2))
        return
    reports = list((folder / 'profiles/runs').rglob('quick-calibration.json'))
    if len(reports) != 1 or len(profiles) != 1:
        raise RuntimeError('Expected one selected-device calibration report and profile')
    report = json.loads(reports[0].read_text(encoding='utf-8'))
    profile = json.loads(profiles[0].read_text(encoding='utf-8'))
    if len(report['gpu_probes']) != 1 or profile['selected']['threads'] != 2:
        raise RuntimeError('CUDA calibration ignored the selected GPU or CPU threads')
    receipt = {'physical_cuda_calibration_passed': True, 'gpu_limit_pct': 30,
        'gpu_probes': len(report['gpu_probes']), 'threads': profile['selected']['threads'],
        'selected': profile['selected'], 'elapsed_seconds': report['elapsed_seconds'],
        'node_connected': False, 'miner_sha256': hashlib.sha256(MINER.read_bytes()).hexdigest(),
        'profile_file': profiles[0].relative_to(ROOT).as_posix()}
    target = ROOT / 'evidence/ci/cuda-calibration.json'
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(json.dumps(receipt, indent=2) + '\n', encoding='utf-8')
    print(json.dumps(receipt, indent=2))


if __name__ == '__main__':
    main()
