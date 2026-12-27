"""Verify recovered simulation evidence against independent recorded values."""
from pathlib import Path
import csv, hashlib, json
root=Path(__file__).resolve().parent
server=root/'server'
manifest=json.loads((root/'server_manifest.json').read_text())
private_index='plymorph/reports/archive.csv'
if not (server/private_index).exists():
    manifest.pop(private_index,None)
    print('Public snapshot excludes the private archive index')
for path,digest in manifest.items():
    if hashlib.sha256((server/path).read_bytes()).hexdigest()!=digest:
        raise ValueError(path)
matches={}
for name,record in json.loads((root/'reproduced/deck_checks.json').read_text()).items():
    matches[name]=[k for k,v in manifest.items() if v==record['sha256'] and k.endswith('/model.inp')]
    assert matches[name],name
rows=[]
for record in csv.DictReader((root/'reported_relaxation.csv').open()):
    name=record['layout']
    step={'1':'','2':'half','4':'quarter'}[record['step_divisor']]
    exp=record['method']=='exponential'
    prefix=('exp' if exp else '')+step
    key=prefix+'_'+name if prefix else name
    folder=server/'rectangle_check'/key if prefix else server/'plymorph/runs/aligned'/name
    maps=folder if prefix else server/'rectangle_check/maps'/name
    meta=json.loads((folder/'inputs.json').read_text(encoding='utf-8-sig'))
    for file,h in meta['hashes'].items():
        assert hashlib.sha256((folder/file).read_bytes()).hexdigest()==h
    assert (folder/'umat.for').read_bytes()==(root/'reproduced'/('exponential.for' if exp else 'umat.for')).read_bytes()
    assert int((folder/'solver.exit').read_text())==0
    with (folder/'results/reaction.csv').open() as stream:
        data=[(float(x['displacement_mm']),float(x['reaction_N'])) for x in csv.DictReader(stream)]
    assert abs(data[-1][0]-3)<1e-5
    peak=0
    for u,f in data:
        peak=max(f,peak)
        if peak and f<=.9*peak:break
    else:raise ValueError(key)
    assert abs(peak/1000-float(record['peak_kN']))<=.000501
    frame=json.loads((maps/'damage.json').read_text())[-1]
    assert frame['time']==1 and len(frame['fiber'])==int(record['damaged_elements'])
    expected=4032*12+1792*4+4*(1792 if name=='single_thick' else 1280)
    rows.append(dict(job=key,peak_N=peak,drop_mm=u,points=len(data),fiber_elements=len(frame['fiber']),
                     sampled_pairs=frame['element_section_pairs'],intended_pairs=expected))
(root/'server_audit.json').write_text(json.dumps(dict(matches=matches,verified_runs=rows),indent=2)+'\n')
print(len(manifest),len(matches),len(rows))
