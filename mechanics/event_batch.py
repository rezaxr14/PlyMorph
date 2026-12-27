"""Resume full-plane experimental PFA on the uniaxial training subset."""
from event_pilot import run,Path,np,json,ProcessPoolExecutor
import hashlib
from concurrent.futures import as_completed

def digest(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()

def main():
    dest=Path('event_pilot')
    dest.mkdir(exist_ok=True)
    d=dict(np.load('candidates_v1.npz'))
    linear=Path('linear_v1')
    assert digest('candidates_v1.npz')==json.loads((linear/'manifest.json').read_text())['source']
    jobs=[]
    for name,h in sorted(json.loads((linear/'checksums.json').read_text()).items()):
        assert digest(linear/name)==h
        for line in (linear/name).read_text().splitlines():
            row=json.loads(line)
            i=row['index']
            if d['split'][i]!='train' or d['load'][i]!=0 or not row['within_mesh_budget']: continue
            assert row['sha256']==d['sha256'][i] and row['load']==0
            jobs.append((i,d['hole'][i],d['counts'][i],int(d['base_plies'][i]),row['sha256'],row['linear_fpf_N']))
    ids=[j[0] for j in jobs]
    assert len(set(ids))==len(ids)
    code={k:digest(k+'.py') for k in ['event_batch','event_pilot','progressive','integrated','design','membrane']}
    meta=dict(ids=ids,code=code,source=digest('candidates_v1.npz'),labels=digest(linear/'checksums.json'))
    manifest=Path('event_manifest.json')
    if manifest.exists() and json.loads(manifest.read_text())!=meta:
        raise ValueError('Run provenance changed')
    manifest.write_text(json.dumps(meta,indent=2))
    pending=[]
    for j in jobs:
        path=dest/f'{j[0]}.json'
        if not path.exists():
            pending.append(j)
            continue
        r=json.loads(path.read_text())
        assert r['sha256']==j[4] and r['index']==j[0] and r['status'] in ['failed','limit','drop']
    print('total',len(ids),'pending',len(pending),flush=True)
    with ProcessPoolExecutor(8) as pool:
        futures=[pool.submit(run,j) for j in pending]
        for f in as_completed(futures):
            print(*f.result(),flush=True)
    checks={str(i):digest(dest/f'{i}.json') for i in ids}
    Path('event_checksums.json').write_text(json.dumps(checks,indent=2))

if __name__=='__main__': main()
