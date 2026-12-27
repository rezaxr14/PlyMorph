"""Extract compact reaction history and sampled damage from an Abaqus ODB.
Run with: abaqus python extract_progressive.py job.odb output_directory
"""
from __future__ import print_function
import csv
import json
import os
import sys
from odbAccess import openOdb

odb = openOdb(path=sys.argv[1], readOnly=True)
out = sys.argv[2]
if not os.path.isdir(out):
    os.makedirs(out)
step = list(odb.steps.values())[-1]
if 'GRIP_RIGHT' in odb.rootAssembly.nodeSets:
    region = odb.rootAssembly.nodeSets['GRIP_RIGHT']
else:
    candidates = [inst.nodeSets['GRIP_RIGHT'] for inst in odb.rootAssembly.instances.values()
                  if 'GRIP_RIGHT' in inst.nodeSets]
    if len(candidates) != 1:
        raise RuntimeError('Expected one GRIP_RIGHT node set')
    region = candidates[0]
labels = set()
for item in region.nodes:
    if hasattr(item, 'label'):
        labels.add(item.label)
    else:
        labels.update(n.label for n in item)
histories = []
for key, h in step.historyRegions.items():
    try:
        label = h.point.node.label
    except AttributeError:
        continue
    if label in labels and 'RF1' in h.historyOutputs and 'U1' in h.historyOutputs:
        histories.append((h.historyOutputs['RF1'].data, h.historyOutputs['U1'].data))
if len(histories) != len(labels):
    raise RuntimeError('Missing grip histories: %d of %d' % (len(histories), len(labels)))
rows = []
for i in range(len(histories[0][0])):
    rows.append((histories[0][0][i][0], histories[0][1][i][1],
                 sum(h[0][i][1] for h in histories)))
with open(os.path.join(out, 'reaction.csv'), 'w') as f:
    writer = csv.writer(f)
    writer.writerow(['step_time', 'displacement_mm', 'reaction_N'])
    writer.writerows(rows)
samples = []
for frame in step.frames:
    fields = frame.fieldOutputs
    counts = [0, 0, 0, 0]
    if 'SDV' in fields:
        for v in fields['SDV'].values:
            for j in range(4):
                counts[j] += int(v.data[j] > 0.5)
    elif all('SDV%d' % j in fields for j in range(1, 5)):
        for j in range(4):
            counts[j] = sum(int(v.data > 0.5) for v in fields['SDV%d' % (j+1)].values)
    else:
        continue
    samples.append({'time': frame.frameValue, 'counts': counts})
peak = max(rows, key=lambda r: r[2])
first = next((s for s in samples if sum(s['counts']) > 0), None)
summary = {'history_points': len(rows), 'peak_reaction_N': peak[2],
           'peak_displacement_mm': peak[1], 'last_reaction_N': rows[-1][2],
           'last_displacement_mm': rows[-1][1],
           'first_sample_with_damage': first, 'damage_samples': samples}
for reg in step.historyRegions.values():
    if 'ALLSD' in reg.historyOutputs and 'ALLIE' in reg.historyOutputs and 'ALLWK' in reg.historyOutputs:
        summary['energies'] = dict((key, list(reg.historyOutputs[key].data))
                                   for key in ('ALLSD', 'ALLIE', 'ALLWK', 'ALLAE'))
with open(os.path.join(out, 'summary.json'), 'w') as f:
    json.dump(summary, f, indent=2)
odb.close()
