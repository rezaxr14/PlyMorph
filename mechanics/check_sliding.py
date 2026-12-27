"""Controlled departure from the paper's clamped grips."""
from pathlib import Path
import sys,subprocess,json
import numpy as np
from benchmark import ROOT,read

out=Path(__file__).parent/'aligned'
cases=['single_thick','overlap']
if '--fetch' in sys.argv:
    ps="""Set-Location D:/plymorph-experiments/labels
foreach($case in 'single_thick','overlap'){ Get-Content "$case/sliding.json" -Raw }"""
    raw=subprocess.check_output([sys.executable,str(out.parents[1]/'recovery/remote.py'),ps])
    data=[json.loads(line) for line in raw.splitlines() if line.strip()]
    assert len(data)==2
    for case,row in zip(cases,data):
        (out/(case+'_sliding.json')).write_text(json.dumps(row)+'\n')

table=[]
for case in cases:
    baseline=ROOT/case
    slide=ROOT.parents[2]/'rectslide_check'/('slide_'+case)
    assert (baseline/'umat.for').read_bytes()==(slide/'umat.for').read_bytes()
    deck=(baseline/'model.inp').read_text()
    old='GRIP_LEFT, 1, 2, 0.\nGRIP_RIGHT, 2, 2, 0.'
    assert deck.count(old)==1
    assert deck.replace(old,'GRIP_LEFT, 1, 1, 0.\n2531, 2, 2, 0.')==(slide/'model.inp').read_text()
    n,c,*_=read(baseline/'model.inp')
    frames=json.loads((ROOT.parents[3]/'coverage'/case/'coverage.json').read_text())
    ids=next(f['all_points']['fiber'] for f in frames if f['all_points']['fiber'])
    centers=abs(n[c[np.array(ids)-1]].mean(1))
    assert len(ids)==4 and (centers[:,0]>98).all() and (centers[:,1]>24).all()
    complete=int((slide/'solver.exit').read_text())==0
    folder=slide/('results' if complete else 'preview')
    x,y=np.loadtxt(folder/'reaction.csv',delimiter=',',skiprows=1,usecols=(1,2),unpack=True)
    stop=np.flatnonzero((y<=.9*np.maximum.accumulate(y))&(x>0))[0]
    r=json.loads((out/(case+'_sliding.json')).read_text())
    u,f,count=np.array(r['history']).T
    assert r['status']=='drop' and max(r['iterations'])<=10
    assert np.all(np.diff(u)>=0) and np.all(np.diff(count)>=0)
    assert f.max()==r['peak_N'] and f[-1]<=.9*f.max()
    table.append(dict(case=case,sliding_abaqus_kN=float(y[:stop].max()/1000),completed=complete,
                      last_mm=float(x[-1]),sliding_event_kN=r['peak_N']/1000,
                      sliding_first_kN=r['first_N']/1000))
print(table)
(out/'sliding_comparison.json').write_text(json.dumps(table,indent=2)+'\n')
