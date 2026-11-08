"""Verify the restricted engine and actual GPU work without a pool or funds."""
import json
from pathlib import Path
import subprocess

root=Path(__file__).resolve().parents[1]
miner=root/'components/wartnode-miner.exe'
results=[]
for args in (['--pool','example.com:3456'],['--port','3456'],['--backend','cpu','--payout','0000000000000000000000000000000000000000de47c9b2'],['--nvrtc-library','unexpected.dll'],['--gpu-limit','4'],['--gpu-limit','96'],['--gpu-limit','50.5']):
    result=subprocess.run([str(miner),*args],stdout=subprocess.PIPE,stderr=subprocess.PIPE,timeout=10)
    if result.returncode==0:raise SystemExit('Forbidden miner option was accepted: '+str(args))
    results.append({'args':args,'rejected':True,'reason':result.stderr.decode('utf-8','replace').strip()})
devices=subprocess.run([str(miner),'--devices'],stdout=subprocess.PIPE,stderr=subprocess.PIPE,timeout=25,check=True)
hardware=json.loads(devices.stdout)
if not hardware.get('opencl') and not hardware.get('cuda'):raise SystemExit('A supported GPU is required for qualification')
results.append({'hardware':hardware})
benchmarks={}
for backend in ('opencl','cuda'):
    if not hardware.get(backend):continue
    benchmark=subprocess.run([str(miner),'--benchmark','--duration','5','--backend',backend,'--threads','2','--gpu-limit','60'],stdout=subprocess.PIPE,stderr=subprocess.PIPE,timeout=90,check=True)
    text=benchmark.stdout.decode('utf-8','replace')
    data=json.loads(text[text.find('{'):])
    expected='CUDA' if backend=='cuda' else 'OpenCL'
    if not data.get('correctness_passed') or data.get('backend')!=expected:
        raise SystemExit('GPU benchmark correctness or backend did not match: '+backend)
    if data.get('gpu_limit_pct')!=60 or not data.get('gpu_scan_busy_pct'):
        raise SystemExit('GPU budget evidence is missing: '+backend)
    benchmarks[backend]=data
(root/'evidence/miner-hardware.json').write_text(json.dumps(benchmarks,indent=2),encoding='utf-8')
(root/'evidence/miner-policy.json').write_text(json.dumps(results,indent=2),encoding='utf-8')
print(json.dumps({'policy_checks':len(results)-1,'backends':list(benchmarks),'correctness_passed':True},indent=2))
