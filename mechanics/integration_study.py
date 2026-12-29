"""Change only element integration and maximum step in a matched 2 x 2 study."""
from pathlib import Path
import hashlib,json,sys
from types import SimpleNamespace
from verify_shell_points import expected_sections,check_points

root=Path(__file__).resolve().parent
src=root/'inverse_results/shell'
out=root/'integration_results/shell'

def test_points():
    for nip in (1,4):
        values=[SimpleNamespace(elementLabel=1,integrationPoint=i,sectionPoint=SimpleNamespace(number=s))
                for i in range(1,nip+1) for s in (1,2)]
        assert check_points(values,{1:2},nip)==2*nip
        for bad in [values[:-1],values+[values[0]],values[:-1]+[values[0]]]:
            try: check_points(bad,{1:2},nip)
            except ValueError: continue
            raise AssertionError('Accepted missing or repeated point')

def build(write=False):
    test_points()
    meta=json.loads((src/'manifest.json').read_text())
    ref=meta['cases']['731']
    template=(src/'731.inp').read_bytes()
    assert hashlib.sha256(template).hexdigest()==ref['deck']
    out.mkdir(exist_ok=True,parents=True)
    cases={}
    for name in ['s4r_half','s4_base','s4_half']:
        deck=template
        nip=1 if name.startswith('s4r') else 4
        if nip==4:
            assert deck.count(b'type=S4R,')==1
            deck=deck.replace(b'type=S4R,',b'type=S4,')
        if name.endswith('half'):
            assert deck.count(b'1.e-9, 0.00125')==1
            deck=deck.replace(b'1.e-9, 0.00125',b'1.e-9, 0.000625')
        path=out/(name+'.inp')
        if write: path.write_bytes(deck)
        assert path.read_bytes()==deck
        sections=expected_sections(deck.decode('ascii').splitlines())
        assert sum(sections.values())==ref['section_points']
        cases[name]=dict(ref,deck=hashlib.sha256(deck).hexdigest(),
                         section_points=nip*ref['section_points'],in_plane_points=nip)
    data=dict(source=meta['source'],baseline=ref,cases=cases)
    path=out/'manifest.json'
    if write: path.write_text(json.dumps(data,indent=2)+'\n')
    assert json.loads(path.read_text())==data
    print('Integration and increment variants verified')

if __name__=='__main__': build('--write' in sys.argv)
