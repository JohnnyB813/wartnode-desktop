import hashlib
import json
from pathlib import Path
import sys

root=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(root))
package=root/'dist/WartNode'
files=list(package.rglob('*'))
for file in files:
    name=file.name.lower()
    if file.is_file() and (name.endswith(('.db','.db3','.wartbackup','.wartprofile','.log')) or name=='icuuc.dll' or name.startswith('icudt') or any(part in name for part in ('cudart','nvcuda.dll','bzminer'))):
        raise SystemExit(f'Unexpected runtime or user data in package: {file.relative_to(package)}')
for required in ('WartNode.exe','WartNodeHelper.exe','_internal/components/manifest.json','_internal/assets/fonts/montserrat-variable.ttf','_internal/notices/NVIDIA-CUDA-Toolkit.txt'):
    if not (package/required).is_file():raise SystemExit('Missing package file: '+required)
manifest=json.loads((package/'_internal/components/manifest.json').read_text(encoding='utf-8'))
cuda=manifest['components']['cuda_runtime']
from scripts.ci.prepare_cuda_runtime import FILES as CUDA_FILES, LICENSE_SHA256
if cuda['driver_bundled'] is not False or cuda['files'].keys()!=CUDA_FILES.keys():
    raise SystemExit('Unexpected CUDA runtime manifest')
if hashlib.sha256((package/'_internal/notices/NVIDIA-CUDA-Toolkit.txt').read_bytes()).hexdigest()!=LICENSE_SHA256:
    raise SystemExit('CUDA license notice mismatch')
for name,digest in CUDA_FILES.items():
    entry=cuda['files'][name]
    path=package/'_internal/components'/entry['file']
    if entry['file']!='cuda/'+name or not path.is_file() or hashlib.sha256(path.read_bytes()).hexdigest()!=digest:
        raise SystemExit('CUDA compiler mismatch: '+name)
cuda_prefixes=('cuda','cublas','cufft','cusparse','cusolver','curand','cudnn','cupti',
    'nvapi','nvblas','nvcuda','nvjpeg','nvjitlink','nvml','nvptxcompiler','nvrtc','nvvm','npp')
allowed_cuda={'_internal/components/cuda/'+name for name in CUDA_FILES}
unexpected=[p for p in files if p.is_file() and p.name.lower().endswith('.dll')
    and p.name.lower().startswith(cuda_prefixes)
    and p.relative_to(package).as_posix() not in allowed_cuda]
if unexpected:raise SystemExit('Unexpected CUDA or driver DLL in package: '+str(unexpected[0]))
context=json.loads((package/'provenance/build-context.json').read_text(encoding='utf-8'))
if context['application']!=manifest['application'] or (package/'provenance/build.json').exists():
    raise SystemExit('Stale bundled build receipt')
for component in (name for name,entry in manifest['components'].items() if 'file' in entry):
    info=manifest['components'][component]
    data=(package/'_internal/components'/info['file']).read_bytes()
    if hashlib.sha256(data).hexdigest()!=info['sha256']:raise SystemExit('Component hash mismatch: '+component)
    if context['components'][component]!=info['sha256']:raise SystemExit('Build context component mismatch: '+component)
receipt={'files':sum(p.is_file() for p in files),'bytes':sum(p.stat().st_size for p in files if p.is_file()),
         'network':'mainnet','cuda_compiler_bundled':True,'cuda_driver_bundled':False,'bzminer_bundled':False,'user_data_bundled':False,
         'gui_sha256':hashlib.sha256((package/'WartNode.exe').read_bytes()).hexdigest()}
(root/'evidence/package-audit.json').write_text(json.dumps(receipt,indent=2),encoding='utf-8')
print(json.dumps(receipt,indent=2))
