"""Exploratory area-level uncertainty with all layouts for an area kept together."""
from area_summary import summary,root,read,json
from itertools import product
import numpy as np
import matplotlib.pyplot as plt

def main():
    result=summary()
    assert result['matched']==20 and result['complete_groups']==8
    g=np.array([r['mean_gain_pct'] for r in result['groups']])
    boot=np.random.default_rng(14027).choice(g,(100000,8)).mean(1)
    signs=np.array(list(product([-1,1],repeat=8)))
    p=np.mean(abs((signs*g).mean(1))>=abs(g.mean())-1e-12)
    rows=read(root/'search_results/comparison.csv')
    linear=read(root/'rectangle_results/pairs.csv')
    stats=dict(area_mean_pct=float(g.mean()),bootstrap_95_pct=np.percentile(boot,[2.5,97.5]).tolist(),
               two_sided_sign_flip=float(p),positive_pairs=sum(float(r['peak_gain_pct'])>0 for r in rows.values()),
               mean_kN={},mean_mesh_mass_pct={})
    fig,ax=plt.subplots(figsize=(8,3.55),layout='constrained')
    offsets={}
    for size in range(36,44):
        group=[k for k in rows if int(rows[k]['blocks'])==size]
        offsets.update(zip(group,np.linspace(-.31,.31,len(group)) if len(group)>1 else [0]))
    for j,(name,color) in enumerate(zip(['NSGA-II','Flow 0','Flow 1','Flow 2'],
                                       ['#173F5C','#A34720','#00816e','#83569d'])):
        keys=[str(s) if not j else f'flow_{s}_{j-1}' for s in range(731,736)]
        stats['mean_kN'][name]=float(np.mean([float(rows[k]['free_peak_N']) for k in keys])/1000)
        stats['mean_mesh_mass_pct'][name]=float(np.mean([float(linear[k]['free_mass_pct']) for k in keys]))
        x=[int(rows[k]['blocks']) for k in keys]
        y=[float(rows[k]['peak_gain_pct']) for k in keys]
        ax.scatter(np.array(x)+[offsets[k] for k in keys],y,c=color,marker=['s','o','^','D'][j],label=name,s=34,zorder=3)
    ax.hlines(g,np.arange(36,44)-.32,np.arange(36,44)+.32,color='#222222',lw=1.4)
    ax.axhline(0,color='#565c65',ls='--',lw=.9)
    ax.set(xlabel='Reinforcement blocks per quadrant, counting both layers',
           ylabel='Peak difference (%)',xticks=np.arange(36,44))
    ax.spines[['top','right']].set_visible(False)
    ax.legend(loc='upper center',bbox_to_anchor=(.5,1.17),frameon=False,ncol=4)
    fig.savefig(root.parent/'paper/figures/paired_peaks.png',dpi=220)
    print(stats)
    (root/'search_results/area_inference.json').write_text(json.dumps(stats,indent=2)+'\n')

if __name__=='__main__': main()
