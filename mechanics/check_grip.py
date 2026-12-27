"""Compare fixed-count grip spacing variants with the original clamped runs."""
import json,sys,subprocess,csv
from pathlib import Path
from grip import grade,solve,read,np
from benchmark import ROOT

out=Path(__file__).parent/'grip_results'
out.mkdir(exist_ok=True)
if '--fetch' in sys.argv:
    cmd="""Set-Location D:/plymorph-experiments/labels
Get-ChildItem single_thick/grip_*.json,overlap/grip_*.json | ForEach-Object {Get-Content $_.FullName -Raw}"""
    data=subprocess.check_output([sys.executable,str(out.parents[1]/'recovery/remote.py'),cmd])
    jobs=[json.loads(line) for line in data.splitlines() if line.strip()]
    for j in jobs:
        assert j['case'] in ['single_thick','overlap']
        file=out/f"{j['case']}_{j['sx']:g}_{j['sy']:g}.json"
        file.write_text(json.dumps(j,allow_nan=False)+'\n')
table=[]
for case in ['single_thick','overlap']:
    source=read(ROOT/case/'model.inp')
    for x,y in [(1,1),(.5,.5),(1.5,1.5),(.5,1),(1,.5)]:
        file=out/f'{case}_{x:g}_{y:g}.json' if (x,y)!=(1,1) else out.parent/'aligned'/f'{case}_integrated.json'
        j=json.loads(file.read_text())
        assert j['status']=='drop' and max(j['iterations'])<=10
        u,f,d=np.asarray(j['history']).T
        assert np.all(np.diff(u)>=0) and np.all(np.diff(d)>=0)
        assert f.max()==j['peak_N'] and f[-1]<=.9*f.max()
        assert np.all(f[1:-1]>.9*np.maximum.accumulate(f)[1:-1])
        mesh=grade(source,x,y)
        check=solve(*mesh)
        assert np.isclose(check['linear_fpf_N'],j['first_N'],rtol=1e-7)
        assert abs(check['critical_xy_mm'][0])>95
        table.append([case,x,y,len(mesh[1]),check['stiffness_N_mm'],check['gauge_fpf_N'],j['first_N'],j['fiber_N'],j['peak_N'],j['peak_mm']])
with (out/'sensitivity.csv').open('w',newline='') as f:
    w=csv.writer(f)
    w.writerow('case axial transverse elements axial_N_mm central_N first_N fiber_N peak_N peak_mm'.split())
    w.writerows(table)
for row in table: print(*row[:3],*[round(v,2) for v in row[5:]])
