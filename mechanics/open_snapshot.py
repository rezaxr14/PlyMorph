"""Abaqus Python helper, run only inside a fresh local work directory."""
from odbAccess import isUpgradeRequiredForOdb,upgradeOdb,openOdb
import os,sys,shutil,json
src=os.path.abspath(sys.argv[1])
dest=os.path.abspath('model.odb')
if os.path.exists(dest):
    raise RuntimeError('Use a new work directory')
if isUpgradeRequiredForOdb(upgradeRequiredOdbPath=src):
    upgradeOdb(existingOdbPath=src,upgradedOdbPath=dest)
else:
    shutil.copyfile(src,dest)
db=openOdb(path=dest,readOnly=True)
try:
    step=list(db.steps.values())[-1]
    with open('status.json','w') as f:
        json.dump(dict(status=str(db.diagnosticData.jobStatus),time=step.frames[-1].frameValue,
                       frames=len(step.frames),period=step.timePeriod),f)
finally:
    db.close()
