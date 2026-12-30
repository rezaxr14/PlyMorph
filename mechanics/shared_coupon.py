"""Diagnostic shared damage on nested Q4 cells. No change to archived solver."""
from nested_coupon import split,coupon,IntegratedCoupon,np,json,out,gradients
from concurrent.futures import ProcessPoolExecutor

class Shared(IntegratedCoupon):
    def __init__(self,nodes,cells,angles,plies,average):
        super().__init__(nodes,cells,angles,plies)
        assert np.all(plies==4) and len(angles)==3
        assert np.array_equal(self.e,np.repeat(np.arange(len(cells)),3))
        assert np.array_equal(self.a,np.tile(np.arange(3),len(cells)))
        area=gradients(nodes[cells],0,0)[1].reshape(-1,4)
        self.w=area/area.sum(1,keepdims=True)
        self.average=average

    def equilibrium(self,flags,positive):
        # Parent-major, four children, three orientations, four failure modes.
        grouped=flags.reshape(-1,4,3,4)
        grouped[:]=grouped.any(axis=1,keepdims=True)
        k,stress,signs=super().equilibrium(flags,positive)
        if self.average:
            block=stress.reshape(-1,4,3,3)
            block[:]=np.einsum('ij,ijab->iab',self.w,block)[:,None]
            # Return signs for the averaged driving stresses. Local material
            # branches are solved independently at each equilibrium call.
            signs=stress[:,:2]>=0
        return k,stress,signs

def run(average):
    v,c,a,p=coupon(1,12)
    n,e=split(v,c)
    m=Shared(n,e,a,np.repeat(p,4,axis=0),average)
    result=m.run()
    assert result['status']=='drop'
    flags=result.pop('flags')
    grouped=flags.reshape(-1,4,3,4)
    assert np.all(grouped==grouped[:,:1])
    result.update(failed_modes=flags.sum(0).tolist(),iterations=m.iterations,
                  elements=len(e),average_stress=average)
    u,f,d=np.asarray(result['history']).T
    assert np.all(np.diff(u)>=0) and np.all(np.diff(d)>=0) and np.all(d%4==0)
    assert len(np.flatnonzero(np.diff(d)))==result['updates']
    assert f.max()==result['peak_N'] and f[-1]<=.9*f.max()
    assert np.all(f[1:-1]>.9*np.maximum.accumulate(f)[1:-1])
    if not average:
        ref=json.loads((out/'nested_12.json').read_text())
        assert np.isclose(result['first_N'],ref['first_N'],rtol=1e-8)
    key='mean' if average else 'any'
    (out/f'shared_{key}.json').write_text(json.dumps(result,allow_nan=False)+'\n')
    return key,result['first_N'],result['fiber_N'],result['peak_N']

if __name__=='__main__':
    with ProcessPoolExecutor(2) as pool:
        for row in pool.map(run,[False,True]): print(row,flush=True)
