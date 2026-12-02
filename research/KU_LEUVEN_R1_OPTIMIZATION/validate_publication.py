import csv,hashlib,json,sys,tempfile
from pathlib import Path
import numpy as np
ROOT=Path(__file__).resolve().parent
OUT=Path('/home/kioannou/ku-leuven-r1-build')
REPO=ROOT.parents[1]
BASE=REPO/'research/KU_LEUVEN_MATCHED_BENCHMARK/results'
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def rows(p):
 with Path(p).open() as f:return list(csv.DictReader(f))
def load(p):return json.loads(Path(p).read_text())
v=load(ROOT/'results/validation.json');assert v['completed_cases']==30 and not v['failures'] and v['bit_mismatches']==0
manifest=load(ROOT/'source_manifest.json')
assert {p.name:sha(p) for p in (REPO/'src/main/scala').glob('*.scala')}==manifest['production_source_sha256']
for name,h in manifest['baseline_csv_sha256'].items():assert sha(BASE/name)==h
for name,s in load(ROOT/'raw_evidence_index.json').items():
 p=OUT/name;assert p.stat().st_size==s['bytes'] and sha(p)==s['sha256'],name
new=rows(ROOT/'results/projection_cycles.csv');assert len(new)==30
keys=set();elements=0
for row in new:
 geom=row['engine'].split('-')[1];fmt=row['format'];r,k,n=map(int,[row['r'],row['k'],row['n']]);shape=row['workload']
 key=(geom,fmt,shape,r);assert key not in keys;keys.add(key)
 d=OUT/'fixtures'/f'{shape}-{r}-{k}-{n}-{fmt}-balanced'
 raw=load(OUT/'cases'/f'{geom}-{fmt}-{shape}-R{r}.json');assert all(str(raw[f])==row[f] for f in row),key
 a=d/(row['engine']+'.output');e=d/'expected'
 assert sha(a)==row['output_sha256'] and sha(e)==row['expected_sha256'] and a.read_bytes()==e.read_bytes(),key
 assert sha(d/'x')==row['x_sha256'] and sha(d/'w2')==row['w2_sha256']
 log=(d/(row['engine']+'.log')).read_text().splitlines();ctr=json.loads(next(l for l in reversed(log) if l.startswith('{')))
 assert all(str(row[f])==str(x) for f,x in ctr.items())
 oldgeom='wide' if geom=='wider1' else 'compact'
 b=next(x for x in rows(BASE/f'{fmt}-qwen.csv') if x['engine']==f'lumixed-{oldgeom}-1' and x['workload']==shape and x['r']==str(r))
 for f in ['x_sha256','w2_sha256','ternary_sha256','expected_sha256','output_sha256']:assert b[f]==row[f],f
 elements+=r*n
for w in rows(ROOT/'results/weighted_196_projection_cycles.csv'):
 group=[x for x in new if x['engine']==f"lumixed-{w['configuration']}-1" and x['format']==w['format'] and x['r']==w['r']]
 assert len(group)==5
 counts={'Q':28,'KV':56,'O':28,'GateUp':56,'Down':28}
 assert sum(int(x['cycles'])*counts[x['workload']] for x in group)==int(w['new_cycles'])
public=[p for p in ROOT.rglob('*') if p.is_file() and '__pycache__' not in p.parts]
assert all(p.stat().st_size<20*1024**2 for p in public)
report={'validated_cases':30,'output_elements_checked':elements,'bit_mismatches':0,'raw_index_verified':True,'baseline_hash_matches':30,'production_sources_unchanged':True,'weighted_rows_verified':6,'public_bytes_before_review':sum(p.stat().st_size for p in public),'additional_simulations':0}
(ROOT/'PUBLICATION_REVIEW.json').write_text(json.dumps(report,indent=2)+'\n')
print(json.dumps(report))
