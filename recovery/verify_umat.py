"""Verify historical UMAT bytes and check interfaces in reconstructed decks."""
from pathlib import Path
import hashlib
import json
import re

root=Path(__file__).resolve().parent
out=root/'reproduced'
source=(root/'umat.for').read_text(encoding='ascii').encode('ascii')
weights=[b'DTIME/(0.0005D0+DTIME)',b'(1.D0-EXP(-DTIME/0.0005D0))']
expected={'umat.for':'77b65222f3319cb33a8cbfdc285fd24a8aa8a433da1e48e760204976cda741fb',
          'exponential.for':'b7d2614d0098360ebff0ca3d8a73a2cd116d53fe751004a9ea31644314286af6'}
if source.count(weights[0])!=1:
    raise ValueError('Unexpected relaxation expression')
for name,weight in zip(expected,weights):
    data=source.replace(weights[0],weight)
    if hashlib.sha256(data).hexdigest()!=expected[name]:
        raise ValueError(name)
    if max(map(len,data.splitlines()))>72:
        raise ValueError('Fixed-form line overflow')
    (out/name).write_bytes(data)
    print(name,'verified',len(data))
manifest=json.loads((out/'deck_checks.json').read_text())
for stem,meta in manifest.items():
    deck=(out/(stem+'.inp')).read_bytes()
    if hashlib.sha256(deck).hexdigest()!=meta['sha256']:
        raise ValueError(stem)
    if deck.count(b'*Depvar\n11\n')!=1 or deck.count(b'*User Material, constants=9\n')!=1:
        raise ValueError(stem)
    props=deck.split(b'*User Material, constants=9\n')[1].split(b'*')[0]
    if list(map(float,re.split(rb'[,\s]+',props.strip())))!=[130000,9000,.34,4250,2330,-1500,47,-235,79]:
        raise ValueError(stem)
print(len(manifest),'deck interfaces verified')
