"""Plot verified aligned histories and the clamped corner mesh study."""
from pathlib import Path
import json,csv
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.lines import Line2D

root=Path(__file__).resolve().parents[1]
source=root/'mechanics'
dest=root/'paper/figures'
dest.mkdir(parents=True,exist_ok=True)
plt.rcParams.update({'font.size':9,'axes.spines.top':False,'axes.spines.right':False,
                     'axes.titleweight':'bold','svg.hashsalt':'plymorph'})
navy='#1c5077'
orange='#bc541d'
fig,axes=plt.subplots(2,2,figsize=(8.3,5.6),sharex=True,sharey=True)
refs=json.loads((source/'aligned/integrated_comparison.json').read_text())
for ax,ref,name in zip(axes.flat,refs,['Single thin','Single thick','Double strips','Overlap']):
    case=ref['case']
    deck=root/'recovery/server/plymorph/runs/aligned'/case
    x,y=np.loadtxt(deck/'results/reaction.csv',delimiter=',',skiprows=1,usecols=(1,2),unpack=True)
    row=json.loads((source/'aligned'/f'{case}_integrated.json').read_text())
    u,f,_=np.array(row['history']).T
    ax.plot(x,y/1000,lw=1.6,color=navy,label='Archived Abaqus')
    ax.plot(u,f/1000,lw=1.5,color=orange,label='Event-driven membrane')
    ax.axhline(ref['paper_kN'],ls='--',color='#5d666a',lw=1,label='Paper peak')
    ax.set_title(name,loc='left')
    ax.set(xlim=(0,3),ylim=(0,60))
    ax.grid(alpha=.15)
fig.supxlabel('Axial displacement (mm)',fontsize=10,y=.08)
fig.supylabel('Reaction (kN)',fontsize=10,x=.025)
fig.legend(*axes[0,0].get_legend_handles_labels(),loc='lower center',ncol=3,frameon=False)
fig.subplots_adjust(left=.1,right=.97,top=.94,bottom=.18,wspace=.1,hspace=.27)
fig.savefig(dest/'aligned.png',dpi=320)
with (source/'grip_results/sensitivity.csv').open() as f:
    data=list(csv.DictReader(f))
fig,axes=plt.subplots(1,2,figsize=(8.3,3.8),sharey=True)
for ax,col,title in zip(axes,['first_N','peak_N'],['First-ply failure','Peak before first 10% drop']):
    for j,(label,color,marker) in enumerate([('Single thick',navy,'o'),('Overlap',orange,'s')]):
        rows=data[5*j:5*j+5]
        y=np.arange(5)+(j-.5)*.21
        val=[float(r[col])/1000 for r in rows]
        ax.scatter(val,y,color=color,marker=marker,label=label,s=30)
        for xx,yy in zip(val,y): ax.text(xx+.25,yy,f'{xx:.2f}',va='center',fontsize=8,color=color)
    ax.set_title(title,loc='left')
    ax.set_xlabel('Reaction (kN)')
    ax.set_yticks(range(5),['1 × 1','0.5 × 0.5','1.5 × 1.5','0.5 × 1','1 × 0.5'])
    ax.grid(axis='x',alpha=.2)
    ax.set_xlim((13.8,22) if col=='first_N' else (37.8,48))
axes[0].invert_yaxis()
axes[0].set_ylabel('Axial × transverse spacing factor')
fig.legend(*axes[0].get_legend_handles_labels(),loc='lower center',ncol=2,frameon=False)
fig.subplots_adjust(left=.16,right=.98,top=.89,bottom=.24,wspace=.13)
fig.savefig(dest/'grips.png',dpi=320)
