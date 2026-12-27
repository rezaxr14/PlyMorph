"""Full plate circular-hole verification on a deliberately small mesh."""
import json
from pathlib import Path
import numpy as np
from progressive import Coupon
from membrane import solve

def pilot():
    # Four reflected quadrants share the axis nodes.
    x=np.r_[np.full(5,100),75,50,25,0]
    y=np.r_[0,6.25,12.5,18.75,np.full(5,25)]
    outer=np.column_stack([x,y])
    theta=np.linspace(0,np.pi/2,9)
    inner=10*np.column_stack([np.cos(theta),np.sin(theta)])
    inner[-1,0]=0
    v=np.linspace(inner,outer,9).reshape(-1,2)
    i=np.arange(72).reshape(8,9)[:,:-1].ravel()
    c=i[:,None]+[0,9,10,1]
    signs=np.array([[1,1],[-1,1],[-1,-1],[1,-1]])
    nodes,ids=np.unique((signs[:,None,:]*v).reshape(-1,2),axis=0,return_inverse=True)
    cells=np.vstack([block[c[:,::-1] if j%2 else c] for j,block in enumerate(ids.reshape(4,-1))])
    return nodes,cells,[-45,0,45],np.full((len(cells),3),4)

if __name__=='__main__':
    args=pilot()
    coupon=Coupon(*args)
    report={'elements':len(args[1]),'linear':solve(*args)}
    for steps in [None,2000,8000]:
        result=coupon.run(limit=3,steps=steps)
        result.pop('flags')
        result['samples']=len(result.pop('history'))
        report[str(steps) if steps else 'event']=result
        print(steps,result,flush=True)
    Path(__file__).with_name('progressive_pilot.json').write_text(json.dumps(report,indent=2)+'\n')
