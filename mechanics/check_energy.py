"""Collect primary evidence without copying any ODB or full message file."""
from pathlib import Path
import json,subprocess,sys,hashlib,re
import numpy as np

root=Path(__file__).resolve().parents[1]
folder=root/'mechanics/energy_results'
cases=['1650','1650_half','3300','4000','6600']
ps=r"""
$old="$PWD/runs"
Set-Location D:/plymorph-experiments/mixed_v1
foreach($c in '1650','1650_half','3300','4000','6600'){
 foreach($variant in 'archived','mixed'){
  $d=if($variant -eq 'archived'){"$old/energy_$c"}else{"$PWD/$c"}
  if(!(Test-Path "$d/model.inp")){continue}
  $row=[ordered]@{case=$c;law=$variant;deck=(Get-FileHash "$d/model.inp").Hash;umat=(Get-FileHash "$d/umat.for").Hash}
  if(Test-Path "$d/model.msg"){
   $hit=Select-String -Path "$d/model.msg" -Pattern 'Inadmissible fracture energy' -Context 0,1|Select-Object -First 1
   if($hit){$row.failure=($hit.Line+' '+$hit.Context.PostContext[0]) -replace '\s+',' '}
  }
  if(Test-Path "$d/model.sta"){
   $last=Get-Content "$d/model.sta" -Tail 6
   $row.state=if($last -match 'HAS COMPLETED SUCCESSFULLY'){'completed'}elseif($last -match 'HAS NOT BEEN COMPLETED'){'aborted'}else{'incomplete'}
   $row.last=[string]($last|Where-Object {$_ -match '^\s*1\s+\d+'}|Select-Object -Last 1)
  }
  if(Test-Path "$d/test.log"){$row.shear=@(Get-Content "$d/test.log" -Tail 3|ForEach-Object {[string]$_})}
  if(Test-Path "$d/extract.exit"){$row.extraction=[int](Get-Content "$d/extract.exit")}
  if(Test-Path "$d/solver.exit"){$row.solver=[int](Get-Content "$d/solver.exit")}
  $row|ConvertTo-Json -Compress
 }
}"""
def check(row):
    case=row['case']
    assert case in cases
    base=root/'recovery/server/plymorph/runs'/('energy_'+case)
    law=row['law']
    if law=='archived':
        assert row['state']=='aborted'
        assert row['deck']==hashlib.sha256((base/'model.inp').read_bytes()).hexdigest().upper()
        m=re.search(r'mode (\d+) length ([.\d]+) ratio ([.\d]+)',row['failure'])
        assert m and m[1]=='3' and float(m[3])<=1
        source=base/'umat.for'
    else:
        source=root/'mechanics/mixed.for'
        measured=np.array([list(map(float,s.split())) for s in row['shear']])
        np.testing.assert_allclose(measured[:,0],[.25,.5,.75])
        np.testing.assert_allclose(measured[:,1],.788,rtol=.0001)
        np.testing.assert_allclose(measured[:,2],2*4250*.788/79**2/measured[:,0])
        deck=(base/'model.inp').read_bytes().replace(b'constants=13',b'constants=14').replace(
             b'79., 81.5, 106.3, 0.277, 0.5',b'79., 81.5, 106.3, 0.277, 0.5, 0.788')
        assert row['deck']==hashlib.sha256(deck+b'\r\n').hexdigest().upper()
    assert row['umat']==hashlib.sha256(source.read_bytes()).hexdigest().upper()

if __name__=='__main__':
    folder.mkdir(exist_ok=True)
    path=folder/'evidence.json'
    if '--fetch' in sys.argv:
        raw=subprocess.check_output([sys.executable,str(root/'recovery/remote.py'),ps])
        rows=[json.loads(line) for line in raw.splitlines() if line.strip()]
    else:
        rows=json.loads(path.read_text())
    for row in rows:
        print(row['case'],row['law'],row.get('state'),row.get('failure',row.get('last')))
        check(row)
    assert {r['case'] for r in rows if r['law']=='archived'}==set(cases)
    if '--fetch' in sys.argv:
        path.write_text(json.dumps(rows,indent=2)+'\n')
