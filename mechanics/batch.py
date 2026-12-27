"""Restartable candidate evaluations. Each completed shard is atomic."""
import argparse,hashlib,json,os,sys
from pathlib import Path
from concurrent.futures import ProcessPoolExecutor
for name in ('OPENBLAS_NUM_THREADS','OMP_NUM_THREADS','MKL_NUM_THREADS'):
    os.environ[name]='1'
import numpy as np
import scipy
from design import evaluate

def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()

def run(task):
    i,hole,counts,base,load,key,split,budget,refine=task
    if hashlib.sha256(bytes([*map(int,hole),int(base)])+counts.tobytes()).hexdigest()!=key:
        raise ValueError('Design hash mismatch')
    row=evaluate(hole,counts,int(base),float(load),refine)
    row.update(index=i,sha256=str(key),split=str(split),load=float(load),
               within_mesh_budget=bool(row['mesh_mass_pct']<=budget+1e-8))
    return json.dumps(row,allow_nan=False,separators=(',',':'))

def main():
    ap=argparse.ArgumentParser()
    ap.add_argument('archive',type=Path)
    ap.add_argument('output',type=Path)
    ap.add_argument('--workers',type=int,default=6)
    ap.add_argument('--refine',type=int,default=1)
    ap.add_argument('--limit',type=int,default=16384)
    args=ap.parse_args()
    dest=args.output
    dest.mkdir(exist_ok=True,parents=True)
    d=dict(np.load(args.archive,allow_pickle=False))
    size=min(len(d['hole']),args.limit)
    meta=dict(source=digest(args.archive),count=size,refine=args.refine,
              versions=[sys.version,np.__version__,scipy.__version__],
              code={k:digest(Path(__file__).with_name(k)) for k in ['batch.py','design.py','membrane.py']})
    manifest=dest/'manifest.json'
    if manifest.exists() and json.loads(manifest.read_text())!=meta:
        raise RuntimeError('Incompatible existing dataset')
    manifest.write_text(json.dumps(meta,indent=2))
    keys=['hole','counts','base_plies','load','sha256','split','budget_pct']
    with ProcessPoolExecutor(max_workers=args.workers) as pool:
        for start in range(0,size,256):
            path=dest/f'{start:05}.jsonl'
            stop=min(start+256,size)
            if path.exists():
                saved=[json.loads(x)['sha256'] for x in path.read_text().splitlines()]
                if saved==list(d['sha256'][start:stop]): continue
                raise RuntimeError('Invalid shard')
            jobs=((i,*(d[k][i] for k in keys),args.refine) for i in range(start,stop))
            rows=list(pool.map(run,jobs,chunksize=4))
            tmp=path.with_suffix('.tmp')
            tmp.write_text('\n'.join(rows)+'\n')
            tmp.replace(path)
            print(stop,flush=True)
    (dest/'checksums.json').write_text(json.dumps({p.name:digest(p) for p in sorted(dest.glob('*.jsonl'))},indent=2))

if __name__=='__main__': main()
