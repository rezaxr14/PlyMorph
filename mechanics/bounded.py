"""Generate a separate verification mesh with bounded cell area at grips and cutout."""
from pathlib import Path
import numpy as np
from membrane import gradients
from math import ceil

def geometry():
    # First quadrant, unit square grid on the straight arms.
    t=np.arange(26.)
    outer=np.column_stack((np.r_[np.full(25,25),t[::-1]],np.r_[t,np.full(25,25)]))
    theta=np.linspace(0,np.pi/2,len(outer))
    inner=10*np.column_stack([np.cos(theta),np.sin(theta)])
    inner[-1,0]=0
    nr=ceil(np.linalg.norm(outer-inner,axis=1).max())
    ring=np.linspace(inner,outer,nr+1)
    k=len(outer)
    i=np.arange(nr*k).reshape(nr,k)[:,:-1].ravel()
    c=i[:,None]+[0,k,k+1,1]
    w=np.stack(np.meshgrid(np.arange(26.,101.),t,indexing='ij'),axis=-1).reshape(-1,2)
    rows=np.r_[nr*k+np.arange(26),ring.size//2+np.arange(len(w))].reshape(-1,26)
    arm=np.stack([rows[:-1,:-1],rows[1:,:-1],rows[1:,1:],rows[:-1,1:]],axis=-1)
    v=np.vstack([ring.reshape(-1,2),w])
    c=np.vstack([c,arm.reshape(-1,4)])
    signs=np.array([[1,1],[-1,1],[-1,-1],[1,-1]])
    nodes,ids=np.unique((signs[:,None]*v).reshape(-1,2),axis=0,return_inverse=True)
    cells=np.vstack([block[c[:,::-1] if j%2 else c] for j,block in enumerate(ids.reshape(4,-1))])
    return nodes,cells

def validate(nodes,cells):
    v=nodes[cells]
    for r in [-1,1]:
        for s in [-1,1]: gradients(v,r,s)
    edges=np.stack((cells,np.roll(cells,-1,axis=1)),axis=-1).reshape(-1,2)
    pairs,count=np.unique(np.sort(edges,axis=1),axis=0,return_counts=True)
    assert count.max()==2
    edge=nodes[pairs[count==1]]
    outer=np.all(np.isclose(abs(edge[:,:,0]),100),axis=1)|np.all(np.isclose(abs(edge[:,:,1]),25),axis=1)
    assert outer.sum()==500 and (~outer).sum()==200
    np.testing.assert_allclose(np.linalg.norm(edge[~outer],axis=2),10,atol=1e-7)
    area=4*gradients(v,0,0)[1]
    np.testing.assert_allclose(area.sum(),10000-10000*np.sin(np.pi/100),rtol=1e-8)
    assert area.max()<=1.00001
    print(len(nodes),len(cells),area.min(),area.max(),area.sum())

def deck():
    root=Path(__file__).resolve().parents[1]
    template=(root/'recovery/server/plymorph/runs/energy_4000/model.inp').read_text()
    nodes,cells=geometry()
    validate(nodes,cells)
    lines=['*Heading','Thin open-hole grip and cutout resolution study','*Node, nset=ALL_NODES']
    lines.extend(f'{i}, {x:.9f}, {y:.9f}, 0.' for i,(x,y) in enumerate(nodes,1))
    lines.append('*Element, type=S4, elset=PLATE')
    lines.extend(', '.join(map(str,[i,*row])) for i,row in enumerate(cells+1,1))
    for x,name in [(-100,'LEFT'),(100,'RIGHT')]:
        lines.append('*Nset, nset=GRIP_'+name)
        ids=np.flatnonzero(nodes[:,0]==x)+1
        assert len(ids)==51
        lines.extend(', '.join(map(str,ids[i:i+12])) for i in range(0,len(ids),12))
    lines.append(template[template.index('*Material,'):].rstrip())
    return '\n'.join(lines)+'\n'

if __name__=='__main__':
    Path(__file__).with_name('bounded.inp').write_bytes(deck().encode('ascii'))
