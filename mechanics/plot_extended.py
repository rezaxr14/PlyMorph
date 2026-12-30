"""Plot thin coupon reactions and orientation-level flags, preserving displacement jumps."""
import matplotlib.pyplot as plt
from check_drops import root, read, np

def curves(level):
    r = read(root/'coupon_results'/f'extended_{level}.json')
    u,f,d = np.array(r['history']).T
    flags = np.array(r['mode_history'])[np.cumsum(np.r_[False,np.diff(d)>0])]
    np.testing.assert_array_equal(flags.sum(axis=1),d)
    assert (np.diff(flags,axis=0)>=0).all()
    # Three active orientations per cell. Positive and negative signs count separately.
    frac = 100*flags/(3*1600*level**2)
    return u,f/1000,frac[:,:2].sum(1),frac[:,2:].sum(1)

def plot(levels):
    fig,(load,fiber,matrix)=plt.subplots(3,1,sharex=True,figsize=(8,7),
        gridspec_kw={'height_ratios':[2,1,1]},layout='constrained')
    for level,color in zip(levels,['#15518d','#ca5100','#00846d']):
        u,f,ff,fi=curves(level)
        j=f.argmax()
        print(level,u[j],f[j],ff[j],fi[j],ff[-1],fi[-1])
        load.plot(u,f,color=color,lw=1.6,label=f'{1600*level**2:,} elements')
        load.scatter(u[j],f[j],color=color,s=28)
        for ax,y in [(fiber,ff),(matrix,fi)]:
            ax.step(u,y,where='post',color=color,lw=1.5)
    load.legend(frameon=False,ncol=len(levels),loc='upper center')
    load.set_ylim(0,32)
    load.set_title('Thin open-hole coupon   /   12 plies',loc='left',weight='bold')
    load.set_ylabel('Reaction (kN)')
    fiber.set_ylabel('Fiber flags\nper 100 sites')
    matrix.set_ylabel('Interfiber flags\nper 100 sites')
    matrix.set_xlabel('End displacement (mm)')
    for ax in (load,fiber,matrix):
        ax.set_xlim(0,3)
        ax.set_ylim(bottom=0)
        ax.spines[['top','right']].set_visible(False)
        ax.grid(alpha=.2)
    fig.savefig(root/'coupon_results'/'extended.png',dpi=160)

if __name__=='__main__':
    plot([1,2,4])
