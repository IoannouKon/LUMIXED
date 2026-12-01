#!/usr/bin/env python3
"""Verify final compact/public evidence and separately archived raw members."""
from pathlib import Path
import os,json,csv,hashlib,tarfile,subprocess,re,argparse
import common as c
ROOT=c.ROOT;REPO=ROOT.parents[1];BASE=Path(os.environ['ID8_ROOT']);OLD=Path(os.environ['ACCURACY_ROOT'])
def main():
 p=argparse.ArgumentParser();p.add_argument('--archive',type=Path,required=True);a=p.parse_args()
 facts=json.loads((ROOT/'validation_summary.json').read_text());assert facts['cases']==60 and facts['arithmetic_mismatches']==0
 assert len(list(csv.DictReader((ROOT/'id16_projection_cycles.csv').open())))==60
 assert len(list(csv.DictReader((ROOT/'id8_vs_id16_projection_cycles.csv').open())))==60
 weighted=list(csv.DictReader((ROOT/'weighted_196_projection_cycles.csv').open()));assert len(weighted)==12
 assert all(int(r['calls'])==196 for r in weighted)
 params=json.loads((ROOT/'configuration_manifest.json').read_text())['configurations']
 for x in [r for r in params if r['DMA_ID']==8]:
  y=next(r for r in params if r['configuration']==x['configuration'] and r['DMA_ID']==16)
  expected=dict(x['parameters']);expected['Dma_Ids']=16;assert expected==y['parameters']
 for f in ROOT.glob('*.py'):compile(f.read_text(),str(f),'exec')
 source=json.loads((ROOT/'source_provenance.json').read_text())['production_source_hashes']
 assert all(c.sha(REPO/'src/main/scala'/k)==v for k,v in source.items())
 status=subprocess.check_output(['git','status','--porcelain'],cwd=REPO,text=True)
 assert all(line[3:].startswith('verification/ID16_PUBLICATION_EVALUATION') for line in status.splitlines()),status
 assert not subprocess.check_output(['git','status','--porcelain'],cwd=BASE.parents[1])
 for f in (ROOT/'ppa').glob('B*/rtl_manifest.json'):
  m=json.loads(f.read_text());assert not m['Vivado_executed'] and m['source_id_bits']==4
  assert all(c.sha(ROOT/r['path'])==r['sha256'] for r in m['files'])
 info=json.loads((ROOT/'raw_archive.json').read_text())
 assert c.sha(a.archive)==info['sha256'] and a.archive.stat().st_size==info['bytes']
 index={r['path']:r for r in csv.DictReader((ROOT/'raw_evidence_index.csv').open())};seen=set()
 with tarfile.open(a.archive,'r|gz') as archive:
  for member in archive:
   assert member.isfile() and member.name in index
   h=hashlib.sha256();stream=archive.extractfile(member)
   for chunk in iter(lambda:stream.read(1024*1024),b''):h.update(chunk)
   assert h.hexdigest()==index[member.name]['sha256'] and member.size==int(index[member.name]['bytes'])
   seen.add(member.name)
 assert seen==set(index)
 id8_info=json.loads((BASE/'raw_archive.json').read_text());id8_archive=a.archive.parent/id8_info['filename']
 assert c.sha(id8_archive)==id8_info['sha256']
 count=0;total_original=0
 for line in (OLD/'archives/SHA256SUMS').read_text().splitlines():
  digest,name=line.split(None,1);f=OLD/'archives'/name.lstrip('* ')
  assert c.sha(f)==digest;count+=1;total_original+=f.stat().st_size
 assert count==45 and total_original==1540549115
 excluded={'cache','build','raw','__pycache__'};selfs={'PUBLICATION_FILE_MANIFEST.json','PUBLICATION_REVIEW.json'}
 files=[];findings=[]
 patterns={'private_key':r'-----BEGIN (?:RSA |EC |OPENSSH )?PRIVATE KEY-----','github_token':r'\b(?:ghp_[A-Za-z0-9]{30,}|github_pat_[A-Za-z0-9_]{40,})','internal_domain':r'(?i)teletel|WS-NTAG|@[A-Za-z0-9.-]+\.local\b'}
 for f in sorted(ROOT.rglob('*')):
  if not f.is_file() or any(v in excluded for v in f.relative_to(ROOT).parts) or f.name in selfs:continue
  assert f.suffix not in {'.gz','.zip','.jar','.o','.riscv','.exe','.pyc'},f
  assert f.stat().st_size<50*1024*1024
  if f.name!='review_id16.py' and f.suffix not in {'.pdf','.png'}:
   text=f.read_text(errors='replace')
   for name,pattern in patterns.items():
    if re.search(pattern,text):findings.append(dict(file=str(f.relative_to(ROOT)),pattern=name))
  files.append(dict(path=str(f.relative_to(ROOT)),bytes=f.stat().st_size,sha256=c.sha(f)))
 assert not findings,findings
 total=sum(r['bytes'] for r in files);assert total<20*1024*1024
 c.save(ROOT/'PUBLICATION_FILE_MANIFEST.json',dict(excluded_self_and_review=True,files=files))
 c.save(ROOT/'PUBLICATION_REVIEW.json',dict(cases=60,weighted_comparisons=12,public_files_excluding_self_manifests=len(files),public_bytes_excluding_self_manifests=total,
  raw_archive_bytes=info['bytes'],raw_members_verified=len(seen),id8_archive_unchanged=True,original_numerical_archives_unchanged=count,
  original_numerical_archive_bytes=total_original,production_source_files_unchanged=len(source),only_experimental_files_changed=True,
  confidential_pattern_findings=findings,all_new_files_below_50_MiB=True,Vivado_executed=False))
 print('ID16 PUBLICATION REVIEW PASS:',len(files),'compact files,',total,'bytes;',len(seen),'raw members; ID8/numerical archives unchanged',flush=True)
if __name__=='__main__':main()
