"""Check aligned-case event histories against independent initial loads and archived peaks."""
import json,subprocess,sys
from pathlib import Path
import numpy as np

root=Path(__file__).resolve().parents[1]
linear=json.loads((root/'mechanics/benchmark.json').read_text())
ps="""Set-Location D:/plymorph-experiments/labels
foreach($case in 'full','single_thick','double','overlap'){
 if(!(Test-Path "$case/event.json")){throw "Unfinished $case"}
 Get-Content "$case/event.json" -Raw
}"""
raw=subprocess.check_output([sys.executable,str(root/'recovery/remote.py'),ps])
runs=[json.loads(line) for line in raw.splitlines() if line.strip()]
assert len(runs)==4
out=root/'mechanics/aligned'
out.mkdir(exist_ok=True)
table=[]
for case,target,r in zip(['full','single_thick','double','overlap'],[34.50,49.19,54.45,49.16],runs):
    folder=root/'recovery/server/plymorph/runs/aligned'/case
    forces=np.loadtxt(folder/'results/reaction.csv',delimiter=',',skiprows=1,usecols=2)
    drop=np.flatnonzero((forces<=.9*np.maximum.accumulate(forces))&(np.maximum.accumulate(forces)>0))
    abq=float(forces[:drop[0]+1].max()/1000) if len(drop) else None
    if r['status']=='failed':
        failure=r['reason'].strip().splitlines()[-1]
        (out/(case+'_failure.json')).write_text(json.dumps(dict(case=case,failure=failure))+'\n')
        if case!='double' or not (root/'.venv/double_pivot.json').exists():
            table.append(dict(case=case,paper_kN=target,abaqus_kN=abq,status='failed'))
            continue
        r=json.loads((root/'.venv/double_pivot.json').read_text())
    assert r['status']=='drop',(case,r.get('reason',r['status']))
    u,f,count=np.asarray(r['history']).T
    assert np.all(np.diff(u)>=0) and np.all(np.diff(count)>=0)
    assert np.isclose(r['first_N'],linear[case]['linear_fpf_N'],rtol=1e-7)
    assert np.isclose(r['peak_N'],f.max()) and f[-1]<=.9*f.max()
    assert np.all(f[1:-1]>.9*np.maximum.accumulate(f)[1:-1])
    (out/(case+'.json')).write_text(json.dumps(r,allow_nan=False)+'\n')
    table.append(dict(case=case,paper_kN=target,abaqus_kN=abq,event_kN=r['peak_N']/1000,
                      error_pct=100*(r['peak_N']/1000/target-1),updates=r['updates']))
print(table)
(out/'comparison.json').write_text(json.dumps(table,indent=2)+'\n')
