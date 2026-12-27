"""Retrieve integration-point branch results and audit each state transition."""
import json,subprocess,sys
from pathlib import Path
import numpy as np
root=Path(__file__).resolve().parents[1]
out=root/'mechanics/aligned'
cases=['full','single_thick','double','overlap']

def check():
    linear=json.loads((root/'mechanics/benchmark.json').read_text())
    old={r['case']:r for r in json.loads((out/'comparison.json').read_text())}
    table=[]
    for case in cases:
        r=json.loads((out/(case+'_integrated.json')).read_text())
        assert r['status']=='drop'
        u,f,count=np.array(r['history']).T
        assert np.isfinite([u,f,count]).all()
        assert u[0]==f[0]==count[0]==0
        assert np.all(np.diff(u)>=0) and np.all(np.diff(count)>=0)
        jumps=np.flatnonzero(np.diff(count)>0)
        assert np.all(u[jumps]==u[jumps+1])
        assert len(jumps)==r['updates']==len(r['iterations'])-1
        assert 1<=min(r['iterations'])<=max(r['iterations'])<=10
        assert sum(r['failed_orientation_modes'])==count[-1]
        assert f[jumps[0]]==r['first_N']
        assert np.isclose(r['first_N'],linear[case]['linear_fpf_N'],rtol=1e-7)
        assert f.max()==r['peak_N'] and u[f.argmax()]==r['peak_mm']
        assert np.array_equal(np.flatnonzero((f<=.9*np.maximum.accumulate(f))&(u>0)),[len(u)-1])
        peak=f.max()/1000
        paper=old[case]['paper_kN']
        table.append(dict(case=case,paper_kN=paper,integrated_kN=peak,
                          error_pct=100*(peak/paper-1),abaqus_kN=old[case]['abaqus_kN'],
                          updates=len(jumps),max_iterations=max(r['iterations'])))
    return table

if __name__=='__main__':
    if '--fetch' in sys.argv:
        cmd="""Set-Location D:/plymorph-experiments/labels
foreach($case in 'full','single_thick','double','overlap'){
 Get-Content "$case/integrated.json" -Raw
}"""
        raw=subprocess.check_output([sys.executable,str(root/'recovery/remote.py'),cmd])
        rows=[json.loads(line) for line in raw.splitlines() if line.strip()]
        assert len(rows)==4
        for case,r in zip(cases,rows):
            (out/(case+'_integrated.json')).write_text(json.dumps(r,allow_nan=False)+'\n')
    report=check()
    print(report)
    (out/'integrated_comparison.json').write_text(json.dumps(report,indent=2)+'\n')
