"""Recreate selected balanced reinforcement maps and event-response curves."""
from pathlib import Path
import json
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.colors import ListedColormap,BoundaryNorm
from matplotlib.patches import Circle,Patch,Polygon
from matplotlib.lines import Line2D

root=Path(__file__).resolve().parents[1]
data=root/'mechanics/inverse_results'
maps=np.load(data/'selected.npz')
palette=['#f1f4f6','#175581','#008878','#e3ac36','#bf4b2d','#765995']
cmap=ListedColormap(palette)
fig=plt.figure(figsize=(9,6.3))
gs=fig.add_gridspec(3,3,left=.06,right=.98,top=.93,bottom=.13,hspace=.48,wspace=.28)
ax=fig.add_subplot(gs[2,:])
styles=['-','--','-.',':',(0,(5,2,1,2))]
for i,(seed,c) in enumerate(zip(maps['seed'],maps['counts'])):
    r=json.loads((data/f'event_{seed}.json').read_text())
    u,f,_=np.array(r['history']).T
    ax.plot(u,f/1000,ls=styles[i],lw=1.7,color=palette[i+1],label=str(seed))
    panel=fig.add_subplot(gs[i//3,i%3])
    mask=c.sum(0)
    z=(1+c.argmax(0))*(mask>0)
    panel.imshow(z.T,cmap=cmap,vmin=0,vmax=5,origin='lower',extent=[-45,45,-25,25],interpolation='nearest')
    for x,y in zip(*np.where(mask==2)):
        second=np.flatnonzero(c[:,x,y])[-1]+1
        a,b=(x-18)*2.5,(y-10)*2.5
        panel.add_patch(Polygon([(a,b),(a+2.5,b),(a+2.5,b+2.5)],fc=palette[second],ec='none'))
        panel.plot([a,a+2.5],[b,b+2.5],color='black',lw=.4)
    panel.add_patch(Circle((0,0),10,fc='white',ec='#40515a',lw=.8))
    panel.set_title(f"{seed}     {r['peak_N']/1000:.2f} kN",loc='left',fontsize=10)
    panel.set_xticks([-45,0,45])
    panel.set_yticks([-25,0,25])
    panel.tick_params(labelsize=8)
legend=fig.add_subplot(gs[1,2])
legend.axis('off')
legend.legend(handles=[Patch(color=p,label=label) for p,label in zip(palette,
    ['Base only','0° pair','±15°','±30°','±45°','±60°'])],frameon=False,loc='center left',fontsize=9)
legend.text(.05,.0,'Diagonal = two pairs',fontsize=8)
ax.set(xlabel='Axial displacement (mm)',ylabel='Reaction (kN)',xlim=(0,2.1),ylim=(0,46))
ax.grid(alpha=.2)
ax.legend(ncol=5,loc='upper left',fontsize=8,frameon=False)
ax.spines[['right','top']].set_visible(False)
fig.savefig(root/'paper/figures/inverse.png',dpi=135)
print([int(c.sum(0).max()) for c in maps['counts']])
