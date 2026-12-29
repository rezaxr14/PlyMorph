"""Paired shell decks for the fixed-circle free-form and centered rectangle study."""
from inverse_shell import full,export,check,source,np,json,hashlib
from rectangle_reference import candidates,root,expand
from verify_shell_points import expected_sections
import csv,sys

def sha(b): return hashlib.sha256(b).hexdigest()

def layouts():
    with (root/'rectangle_results/pairs.csv').open() as f:
        rows=list(csv.DictReader(f))
    refs={int(r['blocks']):r['rectangle'] for r in rows}
    matched={}
    for k,c in candidates(set(refs)):
        if sha(c.tobytes())==refs[k[0]]: matched[k[0]]=c
    assert len(matched)==len(refs)==8
    done=set()
    for r in rows:
        name=r['name']
        area=int(r['blocks'])
        assert r['rectangle']==refs[area]
        if area not in done:
            yield 'rect_'+str(area),area,matched[area]
            done.add(area)
        method='nsga' if name.isdigit() else 'flow'
        base=root/(method+'_results')
        path=base/(name+'.npz')
        record,=[a for a in json.loads((base/'audit.json').read_text()) if a['sha256']==sha(path.read_bytes())]
        with np.load(path) as d:
            j=record['index']
            assert d['responses'][j,0]==float(r['free_first_N'])
            yield 'free_'+name,area,expand(d['blocks'][j])

def build(write=False):
    out=root/'search_results/shell'
    out.mkdir(exist_ok=True)
    cases={}
    for name,area,c in layouts():
        assert c.sum()==16*area
        data=full((10,10,2),c,12)
        deck=export(name,data)
        path=out/(name+'.inp')
        if write: path.write_bytes(deck)
        assert path.read_bytes()==deck
        ne,points=check(path,data)
        expected=expected_sections(deck.decode('ascii').splitlines())
        assert ne==len(expected)==5520 and points==sum(expected.values())
        cases[name]=dict(blocks=area,deck=sha(deck),candidate=sha(c.tobytes()),
                         elements=ne,section_points=points)
    assert len(cases)==28
    manifest=dict(cases=cases,source={f:sha((source/f).read_bytes()) for f in
                  ('umat.for','run_reinforced.cmd','extract_progressive.py')})
    path=out/'manifest.json'
    if write: path.write_text(json.dumps(manifest,indent=2)+'\n')
    assert json.loads(path.read_text())==manifest
    print(len(cases),'decks verified')

if __name__=='__main__': build('--write' in sys.argv)
