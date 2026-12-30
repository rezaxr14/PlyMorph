"""Split each coarse quadrilateral into four without moving the polygon boundary."""
from coupon_refinement import coupon,IntegratedCoupon,solve,gradients,np,out,json

def split(nodes,cells):
    edges=np.stack([cells,np.roll(cells,-1,axis=1)],axis=2)
    unique,ids=np.unique(np.sort(edges.reshape(-1,2),axis=1),axis=0,return_inverse=True)
    centers=nodes[cells].mean(1)
    fine=np.vstack([nodes,nodes[unique].mean(1),centers])
    mids=ids.reshape(-1,4)+len(nodes)
    mid=np.arange(len(cells))+len(nodes)+len(unique)
    children=np.stack([cells,mids,np.broadcast_to(mid[:,None],cells.shape),
                       np.roll(mids,1,axis=1)],axis=-1).reshape(-1,4)
    coarse_area=4*gradients(nodes[cells],0,0)[1]
    fine_area=4*gradients(fine[children],0,0)[1]
    np.testing.assert_allclose(fine_area.reshape(-1,4).sum(1),coarse_area,rtol=1e-10)
    return fine,children

def main():
    v,c,a,p=coupon(1,12)
    n,e=split(v,c)
    assert len(e)==6400
    args=n,e,a,np.repeat(p,4,axis=0)
    linear=solve(*args)
    model=IntegratedCoupon(*args)
    result=model.run()
    assert result['status']=='drop' and np.isclose(result['first_N'],linear['linear_fpf_N'],rtol=1e-7)
    result['failed_modes']=result.pop('flags').sum(0).tolist()
    result.update(linear=linear,iterations=model.iterations,elements=len(e))
    u,f,d=np.asarray(result['history']).T
    assert f.max()==result['peak_N'] and f[-1]<=.9*f.max()
    assert np.all(f[1:-1]>.9*np.maximum.accumulate(f)[1:-1])
    assert np.all(np.diff(d)>=0) and np.all(np.diff(u)>=0)
    for key in ['first_N','peak_N']:
        coarse,fine=[json.loads((out/f'coupon_12_{i}.json').read_text())[key] for i in (1,2)]
        print(key,coarse,result[key],fine)
    (out/'nested_12.json').write_text(json.dumps(result,allow_nan=False)+'\n')

if __name__=='__main__': main()
