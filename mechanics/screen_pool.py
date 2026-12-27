import numpy as np
from scipy.ndimage import gaussian_filter
from projection import project
import hashlib

def pool(seed):
    rng=np.random.default_rng(seed)
    unique={}
    for _ in range(2048):
        scores=gaussian_filter(rng.normal(size=(5,9,5)),(0,1.3,1.3))
        scores=scores/scores.std()*.65+.65
        q=scores.repeat(2,1).repeat(2,2)
        half=np.concatenate([q[:,::-1],q],1)
        c=project(np.concatenate([half[:,:,::-1],half],2))
        if c.any(): unique[hashlib.sha256(c.tobytes()).hexdigest()]=c
        if len(unique)==128: break
    assert len(unique)==128
    return list(unique),np.stack(list(unique.values()))

