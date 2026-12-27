"""Patch-aligned O-grid for rectangular reinforcements."""
import math


def grid(n=32, radial=14, arms=32, name="single_thin"):
    a, b = {"single_thin":(23.97,24.), "single_thick":(23.90,23.995),
            "overlap":(25.22,23.99)}[name]
    nodes, cells = {}, []

    def point(x, y):
        key = round(x, 8), round(y, 8)
        return nodes.setdefault(key, len(nodes)+1)

    def block(rows):
        for lower, upper in zip(rows, rows[1:]):
            for i in range(len(lower)-1):
                cells.append((lower[i], lower[i+1], upper[i+1], upper[i]))

    xs = [-a+2*a*i/n for i in range(n+1)]
    ys = [-b+2*b*i/n for i in range(n+1)]
    # Clockwise traversal paired with outward rows gives positive normals.
    rim = ([(x,b) for x in xs[:-1]] + [(a,-y) for y in ys[:-1]] +
           [(-x,-b) for x in xs[:-1]] + [(-a,y) for y in ys[:-1]])
    rows = []
    for j in range(radial+1):
        u = float(j)/radial
        row = []
        for x,y in rim:
            factor = u + (1-u)*10/math.sqrt(x*x+y*y)
            if name == 'overlap':
                # Last four rings interpolate between the two patch edges.
                ix, iy = x*18.295/a, y*21.465/b
                if j <= radial-4:
                    v = float(j)/(radial-4)
                    f = v+(1-v)*10/math.sqrt(ix*ix+iy*iy)
                    row.append(point(ix*f,iy*f))
                else:
                    v = float(j-radial+4)/4
                    row.append(point(ix+(x-ix)*v,iy+(y-iy)*v))
            else:
                row.append(point(x*factor, y*factor))
        rows.append(row + row[:1])
    block(rows)
    reinforced = len(cells)
    for strip in ((-25.,-b), (b,25.)):
        block([[point(x,y) for x in xs] for y in strip])
    for start, stop in ((-100.,-a), (a,100.)):
        block([[point(start+(stop-start)*i/arms,y) for i in range(arms+1)]
               for y in [-25.]+ys+[25.]])
    return sorted(nodes, key=nodes.get), cells, reinforced


def aligned(deck, **kwargs):
    nodes, cells, reinforced = grid(**kwargs)
    lines = ['*Node, nset=ALL_NODES']
    lines.extend('%d, %.8f, %.8f, 0.' % (i,x,y) for i,(x,y) in enumerate(nodes,1))
    lines.append('*Element, type=S4R, elset=PLATE')
    lines.extend('%d, %d, %d, %d, %d' % ((i,)+c) for i,c in enumerate(cells,1))
    for side, x in [('LEFT',-100.),('RIGHT',100.)]:
        lines.append('*Nset, nset=GRIP_'+side)
        ids = [str(i) for i,(xx,y) in enumerate(nodes,1) if xx == x]
        lines.extend(', '.join(ids[i:i+12]) for i in range(0,len(ids),12))
    lines.append(deck[deck.index('*Material,'):deck.index('*Elset,')].rstrip())
    name = kwargs.get("name","single_thin")
    stops = [0, reinforced, len(cells)]
    counts = [16 if name=="single_thin" else 20,12]
    if name=="overlap":
        stops.insert(1,reinforced-16*kwargs.get('n',32))
        counts.insert(1,16)
    for k,count in enumerate(counts):
        start,stop = stops[k]+1,stops[k+1]
        lines.extend(['*Elset, elset=GROUP%d, generate'%k,'%d, %d, 1'%(start,stop)])
        section = deck.split('*Shell Section,')[k+1].split('*Elset,')[0].split('*Boundary')[0]
        if section.count('0.125,') != count:
            raise ValueError('Unexpected patch stack')
        lines.append('*Shell Section,'+section.rstrip())
    if name != 'single_thin':
        deck = deck.replace('0.00001, 0.73,','0.00001, 1.,').replace('0.00001, 0.72,','0.00001, 1.,')
        deck = deck.replace('GRIP_RIGHT, 1, 1, 2.19','GRIP_RIGHT, 1, 1, 3.0').replace('GRIP_RIGHT, 1, 1, 2.16','GRIP_RIGHT, 1, 1, 3.0')
    return '*Heading\nPatch-aligned %s reinforcement\n'%('thin' if name=='single_thin' else name)+'\n'.join(lines)+'\n'+deck[deck.index('*Boundary'):]


if __name__ == '__main__':
    import sys
    with open(sys.argv[1]) as f:
        deck = f.read()
    with open(sys.argv[2], 'wb') as f:
        f.write(aligned(deck,name=sys.argv[3] if len(sys.argv)>3 else 'single_thin').encode('ascii'))
