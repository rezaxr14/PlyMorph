"""Retrieve only complete linear label batches and audit every row."""
from pathlib import Path
import base64,hashlib,io,json,subprocess,sys,zipfile
import numpy as np

root=Path(__file__).resolve().parents[1]
def fetch(name):
    if name not in ('linear_v1','refine_v1'): raise ValueError(name)
    ps="""Set-Location D:/plymorph-experiments/labels/NAME
if(!(Test-Path checksums.json)){throw 'Batch unfinished'}
Add-Type -AssemblyName System.IO.Compression
$m=[IO.MemoryStream]::new()
$z=[IO.Compression.ZipArchive]::new($m,[IO.Compression.ZipArchiveMode]::Create,$true)
foreach($f in Get-ChildItem -File -Path *.jsonl,checksums.json,manifest.json){
 $o=$z.CreateEntry($f.Name).Open()
 $b=[IO.File]::ReadAllBytes($f.FullName)
 $o.Write($b,0,$b.Length)
 $o.Close()
}
$z.Dispose()
[Convert]::ToBase64String($m.ToArray())""".replace('NAME',name)
    raw=subprocess.check_output([sys.executable,str(root/'recovery/remote.py'),ps])
    z=zipfile.ZipFile(io.BytesIO(base64.b64decode(raw.strip(),validate=True)))
    dest=root/'.venv'/name
    dest.mkdir(exist_ok=True)
    for f in z.namelist():
        if Path(f).name!=f or ':' in f or not f.endswith(('.json','.jsonl')): raise ValueError(f)
        (dest/f).write_bytes(z.read(f))
    return dest

def audit(dest):
    source=root/'recovery/reproduced/candidates_v1.npz'
    d=dict(np.load(source))
    meta=json.loads((dest/'manifest.json').read_text())
    assert meta['source']==hashlib.sha256(source.read_bytes()).hexdigest()
    for name,h in meta['code'].items():
        assert h==hashlib.sha256((root/'mechanics'/name).read_bytes().replace(b'\r\n',b'\n')).hexdigest()
    checks=json.loads((dest/'checksums.json').read_text())
    rows=[]
    for name,h in sorted(checks.items()):
        data=(dest/name).read_bytes()
        assert hashlib.sha256(data).hexdigest()==h
        for line in data.splitlines():
            r=json.loads(line)
            i=len(rows)
            assert r['index']==i and r['sha256']==d['sha256'][i]
            assert r['split']==d['split'][i] and r['load']==d['load'][i]
            for key in ['linear_fpf_N','linear_fiber_N','stiffness_N_mm','gauge_fpf_N']:
                assert np.isfinite(r[key]) and r[key]>0
            assert r['linear_fpf_N']<=min(r['linear_fiber_N'],r['gauge_fpf_N'])
            assert r['within_mesh_budget']==(r['mesh_mass_pct']<=d['budget_pct'][i]+1e-8)
            rows.append(r)
    assert len(rows)==meta['count']
    print(len(rows),'rows, over budget',sum(not r['within_mesh_budget'] for r in rows))
    return rows

if __name__=='__main__':
    audit(fetch(sys.argv[1]))
