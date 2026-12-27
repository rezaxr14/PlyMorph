"""Symmetric Q4 meshes and centroid assignment for candidate maps."""
import numpy as np
from functools import lru_cache
from membrane import solve

ANGLES=np.array([-60,-45,-30,-15,0,15,30,45,60,90])

@lru_cache(maxsize=16)
def mesh(a,b,n,refine=1):
    # Distribute hole nodes by arc length, then blend to a 25 mm square.
    m=20*refine
    theta=np.linspace(0,np.pi/2,4097)
    ray=np.column_stack((np.cos(theta),np.sin(theta)))
    arc=ray/np.sum((ray/[a,b])**n,axis=1,keepdims=True)**(1/n)
    arc[-1,0]=0
    s=np.r_[0,np.linalg.norm(np.diff(arc,axis=0),axis=1).cumsum()]
    inner=np.column_stack([np.interp(np.linspace(0,s[-1],2*m+1),s,v) for v in arc.T])
    t=np.linspace(0,25,m+1)
    outer=np.column_stack((np.r_[np.full(m,25),t[::-1]],np.r_[t,np.full(m,25)]))
    layers=int(np.ceil(np.linalg.norm(outer-inner,axis=1).max()*refine/1.25))
    ring=np.linspace(inner,outer,layers+1)
    k=2*m+1
    i=np.arange(layers*k).reshape(layers,k)[:,:-1].ravel()
    conn=i[:,None]+[0,k,k+1,1]
    xx=np.r_[np.linspace(25,45,16*refine+1)[1:],np.linspace(45,100,11*refine+1)[1:]]
    wing=np.stack(np.meshgrid(xx,t,indexing='ij'),axis=-1).reshape(-1,2)
    ids=np.r_[layers*k+np.arange(m+1),ring.size//2+np.arange(len(wing))].reshape(-1,m+1)
    cells=np.stack([ids[:-1,:-1],ids[1:,:-1],ids[1:,1:],ids[:-1,1:]],axis=-1)
    return np.vstack([ring.reshape(-1,2),wing]),np.vstack([conn,cells.reshape(-1,4)])

def laminate(nodes,conn,counts,base):
    if base not in (12,16) or counts.shape!=(5,36,20):
        raise ValueError('Unknown laminate')
    if not (np.array_equal(counts,counts[:,::-1]) and np.array_equal(counts,counts[:,:,::-1])):
        raise ValueError('Non-symmetric map')
    p=np.zeros((len(conn),len(ANGLES)),int)
    p[:,[1,4,7]]=4
    if base==16: p[:,9]=4
    x,y=np.floor(nodes[conn].mean(1).T/2.5).astype(int)
    keep=x<18
    patch=counts[:,x[keep]+18,y[keep]+10]
    for j,layer in enumerate(patch):
        p[keep,4+j]+=2*layer
        p[keep,4-j]+=2*layer
    return p

def evaluate(hole,counts,base,load,refine=1):
    nodes,conn=mesh(*map(int,hole),refine)
    p=laminate(nodes,conn,counts,base)
    row=solve(nodes,conn,ANGLES,p,load,quarter=True)
    v=nodes[conn]
    area=.5*np.sum(v[:,:,0]*np.roll(v[:,:,1],-1,axis=1)-v[:,:,1]*np.roll(v[:,:,0],-1,axis=1),axis=1)
    row.update(mesh_mass_pct=float(100*(area@(p.sum(axis=1)-base))/(base*area.sum())),
               quarter_elements=len(conn))
    return row
