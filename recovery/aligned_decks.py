"""Reconstruct the three aligned decks from the recorded mesh and loading rules."""
from pathlib import Path
import math, hashlib

SPECS={'thin':(23.97,24.,[0.]),'single_thick':(23.90,23.995,[2.,1.]),'overlap':(25.22,23.99,[1.,0.])}


def mesh(name,n=32,r=14,m=32):
    a,b,_=SPECS[name]
    pts={}
    cells=[]
    def point(x,y):
        return pts.setdefault((round(x,8),round(y,8)),len(pts)+1)
    def block(rows):
        for low,high in zip(rows,rows[1:]):
            for i in range(len(low)-1):
                cells.append((low[i],low[i+1],high[i+1],high[i]))
    xs=[-a+2*a*i/n for i in range(n+1)]
    ys=[-b+2*b*i/n for i in range(n+1)]
    rim=([(x,b) for x in xs[:-1]]+[(a,-y) for y in ys[:-1]]+
         [(-x,-b) for x in xs[:-1]]+[(-a,y) for y in ys[:-1]])
    rows=[]
    for j in range(r+1):
        row=[]
        for x,y in rim:
            u=j/r
            if name=='overlap':
                ix,iy=x*18.295/a,y*21.465/b
                if j>r-4:
                    v=(j-r+4)/4
                    row.append(point(ix+(x-ix)*v,iy+(y-iy)*v))
                    continue
                x,y,u=ix,iy,j/(r-4)
            f=u+(1-u)*10/math.sqrt(x*x+y*y)
            row.append(point(x*f,y*f))
        rows.append(row+row[:1])
    block(rows)
    for strip in ((-25.,-b),(b,25.)):
        block([[point(x,y) for x in xs] for y in strip])
    for start,stop in ((-100.,-a),(a,100.)):
        block([[point(start+(stop-start)*i/m,y) for i in range(m+1)] for y in [-25.]+ys+[25.]])
    stops=[0,4*n*r,len(cells)]
    if name=='overlap':
        stops.insert(1,4*n*(r-4))
    return list(pts),cells,stops


def deck(name,**kwargs):
    pts,cells,stops=mesh(name,**kwargs)
    lines=['*Heading','Patch-aligned %s reinforcement'%name,'*Node, nset=ALL_NODES']
    lines.extend('%d, %.8f, %.8f, 0.'%(i,x,y) for i,(x,y) in enumerate(pts,1))
    lines.append('*Element, type=S4R, elset=PLATE')
    lines.extend('%d, %d, %d, %d, %d'%((i,)+c) for i,c in enumerate(cells,1))
    for side,x in [('LEFT',-100.),('RIGHT',100.)]:
        lines.append('*Nset, nset=GRIP_'+side)
        ids=[str(i) for i,(xx,y) in enumerate(pts,1) if xx==x]
        lines.extend(', '.join(ids[j:j+12]) for j in range(0,len(ids),12))
    lines.append("""*Material, name=PUCK
*Depvar
11
*User Material, constants=9
130000., 9000., 0.34, 4250., 2330., -1500., 47., -235.
79.
*Orientation, name=GLOBAL_PLY_AXES
1., 0., 0., 0., 1., 0.
3, 0.""")
    angles=SPECS[name][2]
    for k,(start,end) in enumerate(zip(stops,stops[1:])):
        lines.extend(['*Elset, elset=GROUP%d, generate'%k,'%d, %d, 1'%(start+1,end),
                      '*Shell Section, elset=GROUP%d, composite, orientation=GLOBAL_PLY_AXES'%k])
        half=[0,0,45,45,-45,-45]
        if k<len(stops)-2:
            for angle in angles[:len(angles)-k]:
                half.extend([angle,-angle])
        lines.extend('0.125, 3, PUCK, %g'%a for a in half+half[::-1])
        lines.extend(['*Transverse Shear Stiffness','5312.5, 5312.5, 0.'])
    lines.append("""*Boundary
ALL_NODES, 3, 5, 0.
GRIP_LEFT, 1, 2, 0.
GRIP_RIGHT, 2, 2, 0.
GRIP_LEFT, 6, 6, 0.
GRIP_RIGHT, 6, 6, 0.
*Step, name=PROGRESSIVE, nlgeom=YES, inc=10000
*Static
0.00001, 1., 1.e-9, 0.00125
*Boundary
GRIP_RIGHT, 1, 1, 3.0
*Controls, parameters=TIME INCREMENTATION
12, 16, 20, 50, 10, 4, 12, 10
*Controls, parameters=LINE SEARCH
5
*Output, history, frequency=1
*Energy Output
ALLSD, ALLIE, ALLWK, ALLAE
*Node Output, nset=GRIP_RIGHT
RF1, U1
*Output, field, frequency=50
*Element Output, directions=YES""")
    lines.extend([', '.join(str(2+3*i) for i in range(12+4*len(angles))),'SDV','*End Step',''])
    return '\n'.join(lines).encode('ascii')


if __name__=='__main__':
    out=Path(__file__).parent/'reproduced'
    out.mkdir(exist_ok=True)
    for name in SPECS:
        data=deck(name)
        print(name,hashlib.sha256(data).hexdigest())
        (out/(name+'.inp')).write_bytes(data)
