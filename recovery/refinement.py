"""Recompute refinement comparisons from archived histories, with linear interpolation."""
import csv,json
from pathlib import Path
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt

root=Path(__file__).resolve().parent
out=root/'reproduced'
fig,axes=plt.subplots(2,2,figsize=(10,6),sharex=True,sharey=True,layout='constrained')
rows=[]
for i,(layout,start,target) in enumerate([('single_thick',2.3440,49.19),('overlap',2.3253,49.16)]):
    for j,method in enumerate(['backward_euler','exponential']):
        ax=axes[i,j]
        for step,prefix in [(1,''),(2,'half'),(4,'quarter')]:
            if j: prefix='exp'+prefix
            base=root/'server/rectangle_check'
            folder=base/(prefix+'_'+layout) if prefix else root/'server/plymorph/runs/aligned'/layout
            maps=folder if prefix else base/'maps'/layout
            fiber={tuple(x) for x in json.loads((maps/'damage.json').read_text())[-1]['fiber']}
            x,y=np.loadtxt(folder/'results/reaction.csv',delimiter=',',skiprows=1,usecols=(1,2),unpack=True)
            assert np.all(np.diff(x)>0) and x[-1]==3
            y=y/1000
            peak=np.max(y[:np.flatnonzero(y<.9*np.maximum.accumulate(y))[0]])
            diff=jac=''
            if step>1:
                grid=np.unique(np.r_[start,x[x>start],prev[0][prev[0]>start]])
                a=np.interp(grid,x,y)
                b=np.interp(grid,*prev)
                def area(z):
                    return np.diff(grid)@((z[1:]+z[:-1])/2)
                diff=round(100*area(abs(a-b))/area(abs(b)),4)
                jac=round(len(fiber&last)/len(fiber|last),4)
            rows.append([layout,method,step,round(peak,5),target,round(100*(peak/target-1),3),len(fiber),diff,jac])
            prev,last=(x,y),fiber
            ax.plot(x,y,lw=1.4,label=f'{3.75/step:g} µm')
        ax.set_title(layout.replace('_',' ').title()+' / '+method.replace('_',' ').title(),loc='left')
        ax.set(xlim=(2.2,3),ylim=(0,52))
        ax.axhline(target,color='#444444',linestyle=':',label='Paper peak')
        ax.grid(alpha=.2)
        ax.spines[['right','top']].set_visible(False)
axes[0,0].legend(ncol=2,fontsize=8,loc='lower left')
fig.supxlabel('Displacement (mm)')
fig.supylabel('Reaction (kN)')
fig.savefig(out/'refinement.png',dpi=180)
with (out/'refinement.csv').open('w',newline='') as stream:
    w=csv.writer(stream)
    w.writerow('layout method divisor peak_kN paper_kN error_pct fiber_count tail_pct fiber_jaccard'.split())
    w.writerows(rows)

