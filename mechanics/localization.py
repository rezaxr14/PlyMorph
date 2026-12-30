"""Projected area of cells with at least one activated orientation per failure family."""
from coupon_refinement import coupon, gradients, np, out, json

def summarize(mask, area, gap):
    total = area[mask].sum()
    if not total:
        return dict(area_mm2=0., mean_gap_mm=None, farthest_mm=None)
    return dict(area_mm2=float(total), mean_gap_mm=float(np.average(gap[mask],weights=area[mask])),
                farthest_mm=float(gap[mask].max()))

def states(level):
    nodes,conn,_,_ = coupon(level,12)
    vertices = nodes[conn]
    area = 4*gradients(vertices,0,0)[1]
    gap = np.linalg.norm(vertices.mean(axis=1),axis=1)-10
    assert gap.min()>0
    # End-zone boundary cuts some cells. Clip their axial extent exactly in the rectangular wings.
    x = np.abs(vertices[:,:,0])
    end_fraction = np.clip((x.max(1)-75)/np.maximum(np.ptp(x,axis=1),1.e-12),0,1)
    np.testing.assert_allclose(area@end_fraction,2500.)
    def metrics(mask):
        summary = summarize(mask,area,gap)
        summary['ends_mm2'] = float((area[mask]*end_fraction[mask]).sum())
        summary['central_mm2'] = summary['area_mm2']-summary['ends_mm2']
        return summary
    with np.load(out/f'activation_{level}.npz') as data:
        first = data['first']
    ref = json.loads((out/f'extended_{level}.json').read_text())
    assert first.shape == (len(conn),3,4)
    assert first.max()==ref['updates']
    counts = np.stack([np.bincount(mode.ravel(), minlength=ref['updates']+1)
                       for mode in np.moveaxis(first,2,0)],axis=1)
    counts[0] = 0
    np.testing.assert_array_equal(counts.cumsum(0),ref['mode_history'])
    u,f,d = np.array(ref['history']).T
    step = np.cumsum(np.r_[False,np.diff(d)>0])
    np.testing.assert_array_equal(counts.sum(1).cumsum()[step],d)
    drop = np.flatnonzero((u>0)&(f<=.9*np.maximum.accumulate(f)))[0]
    indices = {'peak':int(f.argmax()),'before_drop':drop-1,'first_drop':drop,
               'settled_drop':u.searchsorted(u[drop],side='right')-1}
    for value in [1.,1.1,1.2,1.4,1.6,2.,3.]:
        indices[str(value)] = u.searchsorted(value,side='right')-1
    rows, maps = {}, {}
    for key,i in indices.items():
        active = (first>0)&(first<=step[i])
        fiber = active[:,:,:2].any(axis=(1,2))
        inter = active[:,:,2:].any(axis=(1,2))
        maps[key] = fiber.astype(int)+2*inter
        rows[key] = dict(state=int(step[i]), recorded_mm=float(u[i]),
                         fiber=metrics(fiber), interfiber=metrics(inter),
                         union=metrics(fiber|inter))
    return vertices, rows, maps

def report(levels):
    import matplotlib.pyplot as plt
    from matplotlib.collections import PolyCollection
    from matplotlib.patches import Patch
    colors = ['#eff2f5','#dc6125','#3176aa','#462863']
    keys = ['1.0','peak','settled_drop','1.6','3.0']
    fig,axes = plt.subplots(len(levels),len(keys),figsize=(11,2.15*len(levels)+1),
                            squeeze=False)
    results = {}
    for row,level in zip(axes,levels):
        vertices,rows,maps = states(level)
        results[1600*level**2] = rows
        for ax,key in zip(row,keys):
            ax.add_collection(PolyCollection(vertices,facecolors=np.array(colors)[maps[key]],
                                             edgecolors='none',antialiased=False))
            ax.set(xlim=(-27,27),ylim=(-25,25),aspect='equal',xticks=[],yticks=[])
            ax.set_frame_on(False)
            if key in ('peak','settled_drop'):
                ax.text(.5,.02,'%.3f mm'%rows[key]['recorded_mm'],transform=ax.transAxes,
                        ha='center',fontsize=8,bbox=dict(facecolor='white',edgecolor='none',alpha=.85))
        row[0].set_ylabel(f'{1600*level**2:,} cells')
    for ax,label in zip(axes[0],['1.0 mm','Peak','After first 10% drop','1.6 mm','3.0 mm']):
        ax.set_title(label,fontsize=11)
    fig.legend(handles=[Patch(color=c,label=l) for c,l in zip(colors,['Intact','Fiber only',
               'Interfiber only','Both'])],loc='lower center',ncol=4,frameon=False)
    fig.subplots_adjust(wspace=.04,hspace=.06,left=.05,right=.99,bottom=.12,top=.92)
    fig.savefig(out/'localization.png',dpi=180)
    (out/'localization.json').write_text(json.dumps(results,indent=2,allow_nan=False)+'\n')

if __name__=='__main__':
    report([1,2,4])
