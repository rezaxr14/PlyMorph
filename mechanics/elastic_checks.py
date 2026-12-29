"""Independent linear-elastic checks for Q4 integration, CLT and a wide plate."""
from integrated import IntegratedCoupon,np,json,Path
from membrane import gradients,Q,transform
from design import mesh

def laminate(angles,counts):
    # Closed-form transformed stiffness for a balanced laminate.
    c=np.cos(np.deg2rad(angles))**2
    s=1-c
    a,b,h,g=Q[0,0],Q[1,1],Q[0,1],Q[2,2]
    xx=a*c*c+b*s*s+2*(h+2*g)*c*s
    yy=b*c*c+a*s*s+2*(h+2*g)*c*s
    xy=h*(c*c+s*s)+(a+b-4*g)*c*s
    shear=g*(c*c+s*s)+(a+b-2*h-2*g)*c*s
    w=.125*np.array(counts)
    return np.array([[w@xx,w@xy,0],[w@xy,w@yy,0],[0,0,w@shear]])

def elastic(nodes,cells,angles,counts,quarter=False):
    m=IntegratedCoupon(nodes,cells,angles,np.tile(counts,(len(cells),1)))
    x,y=nodes.T
    fixed=np.zeros_like(nodes,dtype=bool)
    fixed[:,0]=np.isclose(abs(x),100)
    if quarter:
        fixed[:,0]|=np.isclose(x,0)
        fixed[:,1]=np.isclose(y,0)
    else:
        fixed[0,1]=True
    m.free=np.flatnonzero(~fixed.ravel())
    k,stress,_=m.equilibrium(np.zeros((len(m.e),4),bool),np.ones((len(m.e),2),bool))
    axial=np.zeros(len(cells))
    np.add.at(axial,m.e,m.weight*np.einsum('ij,ij->i',m.T[:,:,0],stress))
    return float(k),axial

def patch():
    nodes=np.array([[x,y] for y in [-25,0,25] for x in [-100,0,100]],float)
    nodes[4]=[13,-4]
    cells=np.array([[i,i+1,i+4,i+3] for i in [0,1,3,4]])
    x,y=nodes.T
    u=np.column_stack([3-2*y,4+2*x])
    v=np.column_stack([.24*x-.13*y,.23*x+.11*y])
    errors=[]
    for r in [-1/np.sqrt(3),0,1/np.sqrt(3)]:
        for s in [-1/np.sqrt(3),0,1/np.sqrt(3)]:
            B,_=gradients(nodes[cells],r,s)
            for field,expected in [(u,[0,0,0]),(v,[.24,.11,.1])]:
                strain=np.einsum('eij,ej->ei',B,field[cells].reshape(-1,8))
                errors.append(float(abs(strain-expected).max()))
    assert max(errors)<1e-10
    checks={}
    for angles,counts in [([0],[8]),([0,45,-45],[4]*3),([0,45,-45,90],[4]*4)]:
        a=laminate(angles,counts)
        expected=50/200/np.linalg.inv(a)[0,0]
        k,n=elastic(nodes,cells,angles,counts)
        err=max(abs(k/expected-1),abs(n*50/expected-1).max())
        assert err<1e-8
        checks[str(sum(counts))]=float(err)
    return dict(max_strain_error=max(errors),relative_stiffness_or_resultant_error=checks)

def hole(level):
    nodes,cells=mesh(1,1,2,level)
    nodes=nodes.copy()
    # Regrade existing rings to resolve the boundary layer at the 1 mm radius.
    size=40*level+1
    layers=int(np.ceil((np.sqrt(1250)-1)*level/1.25))
    ring=nodes[:size*(layers+1)].reshape(layers+1,size,2)
    assert np.isclose(ring[-1].max(),25)
    ring[:]=ring[0]+np.linspace(0,1,layers+1)[:,None,None]**2*(ring[-1]-ring[0])
    angles=[0,45,-45]
    counts=[4]*3
    a=laminate(angles,counts)
    s=np.linalg.inv(a)
    kt=1+np.sqrt(2*(np.sqrt(s[1,1]/s[0,0])+s[0,1]/s[0,0])+s[2,2]/s[0,0])
    k,n=elastic(nodes,cells,angles,counts,True)
    ratio=n.max()/(k/25)
    return dict(quarter_elements=len(cells),infinite_plate=float(kt),centroid=float(ratio),
                error_pct=float(100*(ratio/kt-1)),location=nodes[cells[n.argmax()]].mean(0).tolist())

if __name__=='__main__':
    report=dict(patch=patch(),width_diameter_ratio=25,hole=[hole(i) for i in (1,2,3)])
    print(report)
    assert abs(report['hole'][-1]['error_pct'])<3
    Path(__file__).with_name('elastic_checks.json').write_text(json.dumps(report,indent=2)+'\n')
