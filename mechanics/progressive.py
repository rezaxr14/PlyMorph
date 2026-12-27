"""Instantaneous degradation reference for full-plane, uniaxial Q4 coupons."""
import numpy as np
from scipy.sparse import coo_matrix
from scipy.sparse.linalg import splu
from membrane import E1,E2,G,NU,indices,gradients,transform

def damaged_q(flags,positive):
    retained=np.where(flags,[.001,.1,.2,.2],1.)
    f=np.where(positive[:,0],retained[:,0],retained[:,1])
    m=np.where(positive[:,1],retained[:,2],retained[:,3])
    q=np.zeros((len(flags),3,3))
    den=1-f*m*NU**2*E2/E1
    q[:,0,0]=f*E1/den
    q[:,1,1]=m*E2/den
    q[:,0,1]=q[:,1,0]=f*m*NU*E2/den
    q[:,2,2]=G*retained.prod(axis=1)
    return q

class Coupon:
    def __init__(self,nodes,conn,angles,plies,*,pivot=False):
        self.pivot=pivot
        self.pivots=0
        self.e,self.a=np.nonzero(plies)
        self.weight=plies[self.e,self.a]*.125
        self.T=transform(angles)[self.a]
        self.size=nodes.size
        self.right=2*np.flatnonzero(np.isclose(nodes[:,0],100))
        self.free=np.flatnonzero(~np.isclose(abs(nodes[:,0]),100).repeat(2))
        self.dofs=(2*conn[:,:,None]+np.arange(2)).reshape(-1,8)
        self.ij=(self.dofs.repeat(8,axis=1).ravel(),np.tile(self.dofs,(1,8)).ravel())
        g=np.array([-1,1])/np.sqrt(3)
        self.quad=[gradients(nodes[conn],r,s) for r in g for s in g]
        self.B=gradients(nodes[conn],0,0)[0]

    def equilibrium(self,flags,positive):
        for iteration in range(10):
            q=damaged_q(flags,positive)
            A=np.zeros((len(self.dofs),3,3))
            np.add.at(A,self.e,(self.T.transpose(0,2,1)@q@self.T)*self.weight[:,None,None])
            ke=sum((B.transpose(0,2,1)@A@B)*det[:,None,None] for B,det in self.quad)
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
            strain=np.einsum('eij,ej->ei',self.B,u[self.dofs])
            stress=np.einsum('aij,aj->ai',q@self.T,strain[self.e])
            signs=stress[:,:2]>=0
            if np.array_equal(signs,positive) or np.array_equal(damaged_q(flags,signs),q):
                return float(k),stress,signs
            if self.pivot and iteration>=2:
                # Update only branches with sign-dependent stiffness.
                discrepant=(signs!=positive)&np.column_stack([flags[:,0]|flags[:,1],flags[:,2]^flags[:,3]])
                pivot=np.argmax(np.where(discrepant,abs(stress[:,:2]),-1))
                positive=positive.copy()
                positive.flat[pivot]=signs.flat[pivot]
                self.pivots+=1
            else:
                positive=signs
        raise ArithmeticError('Stress sign did not stabilize in 10 iterations')

    def run(self,limit=3.,steps=None,drop=.1,policy='all',max_updates=10000):
        if policy not in ('all','worst') or not 0<drop<1 or limit<=0 or (steps is not None and steps<1):
            raise ValueError('Invalid run configuration')
        flags=np.zeros((len(self.e),4),bool)
        signs=np.ones((len(self.e),2),bool)
        history=[]
        peak=peak_u=u=0.
        first=fiber=None
        tick=0
        for update in range(max_updates+1):
            k,stress,signs=self.equilibrium(flags,signs)
            ff,fi=indices(stress)
            rates=np.column_stack([ff*signs[:,0],ff*~signs[:,0],fi*signs[:,1],fi*~signs[:,1]])
            rates[flags]=0
            while True:
                force=k*u
                history.append([u,force,int(flags.sum())])
                if force>peak: peak,peak_u=force,u
                if peak and force<=(1-drop)*peak:
                    return dict(status='drop',peak_N=peak,peak_mm=peak_u,first_N=first,
                                fiber_N=fiber,updates=update,history=history,flags=flags)
                hit=rates*u>=1-1e-10
                if hit.any(): break
                if u>=limit:
                    return dict(status='limit',peak_N=None,first_N=first,fiber_N=fiber,
                                updates=update,history=history,flags=flags)
                if steps is None:
                    u=min(limit,1/float(rates.max())) if rates.any() else limit
                else:
                    tick+=1
                    u=limit*tick/steps
            if policy=='worst':
                hit[:]=False
                hit.flat[rates.argmax()]=True
            if first is None: first=force
            if fiber is None and hit[:,:2].any(): fiber=force
            flags|=hit
        raise ArithmeticError('Damage update limit exceeded')
