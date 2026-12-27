"""Run with Abaqus Python 2.7 from the matched V1 job folder."""
from __future__ import print_function
from odbAccess import openOdb
import csv
import sys

full = "--full" in sys.argv
db = openOdb(path="elastic.odb" if full else "v1.odb", readOnly=True)
try:
    step = list(db.steps.values())[-1]
    frame = step.frames[-1]
    if abs(frame.frameValue - 1.) > 1.e-8:
        raise ValueError("Incomplete elastic step")
    right = next(obj.nodeSets["GRIP_RIGHT"] for obj in [db.rootAssembly] + list(db.rootAssembly.instances.values()) if "GRIP_RIGHT" in obj.nodeSets.keys())
    if full:
        # RF1 history was requested for GRIP_RIGHT only.
        rf = [h.historyOutputs["RF1"].data[-1][1] for h in step.historyRegions.values()
              if "RF1" in h.historyOutputs.keys()]
        if len(rf) != 10:
            raise ValueError("Expected ten right grip histories")
    else:
        rf = [float(v.data[0]) for v in frame.fieldOutputs["RF"].getSubset(region=right).values]
    u = frame.fieldOutputs["U"].getSubset(region=right)
    stress = frame.fieldOutputs["S"]
    labels = list(stress.componentLabels)
    indices = [labels.index(k) for k in ("S11", "S22", "S12")]
    with open("reaction.csv", "wb") as stream:
        writer = csv.writer(stream)
        writer.writerow(["reaction_N", "displacement_mm"])
        writer.writerow([sum(rf), float(u.values[0].data[0])])
    with open("stress.csv", "wb") as stream:
        writer = csv.writer(stream)
        writer.writerow(["element", "section", "s11", "s22", "s12"] + (["ip"] if full else []))
        for v in stress.values:
            writer.writerow([v.elementLabel, v.sectionPoint.number] + [float(v.data[k]) for k in indices] + ([v.integrationPoint] if full else []))
    print("Extracted", len(stress.values), "section stresses")
finally:
    db.close()
