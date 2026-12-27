"""Drill-free diagnostic for the flat, symmetric single-thin laminate."""
import sys


def membrane(deck):
    # Each orientation at a given in-plane point experiences identical
    # strain history across its repeated plies when bending is suppressed.
    prefix, rest = deck.split('*Element, type=S4R, elset=PLATE\n')
    connectivity, rest = rest.split('*Nset,', 1)
    groups = rest.split('*Elset, elset=')[1:]
    if len(groups) != 2:
        raise ValueError('Expected two thicknesses')
    ids = {}
    for part in groups:
        data, section = part.split('*Shell Section,')
        angles = [float(line.split(',')[-1]) for line in
                  section.split('*Transverse')[0].splitlines()[1:]]
        if sorted(set(angles)) != [-45., 0., 45.] or any(
                angles.count(a) != 4 for a in [-45., 45.]):
            raise ValueError('Unexpected orientations')
        for number in data.split('\n',1)[1].replace('\n',',').split(','):
            if number.strip():
                ids[int(number)] = angles.count(0.)
    lines = [prefix.rstrip()]
    records = [line.split(',',1) for line in connectivity.splitlines()]
    sections = []
    for j,(angle,count) in enumerate([(0,4),(0,8),(45,4),(-45,4)]):
        lines.append('*Element, type=M3D4, elset=L%d'%j)
        for label, nodes in records:
            if angle or ids[int(label)] == count:
                lines.append('%d,%s'%(int(label)+len(records)*j,nodes))
        sections.extend(['*Orientation, name=AXIS%d'%j,'1.,0.,0.,0.,1.,0.',
                         '3, %d'%angle,
                         '*Membrane Section, elset=L%d, material=PUCK, orientation=AXIS%d'%(j,j),
                         '%.3f,'%(count*.125)])
    lines.append('*Nset,'+rest.split('*Orientation,')[0].rstrip())
    lines.extend(sections)
    tail = '*Boundary'+rest.split('*Boundary',1)[1]
    tail = tail.replace('ALL_NODES, 3, 5,','ALL_NODES, 3, 3,')
    lines.extend(line for line in tail.splitlines() if ', 6, 6,' not in line
                 and not line.startswith('2, 5, 8,'))
    return '\n'.join(lines)+'\n'


if __name__ == '__main__':
    with open(sys.argv[1]) as f:
        text = f.read()
    with open(sys.argv[2], 'wb') as f:
        f.write(membrane(text).encode('ascii'))
