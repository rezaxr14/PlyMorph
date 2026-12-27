"""Package audited batches, compare resolutions, and record quality controls."""
from collect import root,audit
import numpy as np
import json,hashlib,zipfile

def package(name):
    src=root/'.venv'/name
    rows=audit(src)
    manifest=json.loads((src/'manifest.json').read_text())
    assert manifest['refine']==(1 if name=='linear_v1' else 2)
    assert len(rows)==(16384 if name=='linear_v1' else 1024)
    target=src.with_suffix('.zip')
    with zipfile.ZipFile(target,'w') as z:
        for path in sorted(src.glob('*.json*')):
            z.writestr(zipfile.ZipInfo(path.name),path.read_bytes(),compress_type=zipfile.ZIP_DEFLATED)
    return rows,hashlib.sha256(target.read_bytes()).hexdigest()

def main():
    coarse,h1=package('linear_v1')
    fine,h2=package('refine_v1')
    keys=['stiffness_N_mm','linear_fpf_N','linear_fiber_N','gauge_fpf_N']
    pilot=[json.loads(l) for l in (root/'.venv/pilot/00000.jsonl').read_text().splitlines()]
    assert len(pilot)==256
    assert all(a['sha256']==b['sha256'] for a,b in zip(coarse,pilot))
    drift=max(abs(a[k]/b[k]-1) for k in keys for a,b in zip(coarse,pilot))
    assert drift<1e-8
    report=dict(archive_sha256={'linear_v1.zip':h1,'refine_v1.zip':h2},
                pilot_max_relative_difference=drift,
                exclude_over_budget=[r['index'] for r in coarse if not r['within_mesh_budget']],
                coarse_count=len(coarse),fine_count=len(fine),sensitivity_pct={})
    for key in keys:
        delta=np.array([100*abs(a[key]/b[key]-1) for a,b in zip(coarse,fine)])
        report['sensitivity_pct'][key]=dict(median=float(np.median(delta)),p95=float(np.percentile(delta,95)),
                                            maximum=float(delta.max()),above_5=int((delta>5).sum()))
    text=json.dumps(report,indent=2)
    print(text)
    (root/'mechanics/label_audit.json').write_text(text+'\n')

if __name__=='__main__': main()
