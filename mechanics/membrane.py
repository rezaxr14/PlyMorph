"""Plane stress Q4 membrane model. Units mm, MPa and N."""
import numpy as np
from scipy.sparse import coo_matrix
from scipy.sparse.linalg import splu

E1,E2,NU,G=130000.,9000.,.34,4250.
DEN=1-NU**2*E2/E1
Q=np.array([[E1,NU*E2,0],[NU*E2,E2,0],[0,0,G*DEN]])/DEN

def transform(angles):
    c=np.cos(np.deg2rad(angles))
    s=np.sin(np.deg2rad(angles))
    return np.array([[c*c,s*s,c*s],[s*s,c*c,-c*s],
                     [-2*c*s,2*c*s,c*c-s*s]]).transpose(2,0,1)

def indices(stress):
    x,y,t=np.moveaxis(stress,-1,0)
    fiber=np.maximum(x/2330,-x/1500)
    a=np.hypot(t/79,(1/47-.35/79)*y)+.35*y/79
    b=(np.hypot(t,.3*y)+.3*y)/79
    c=((t/(2.5*79))**2+(y/235)**2)*235/np.where(y<0,-y,1)
    return fiber,np.where(y>=0,a,np.where(abs(y)*np.sqrt(1.5)<=abs(t)*.25/.3,b,c))

def gradients(vertices,r,s):
    u=np.array([-1,1,1,-1])
    v=np.array([-1,-1,1,1])
    dn=np.array([u*(1+s*v),v*(1+r*u)])/4
    jac=dn@vertices
    det=np.linalg.det(jac)
    if not np.all(det>0):
        raise ValueError('Inverted element')
    dx,dy=np.moveaxis(np.linalg.inv(jac)@dn,1,0)
    B=np.zeros((len(vertices),3,8))
    B[:,0,::2]=B[:,2,1::2]=dx
    B[:,1,1::2]=B[:,2,::2]=dy
    return B,det

def solve(nodes,conn,angles,plies,load=0,*,quarter=False):
    """Unit axial displacement, optional transverse traction relative to initial axial resultant."""
    if plies.shape!=(len(conn),len(angles)) or np.any(plies<0):
        raise ValueError('Invalid ply counts')
    vertices=nodes[conn]
    T=transform(angles)
    A=.125*np.einsum('ea,aij->eij',plies,T.transpose(0,2,1)@Q@T)
    ke=np.zeros((len(conn),8,8))
    gauss=np.array([-1,1])/np.sqrt(3)
    for r in gauss:
        for s in gauss:
            B,det=gradients(vertices,r,s)
            ke+=(B.transpose(0,2,1)@A@B)*det[:,None,None]
    dofs=(2*conn[:,:,None]+np.arange(2)).reshape(-1,8)
    K=coo_matrix((ke.ravel(),(dofs.repeat(8,axis=1).ravel(),np.tile(dofs,(1,8)).ravel())),
                 shape=(nodes.size,nodes.size)).tocsc()
    x,y=nodes.T
    right=np.flatnonzero(np.isclose(x,100))*2
    fixed=np.isclose(abs(x),100).repeat(2)
    if quarter:
        if x.min()<-1e-8 or y.min()<-1e-8 or np.max(abs(A[:,:2,2]))>1e-7:
            raise ValueError('Quarter symmetry requires balanced first-quadrant material')
        fixed[::2]|=np.isclose(x,0)
        fixed[1::2]|=np.isclose(y,0)
    free=np.flatnonzero(~fixed)
    u=np.zeros(nodes.size)
    u[right]=.5 if quarter else 1
    lu=splu(K[free][:,free])
    u[free]=lu.solve((-K@u)[free])
    force=np.zeros_like(u)
    if load:
        traction=load*(K@u)[right].sum()/(25 if quarter else 50)
        for sign in ([1] if quarter else [-1,1]):
            ids=np.flatnonzero(np.isclose(y,sign*25))
            ids=ids[np.argsort(x[ids])]
            edge=sign*traction*np.diff(x[ids])/2
            force[2*ids[:-1]+1]+=edge
            force[2*ids[1:]+1]+=edge
        u[free]+=lu.solve(force[free])
    reaction=K@u-force
    axial=reaction[right].sum()*(2 if quarter else 1)
    if not np.isfinite(axial) or axial<=0 or np.max(abs(reaction[free]))>1e-7*axial:
        raise ArithmeticError('Equilibrium check failed')
    strain=np.einsum('eij,ej->ei',gradients(vertices,0,0)[0],u[dofs])
    e,a=np.nonzero(plies)
    stress=np.einsum('aij,aj->ai',Q@T[a],strain[e])
    ff,fi=indices(stress)
    critical=np.maximum(ff,fi).argmax()
    centers=vertices.mean(axis=1)[e]
    interior=abs(centers[:,0])<=75
    gauge=max(ff[interior].max(),fi[interior].max()) if interior.any() else None
    return dict(critical_xy_mm=centers[critical].tolist(),
                gauge_fpf_N=float(axial/gauge) if gauge else None,
                stiffness_N_mm=float(axial),linear_fpf_N=float(axial/max(ff.max(),fi.max())),
                linear_fiber_N=float(axial/ff.max()),element=int(e[critical]+1),
                angle=float(angles[a[critical]]),mode='fiber' if ff[critical]>=fi[critical] else 'matrix')
