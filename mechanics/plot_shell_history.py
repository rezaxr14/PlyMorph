"""Load and energy histories for the five matched inverse-screening designs."""
from shell_energy import energy,folder,read,np,compare
import matplotlib.pyplot as plt

def plot():
    fig,axes=plt.subplots(2,1,figsize=(8,5.5),sharex=True,layout='constrained',
                          gridspec_kw={'height_ratios':[1.7,1]})
    colors=['#173F5C','#A34720','#00816e','#83569d','#996700']
    table=[]
    for seed,color in zip(range(731,736),colors):
        case=folder/'verified'/str(seed)
        if not case.exists(): continue
        r=compare(case)
        e=energy(case)
        table.append('%d & %.2f & %.2f & %+.2f & %.3f & %.2f' % (
            seed,r['membrane_peak_N']/1000,r['shell_peak_N']/1000,r['difference_pct'],
            e['max_through_peak_pct'],e['maximum_ratio']['artificial_pct'])+r'\\')
        t,u,f=np.loadtxt(case/'reaction.csv',delimiter=',',skiprows=1).T
        s=read(case/'summary.json')['energies']
        ae,ie=[np.array(s[k])[1:,1] for k in ('ALLAE','ALLIE')]
        axes[0].plot(u,f/1000,label=str(seed),color=color,lw=1.4)
        axes[0].scatter(r['peak_mm'],r['shell_peak_N']/1000,color=color,s=23)
        axes[1].plot(u[1:],100*ae/ie,color=color,lw=1.4)
        assert np.isclose((100*ae/ie).max(),e['maximum_ratio']['artificial_pct'])
    for ax in axes:
        ax.spines[['top','right']].set_visible(False)
        ax.set_xlim(0,3)
        ax.set_ylim(bottom=0)
        ax.grid(axis='y',color='#dde6ed')
    axes[0].set_ylabel('Reaction (kN)')
    axes[0].legend(loc='upper left',ncols=2,frameon=False,title='Design seed')
    axes[1].set_ylabel('Artificial / internal\nenergy (%)')
    axes[1].set_xlabel('Grip displacement (mm)')
    assert table
    (folder.parent.parent/'paper/shell_rows.tex').write_text('\n'.join(table)+'\n\\bottomrule\n')
    fig.savefig(folder.parent.parent/'paper/figures/shell_history.png',dpi=240)

if __name__=='__main__': plot()
