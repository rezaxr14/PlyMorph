"""Centroid mixed-law diagnostic. Independent membrane lengths, not Abaqus CELENT."""
from coupon_refinement import coupon, IntegratedCoupon, np, json, out, ProcessPoolExecutor
from membrane import Q, G, NU, E2, E1, indices
from scipy.sparse import coo_matrix
from scipy.sparse.linalg import splu

def trial(stress, length, committed):
    old,ratio = committed
    x,y,t = stress.T
    ff,fi = indices(stress)
    rates = np.column_stack([ff*(x>=0),ff*(x<0),fi*(y>=0),fi*(y<0)])
    wf = .5*(x*x/Q[0,0]+t*t/G)
    wm = .5*y*y/Q[1,1]
    shear = .5*t*t/G/.788
    density = np.column_stack([wf/81.5,wf/106.3,wm/.277+shear,wm/.5+shear])
    new = (rates>=1)&(ratio==0)
    r = ratio.copy()
    r[new] = rates[new]**2/(density*length[:,None])[new]
    bad = new & (r<=1)
    if bad.any():
        i,m = np.argwhere(bad)[np.argmin(r[bad])]
        return None,dict(site=int(i),mode=int(m),ratio=float(r[i,m]),count=int(bad.sum()),
                         index=float(rates[i,m]),stress_MPa=stress[i].tolist(),
                         length_mm=float(length[i]),critical_mm=float(length[i]*r[i,m]))
    damage = old.copy()
    hit = rates>1
    k = np.minimum(rates[hit],r[hit])
    damage[hit] = np.maximum(old[hit],np.minimum(.999999,1-(r[hit]-k)/(k*(r[hit]-1))))
    return (damage,r),None

class Mixed(IntegratedCoupon):
    def solve(self,damage):
        f = 1-damage[:,:2].max(1)
        m = 1-damage[:,2:].max(1)
        den = 1-f*m*NU**2*E2/E1
        q = np.zeros((len(f),3,3))
        q[:,0,0],q[:,1,1],q[:,2,2] = f*E1/den,m*E2/den,f*m*G
        q[:,0,1] = q[:,1,0] = f*m*NU*E2/den
        A = np.zeros_like(self.elastic)
        np.add.at(A,self.e,(self.T.transpose(0,2,1)@q@self.T)*self.weight[:,None,None])
        ke = sum((B.transpose(0,2,1)@A@B)*det[:,None,None] for B,det in self.quad)
        K = coo_matrix((ke.ravel(),self.ij),shape=(self.size,self.size)).tocsc()
        u = np.zeros(self.size)
        u[self.right] = 1
        ix = self.free
        u[ix] = splu(K[ix][:,ix]).solve((-K@u)[ix])
        reaction = K@u
        k = reaction[self.right].sum()
        assert k>0 and abs(reaction[ix]).max()<1e-7*k
        strain = np.einsum('eij,ej->ei',self.B,u[self.dofs])
        return k,np.einsum('aij,aj->ai',self.T,strain[self.e])@Q.T

def run(level,du=.01,max_iter=100,*,arm_columns=None):
    args = coupon(level,12,arm_columns=arm_columns)
    nodes,cells,angles,_ = args
    model = Mixed(*args)
    length = np.sqrt(sum(det for _,det in model.quad))[model.e]
    state = tuple(np.zeros((len(length),4)) for _ in range(2))
    k,stress = model.solve(state[0])
    onset = 1/np.max(indices(stress))
    if arm_columns is None:
        ref = json.loads((out/f'extended_{level}.json').read_text())
    else:
        from membrane import solve
        ref = dict(first_N=solve(*args)['linear_fpf_N'])
    np.testing.assert_allclose(k*onset,ref['first_N'],rtol=1e-8)
    history = [[float(onset),float(k*onset),0]]
    result = dict(level=level,du=du,history=history,status='limit',peak_N=None)
    for u in np.linspace(onset,3,int(np.ceil((3-onset)/du))+1):
        guess = state[0]
        for iteration in range(max_iter):
            proposed,bad = trial(stress*u,length,state)
            if bad:
                j = bad['site']
                bad.update(center_mm=nodes[cells[model.e[j]]].mean(0).tolist(),
                           angle=angles[model.a[j]],trial_mm=float(u),iteration=iteration)
                result.update(status='inadmissible_trial',failure=bad)
                break
            err = abs(proposed[0]-guess).max()
            if err<=1e-7:
                state = proposed
                if u>onset:
                    history.append([float(u),float(k*u),iteration])
                break
            guess = proposed[0]
            k,stress = model.solve(guess)
        else:
            result.update(status='iteration_limit',trial_mm=float(u),error=float(err))
        if result['status']!='limit':
            break
    suffix = '' if max_iter==100 else f'_iter{max_iter}'
    if suffix:
        result['max_iter'] = max_iter
    if arm_columns is not None:
        result.update(arm_columns=arm_columns,elements=len(cells))
        suffix += f'_arms{arm_columns}'
    path = out/f'mixed_{level}_{du}{suffix}.json'
    path.write_text(json.dumps(result,indent=2,allow_nan=False)+'\n')
    print(path.name,result['status'],history[-1],result.get('failure'),flush=True)

if __name__=='__main__':
    with ProcessPoolExecutor(3) as pool:
        list(pool.map(run,[1,2,4]))
