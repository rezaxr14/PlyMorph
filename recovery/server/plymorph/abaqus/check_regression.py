"""Check first damage flags in a homogeneous regression ODB.
Usage: abaqus python check_regression.py case.odb case_name
"""
from __future__ import print_function
import json
import sys
from odbAccess import openOdb

expected = {'fiber_tension': 0, 'fiber_compression': 1,
            'matrix_tension': 2, 'matrix_b': 3, 'matrix_c': 3, 'shear': 2}
name = sys.argv[2]
odb = openOdb(path=sys.argv[1], readOnly=True)
step = list(odb.steps.values())[-1]
first = None
for frame in step.frames:
    fields = frame.fieldOutputs
    if 'SDV' in fields:
        values = [v.data for v in fields['SDV'].values]
    elif all('SDV%d' % i in fields for i in range(1, 8)):
        arrays = [fields['SDV%d' % i].values for i in range(1, 8)]
        values = [tuple(a[j].data for a in arrays) for j in range(len(arrays[0]))]
    else:
        continue
    flags = [max([v[i] for v in values] or [0]) for i in range(4)]
    if any(x > 0.5 for x in flags):
        first = {'time': frame.frameValue, 'flags': flags,
                 'mode': int(values[0][6])}
        break
odb.close()
passed = first is not None and first['flags'][expected[name]] > 0.5
if name in ('matrix_b', 'matrix_c') and first:
    passed = passed and first['mode'] == (2 if name == 'matrix_b' else 3)
print(json.dumps({'case': name, 'pass': passed, 'first_damage': first}, indent=2))
if not passed:
    sys.exit(1)
