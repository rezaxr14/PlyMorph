"""Deterministic 5 mm block projection for balanced, doubly symmetric patches."""
import numpy as np

def project(scores,hole=(10,10,2),base=12,budget=15):
    scores=np.asarray(scores,float)
    if scores.shape!=(5,36,20) or not np.isfinite(scores).all():
        raise ValueError('Expected finite scores with shape (5,36,20)')
    if base not in (12,16) or not (0<=budget<=100):
        raise ValueError('Invalid layup or budget')
    a,b,n=hole
    if min(a,b)<=0 or n<2: raise ValueError('Invalid opening')
    # Keep whole blocks outside the analytic hole and charge against
    # a bounding rectangle, a lower bound on the available plate area.
    x,y=np.ogrid[:9,:5]
    allowed=(5*x/a)**n+(5*y/b)**n>=1
    capacity=int(np.floor(budget*base*(10000-4*a*b)/(100*4*25*4)))
    avg=(scores+scores[:,::-1]+scores[:,:,::-1]+scores[:,::-1,::-1])*.25
    z=avg[:,18:,10:].reshape(5,9,2,5,2).mean(axis=(2,4))
    # Per-channel marginal scores permit repeated pairs of the same angle.
    gain=np.concatenate([z-.5,z-1.5],axis=0)
    order=np.argsort(-gain,axis=0,kind='stable')
    rows=[]
    for i,j in np.argwhere(allowed):
        k=order[0,i,j]
        if gain[k,i,j]>0: rows.append((-gain[k,i,j],i,j,k%5))
    blocks=np.zeros((5,9,5),dtype=np.uint8)
    for _,i,j,k in sorted(rows)[:capacity]:
        blocks[k,i,j]=1
    remaining=capacity-int(blocks.sum())
    occupied=blocks.sum(axis=0)>0
    # Mirror plane is continuous. Outside the design region has zero plies.
    padded=np.pad(occupied,((1,1),(1,1)),mode='edge')
    padded[-1,:]=False
    padded[:,-1]=False
    second=[]
    for i,j in np.argwhere(occupied):
        k=order[1,i,j]
        if gain[k,i,j]>0 and padded[i:i+3,j:j+3].all():
            second.append((-gain[k,i,j],i,j,k%5))
    for _,i,j,k in sorted(second)[:remaining]:
        blocks[k,i,j]+=1
    q=blocks.repeat(2,axis=1).repeat(2,axis=2)
    top=np.concatenate([q[:,::-1],q],axis=1)
    return np.concatenate([top[:,:,::-1],top],axis=2)
