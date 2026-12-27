"""Read-only verification of the recovered early snapshot."""
import csv, hashlib, json, re, sys
from pathlib import Path

root = Path(__file__).resolve().parent
early = root/'early'
pilot = early/'artifacts/abaqus-elastic-pilot'
out = root/'reproduced'
out.mkdir(exist_ok=True)
with (root/'early_hashes.csv').open(encoding='utf-8-sig') as f:
    files = list(csv.DictReader(f))
assert len(files)==13
for row in files:
    if row['file'].endswith(('.pdf','.md')) and not (early/row['file'].replace(chr(92),'/')).exists() and ('HANDOFF' in row['file'] or row['file'].endswith('.pdf')):
        print('Skipping excluded reference',row['file'])
        continue
    assert hashlib.sha256((early/row['file'].replace(chr(92),'/')).read_bytes()).hexdigest().upper()==row['sha256']
sys.path.insert(0,str(early/'scripts'))
import open_hole_elastic as elastic
import validate_paper_tables as tables
tables.OUT = out/'table_arithmetic.json'
tables.main()
assert json.loads(tables.OUT.read_text())==json.loads((early/'artifacts/paper_validation/table_arithmetic.json').read_text())
deck = out/'elastic.inp'
elastic.write_deck(deck,24)
assert deck.read_text()==(pilot/'open_hole_elastic.inp').read_text()
assert 'THE ANALYSIS HAS COMPLETED SUCCESSFULLY' in (pilot/'open_hole_elastic.sta').read_text()
report = (pilot/'open_hole_elastic.dat').read_text().split('NODE SET GRIP_RIGHT')[-1]
forces = re.findall(r'(?m)^ +\d+ +([-+.\d]+E[+-]\d+)',report)
reaction = sum(map(float, forces))
assert len(forces)==11 and round(reaction)==1859
print('Verified snapshot, table arithmetic and deck. Archived RF1 total:',reaction)
