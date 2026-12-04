"""Check both executables on every prescribed export and count six complete traces."""
import concurrent.futures, hashlib, json, os, re, subprocess, tarfile, zipfile
from collections import Counter
from pathlib import Path
d=Path(os.environ['RUNNER_TEMP'])/'closure'
out=d/'evidence';out.mkdir(exist_ok=True)
with zipfile.ZipFile(d/'suite.zip') as z:
 z.extract('lean-arena-tests.tar.gz',d)
suite=d/'suite'
with tarfile.open(d/'lean-arena-tests.tar.gz') as t:
 t.extractall(suite,filter='data')
inputs=sorted(suite.rglob('*.ndjson'))
args=['--stdin','--nat-extension','--string-extension','--axiom-allow-all']
def check(f):
 name=f.relative_to(suite).as_posix()
 expected={'good':0,'bad':1}[name.split('/')[0]]
 row={'name':name,'expected':expected,'sha256':hashlib.sha256(f.read_bytes()).hexdigest()}
 for arm in ['baseline','candidate']:
  with f.open('rb') as src:
   try:r=subprocess.run([d/arm,*args,'--threads','2'],stdin=src,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL,timeout=180).returncode
   except subprocess.TimeoutExpired:r=124
  row[arm]=r
 return row
with concurrent.futures.ThreadPoolExecutor(2) as pool: rows=list(pool.map(check,inputs))
(out/'portable.json').write_text(json.dumps(rows,indent=2))
bad=[r for r in rows if r['baseline']!=r['expected'] or r['candidate']!=r['expected']]
print('Portable',len(rows),'failures',bad,flush=True)
assert len(rows)==238 and not bad
paths=['init-prelude','perf/repeated-subproblem','perf/proj-applied-struct','perf/let-ladder','perf/shared-subterm','perf/shift-cascade']
results=[]
for tag in paths:
 f=suite/'good'/(tag+'.ndjson'); assert f.is_file(),tag
 for round_id,arm in enumerate(('baseline','candidate','candidate','baseline')):
  cg=d/'cachegrind.out'
  with f.open('rb') as src:
   proc=subprocess.run(['valgrind','--tool=cachegrind','--cache-sim=no','--branch-sim=no','--cachegrind-out-file='+str(cg),d/arm,*args,'--threads','1'],stdin=src,capture_output=True,timeout=900)
  assert proc.returncode==0,(tag,proc.returncode,proc.stderr[-500:])
  ir=int(re.search(r'^summary:\s+(\d+)',cg.read_text(),re.M)[1]);results.append(dict(input=tag,round=round_id+1,arm=arm,Ir=ir));cg.unlink()
  (out/'measurements.json').write_text(json.dumps(results,indent=2))
 print(tag,results[-4:],flush=True)
