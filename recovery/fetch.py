"""Retrieve compact solver evidence from verified SSH host without copying ODBs."""
from pathlib import Path
import zipfile,base64,io,subprocess,sys,hashlib,json

root=Path(__file__).resolve().parent
ps=r"""
Add-Type -AssemblyName System.IO.Compression
$m=[IO.MemoryStream]::new()
$z=[IO.Compression.ZipArchive]::new($m,[IO.Compression.ZipArchiveMode]::Create,$true)
foreach($base in @($PWD.Path,"D:\plymorph-experiments\runs\rectangle_check","D:\plymorph-experiments\runs\rectslide_check")){
 $prefix=Split-Path $base -Leaf
 foreach($f in Get-ChildItem -LiteralPath $base -Recurse -File){
  $rel=$f.FullName.Substring($base.Length+1).Replace("\","/")
  if($rel -match "(^|/)(site-packages|venv|.venv|__pycache__|numpy|scipy|Lib|Scripts/runs|artifacts/transfer)/"){continue}
  if($f.Length -gt 8MB){continue}
  if($f.Name -notin "inputs.json","summary.json","reaction.csv","damage.json","solver.exit","status.txt","hashes.json","umat.for","archive.csv","extract_progressive.py","run_reinforced.cmd","model.inp" -and $rel -notmatch "^(scripts|abaqus|reports)/.*[.](for|py|ps1|inp|md|txt)$"){continue}
  $e=$z.CreateEntry("$prefix/$rel")
  $o=$e.Open()
  $b=[IO.File]::ReadAllBytes($f.FullName)
  $o.Write($b,0,$b.Length)
  $o.Close()
 }
}
$z.Dispose()
[Convert]::ToBase64String($m.ToArray())
"""
raw=subprocess.check_output([sys.executable,str(root/'remote.py'),ps])
blob=base64.b64decode(raw.strip(),validate=True)
z=zipfile.ZipFile(io.BytesIO(blob))
if z.testzip():raise ValueError('CRC failure')
dest=root/'server'
manifest={}
for name in z.namelist():
    p=(dest/name).resolve()
    if not p.is_relative_to(dest) or ':' in name or name in manifest:raise ValueError(name)
    data=z.read(name)
    p.parent.mkdir(exist_ok=True,parents=True)
    p.write_bytes(data)
    manifest[name]=hashlib.sha256(data).hexdigest()
(root/'server_manifest.json').write_text(json.dumps(manifest,indent=2)+'\n')
print(len(manifest),len(blob),sum(n.endswith('/summary.json') for n in manifest))
