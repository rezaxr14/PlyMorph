"""Integrate unilateral stiffness at Gauss points, retaining centroid damage events."""
import os
for var in ('OPENBLAS_NUM_THREADS','MKL_NUM_THREADS','OMP_NUM_THREADS'):
    os.environ[var]='1'
import json,sys
from pathlib import Path
import numpy as np
from scipy.sparse import coo_matrix
from scipy.sparse.linalg import splu
from progressive import Coupon,damaged_q
from membrane import Q

class IntegratedCoupon(Coupon):
    def __init__(self,*args):
        super().__init__(*args)
        self.branch=np.ones((4,len(self.e),2),bool)
        self.iterations=[]
        self.elastic=np.zeros((len(self.dofs),3,3))
        np.add.at(self.elastic,self.e,(self.T.transpose(0,2,1)@Q@self.T)*self.weight[:,None,None])

    def equilibrium(self,flags,positive):
        active=np.flatnonzero(flags.any(axis=1))
        e=self.e[active]
        T=self.T[active]
        state=flags[active]
        for iteration in range(1,11):
            ke=np.zeros((len(self.dofs),8,8))
            tangents=[]
            for j,(B,det) in enumerate(self.quad):
                q=damaged_q(state,self.branch[j,active])
                tangents.append(q)
                A=self.elastic.copy()
                np.add.at(A,e,(T.transpose(0,2,1)@(q-Q)@T)*self.weight[active,None,None])
                ke+=(B.transpose(0,2,1)@A@B)*det[:,None,None]
            K=coo_matrix((ke.ravel(),self.ij),shape=(self.size,self.size)).tocsc()
            u=np.zeros(self.size)
            u[self.right]=1
            ix=self.free
            if ix.size:
                u[ix]=splu(K[ix][:,ix]).solve((-K@u)[ix])
            reaction=K@u
            k=reaction[self.right].sum()
            if not np.isfinite(k) or k<=0 or np.max(abs(reaction[ix]),initial=0)>k*1e-7:
                raise ArithmeticError('Equilibrium failure')
            stable=True
            ue=u[self.dofs]
            for j,(B,_) in enumerate(self.quad):
                strain=np.einsum('eij,ej->ei',B[e],ue[e])
                stress=np.einsum('aij,aj->ai',tangents[j]@T,strain)
                signs=stress[:,:2]>=0
                self.branch[j,active]=signs
                if not np.array_equal(damaged_q(state,signs),tangents[j]):
                    stable=False
            if stable:
                self.iterations.append(iteration)
                break
        else:
            raise ArithmeticError('Gauss branch iteration failed')
        strain=np.einsum('eij,ej->ei',self.B,ue)
        local=np.einsum('aij,aj->ai',self.T,strain[self.e])
        stress=local@Q.T
        for _ in range(10):
            q=damaged_q(state,positive[active])
            stress[active]=np.einsum('aij,aj->ai',q,local[active])
            signs=stress[:,:2]>=0
            if np.array_equal(q,damaged_q(state,signs[active])):
                return float(k),stress,signs
            positive=signs
        raise ArithmeticError('Centroid branch iteration failed')

def run(case):
    from benchmark import read
    folder=Path(case)
    model=IntegratedCoupon(*read(folder/'model.inp'))
    try:
        result=model.run()
        result['failed_orientation_modes']=result.pop('flags').sum(axis=0).tolist()
    except ArithmeticError as error:
        result=dict(status='failed',reason=str(error))
    result['iterations']=model.iterations
    tmp=folder/'integrated.tmp'
    tmp.write_text(json.dumps(result,allow_nan=False))
    tmp.replace(folder/'integrated.json')
    return case,result['status']

if __name__=='__main__':
    from concurrent.futures import ProcessPoolExecutor
    with ProcessPoolExecutor(4) as pool:
        for item in pool.map(run,sys.argv[1:]):
            print(item,flush=True)
