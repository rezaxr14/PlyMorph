"""Snapshot closed progressive histories; validate membership and first-drop semantics."""
from pathlib import Path
import base64,json,hashlib,subprocess,sys,io,zipfile
import numpy as np
from collect import audit,root

def snapshot(offset):
    ps="""Set-Location D:/plymorph-experiments/labels
Add-Type -AssemblyName System.IO.Compression
$m=[IO.MemoryStream]::new()
$z=[IO.Compression.ZipArchive]::new($m,[IO.Compression.ZipArchiveMode]::Create,$true)
$files=@(Get-Item event_manifest.json)
$files+=@(Get-ChildItem event_pilot/*.json | Sort-Object LastWriteTimeUtc,Name | Select-Object -Skip OFFSET -First 32)
foreach($f in $files){
 $b=[IO.File]::ReadAllBytes($f.FullName)
 $o=$z.CreateEntry($f.Name).Open()
 $o.Write($b,0,$b.Length)
 $o.Close()
}
$z.Dispose()
[Convert]::ToBase64String($m.ToArray())""".replace('OFFSET',str(offset))
    raw=subprocess.check_output([sys.executable,str(root/'recovery/remote.py'),ps])
    buf=base64.b64decode(raw.strip(),validate=True)
    z=zipfile.ZipFile(io.BytesIO(buf))
    manifest=json.loads(z.read('event_manifest.json'))
    labels=audit(root/'.venv/linear_v1')
    expected=[r['index'] for r in labels if r['split']=='train' and r['load']==0 and r['within_mesh_budget']]
    assert manifest['ids']==expected
    assert manifest['source']==hashlib.sha256((root/'recovery/reproduced/candidates_v1.npz').read_bytes()).hexdigest()
    assert set(manifest['code'])==set('event_batch event_pilot progressive integrated design membrane'.split())
    for k,h in manifest['code'].items():
        rev='cffe60fa19f4334dc8d69218c5e58543ea2dfa75' if k=='progressive' else 'd47481bdde3eb200253dee7c7cb5f4d381edc1f6'
        source=subprocess.check_output(['git','show',rev+':mechanics/'+k+'.py'],cwd=root)
        assert hashlib.sha256(source).hexdigest()==h
    assert manifest['labels']==hashlib.sha256((root/'.venv/linear_v1/checksums.json').read_bytes()).hexdigest()
    report={}
    for name in z.namelist():
        if name=='event_manifest.json': continue
        r=json.loads(z.read(name))
        i=r['index']
        assert name==f'{i}.json' and i in expected and i not in report
        assert r['sha256']==labels[i]['sha256'] and r['status'] in ['drop','failed','limit']
        if r['status']=='drop':
            u,f,d=np.array(r['history']).T
            assert np.isfinite([u,f,d]).all() and np.all(np.diff(d)>=0) and np.all(np.diff(u)>=0)
            assert np.isclose(r['first_N'],labels[i]['linear_fpf_N'],rtol=1e-7)
            assert r['peak_N']==f.max() and f[-1]<=.9*f.max() and np.all(f[1:-1]>.9*np.maximum.accumulate(f)[1:-1])
            assert r['updates']==len(r['iterations'])-1 and max(r['iterations'])<=10
        report[i]=dict(status=r['status'],peak_N=r.get('peak_N'),sha256=hashlib.sha256(z.read(name)).hexdigest())
    if len(report)!=32: raise RuntimeError('Incomplete group')
    dest=root/'.venv'/f'events_{offset:05}.zip'
    dest.write_bytes(buf)
    result=dict(sha256=hashlib.sha256(buf).hexdigest(),records=report)
    (root/'mechanics'/f'events_{offset:05}.json').write_text(json.dumps(result,indent=2)+'\n')
    print(len(report),sum(r['status']=='drop' for r in report.values()),result['sha256'])

if __name__=='__main__': snapshot(int(sys.argv[1]))
