"""Paired guidance trials with the five evolutionary training runs for context."""
import json,hashlib
from pathlib import Path
import numpy as np
import matplotlib.pyplot as plt

root=Path(__file__).resolve().parent
training=set()
generated=set()
groups=[[] for _ in range(4)]
for method in ('nsga','flow'):
    base=root/(method+'_results')
    for row in json.loads((base/'audit.json').read_text()):
        seed=row['seed']
        scale=row.get('scale',-1)
        name=str(seed) if scale<0 else f'flow_{seed}_{scale}'
        path=base/(name+'.npz')
        assert hashlib.sha256(path.read_bytes()).hexdigest()==row['sha256']
        with np.load(path) as data:
            maps=data['blocks']
            y=data['responses']
        assert len(y)==len(maps)==(500 if scale<0 else 64)
        assert np.all(y[:,2]<=15) and row['fine_mass_pct']<=15
        assert y[:,0].max()==row['first_N']==y[row['index'],0]
        keys={a.tobytes() for a in maps}
        if scale<0: training.update(keys)
        else:
            assert keys.isdisjoint(training)
            generated.update(keys)
        groups[scale+1].append([seed,row['first_N']/1000,row['fine_N']/1000])
a=np.array([sorted(g) for g in groups])
assert np.all(a[:,:,0]==np.arange(731,736))
print('Unique training, generated',len(training),len(generated))
print('Means',a[:,:,1:].mean(1))
print('Paired refined changes',a[3,:,2]-a[1,:,2])
fig,axes=plt.subplots(1,2,figsize=(8.3,3.1),sharey=True,layout='constrained')
for j,(ax,title) in enumerate(zip(axes,['Screening mesh','Refined mesh']),1):
    y=a[:,:,j]
    ax.set_title(title,loc='left',color='#173F5C',weight='bold')
    ax.plot([1,2,3],y[1:],color='#acc0ca',lw=1,zorder=1)
    for i,r in enumerate(y):
        ax.scatter([i]*5,r,s=20,color='#173F5C',zorder=2)
        ax.hlines(r.mean(),i-.19,i+.19,lw=2.5,color='#A34720',zorder=3)
    ax.axvline(.5,color='#b9c6cd',ls=':')
    ax.set_xticks(range(4),['NSGA-II','Flow 0','Flow 1','Flow 2'])
    ax.spines[['top','right','left']].set_visible(False)
    ax.set_axisbelow(True)
    ax.grid(axis='y',color='#e1e9ed')
axes[0].set_ylabel('First-ply onset (kN)')
fig.savefig(root.parent/'paper/figures/search.png',dpi=240)
