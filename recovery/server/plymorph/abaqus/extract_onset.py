"""Read local matrix-tension flags in the narrow Abaqus onset probe."""
from __future__ import print_function
from odbAccess import openOdb
import json

db = openOdb(path="progressive.odb", readOnly=True)
try:
    step = db.steps['PROGRESSIVE']
    regions = [h.historyOutputs for h in step.historyRegions.values()
               if 'RF1' in h.historyOutputs.keys()]
    if len(regions) != 10:
        raise ValueError('Incomplete grip output')
    records = []
    for frame in step.frames:
        if not frame.frameValue:
            continue
        idx = frame.incrementNumber
        u = regions[0]['U1'].data[idx][1]
        total = sum(r['RF1'].data[idx][1] for r in regions)
        assert abs(regions[0]['U1'].data[idx][0] - frame.frameValue) < 1.e-5
        flags = frame.fieldOutputs['SDV3'].values
        assert len(flags) == 1650 * 12 * 4
        hits = [(v.elementLabel, v.sectionPoint.number, v.integrationPoint)
                for v in flags if v.data > .5]
        records.append(dict(increment=idx, displacement_mm=u, reaction_N=total,
                            n_matrix_tension=len(hits), locations=hits[:20]))
        if hits:
            break
    assert len(records) > 1 and records[-1]['n_matrix_tension'] > 0
    with open('onset.json', 'w') as out:
        json.dump(records, out, indent=2)
    print(records[-2:])
finally:
    db.close()
