#!/usr/bin/env python3
"""Read-only final data integrity, scope and compact-publication review."""
from pathlib import Path
import os,json,csv,subprocess,re,hashlib,tarfile,argparse
import common as c
ROOT=c.ROOT;BASE=Path(os.environ['ID8_ROOT']);OLD=Path(os.environ['ACCURACY_ROOT'])
def main():
 p=argparse.ArgumentParser();p.add_argument('--archive',type=Path,required=True);a=p.parse_args()
 facts=json.loads((ROOT/'validation_summary.json').read_text());assert facts['new_cases']==30 and facts['arithmetic_mismatches']==0
 assert len(list(csv.DictReader((ROOT/'all_lane_projection_cycles.csv').open())))==45
 assert len(list(csv.DictReader((ROOT/'cycle_comparison.csv').open())))==30
 weighted=list(csv.DictReader((ROOT/'weighted_196_projection_cycles.csv').open()));assert len(weighted)==9 and all(int(r['calls'])==196 for r in weighted)
 params=json.loads((ROOT/'configuration_manifest.json').read_text())['configurations']
 b=next(r['parameters'] for r in params if r['GROUP_SCALE_YS']==4)
 for r in params:
  expected=dict(b);expected['GROUP_SCALE_YS']=r['GROUP_SCALE_YS'];assert expected==r['parameters']
 source=json.loads((ROOT/'source_provenance.json').read_text())['production_source_hashes']
 assert all(c.sha(ROOT.parents[1]/'src/main/scala'/k)==v for k,v in source.items())
 status=subprocess.check_output(['git','status','--porcelain'],cwd=ROOT.parents[1],text=True)
 assert all(line[3:].startswith('verification/GROUP_SCALE_LANE_EVALUATION') for line in status.splitlines()),status
 assert not subprocess.check_output(['git','status','--porcelain'],cwd=BASE.parents[1])
 for row in csv.DictReader((ROOT/'baselines/lane4_projection_cycles.csv').open()):
  case=f"B8_RF4_YS4_ID8_scaled_W{row['W']}_{row['projection']}"
  assert c.sha(BASE/'raw/rocket'/case/'output.bin')==row['output_sha256']
 index={r['path']:r for r in csv.DictReader((ROOT/'raw_evidence_index.csv').open())}
 info=json.loads((ROOT/'raw_archive.json').read_text());assert c.sha(a.archive)==info['sha256']
 seen=set()
 with tarfile.open(a.archive,'r|gz') as archive:
  for member in archive:
   assert member.isfile() and member.name in index
   h=hashlib.sha256();stream=archive.extractfile(member)
   for data in iter(lambda:stream.read(1024*1024),b''):h.update(data)
   assert h.hexdigest()==index[member.name]['sha256'] and member.size==int(index[member.name]['bytes'])
   seen.add(member.name)
 assert seen==set(index)
 old_info=json.loads((BASE/'raw_archive.json').read_text());assert c.sha(a.archive.parent/old_info['filename'])==old_info['sha256']
 count=0;original_bytes=0
 for line in (OLD/'archives/SHA256SUMS').read_text().splitlines():
  digest,name=line.split(None,1);f=OLD/'archives'/name.lstrip('* ')
  assert c.sha(f)==digest;count+=1;original_bytes+=f.stat().st_size
 assert count==45 and original_bytes==1540549115
 excluded={'cache','build','raw','__pycache__'};selfs={'PUBLICATION_REVIEW.json','PUBLICATION_FILE_MANIFEST.json'}
 patterns={'private_key':r'-----BEGIN (?:RSA |EC |OPENSSH )?PRIVATE KEY-----','github_token':r'\b(?:ghp_[A-Za-z0-9]{30,}|github_pat_[A-Za-z0-9_]{40,})','internal_domain':r'(?i)teletel|WS-NTAG|@[A-Za-z0-9.-]+\.local\b'}
 files=[];findings=[]
 for f in sorted(ROOT.rglob('*')):
  if not f.is_file() or any(v in excluded for v in f.relative_to(ROOT).parts) or f.name in selfs:continue
  assert f.suffix not in {'.gz','.zip','.jar','.o','.riscv','.exe','.pyc'} and f.stat().st_size<50*1024*1024
  if f.name!='review.py' and f.suffix not in {'.pdf','.png'}:
   text=f.read_text(errors='replace')
   for name,pattern in patterns.items():
    if re.search(pattern,text):findings.append(dict(file=str(f.relative_to(ROOT)),pattern=name))
  files.append(dict(path=str(f.relative_to(ROOT)),bytes=f.stat().st_size,sha256=c.sha(f)))
 assert not findings,findings
 total=sum(r['bytes'] for r in files);assert total<20*1024*1024
 c.save(ROOT/'PUBLICATION_FILE_MANIFEST.json',dict(excluded_self_and_review=True,files=files))
 c.save(ROOT/'PUBLICATION_REVIEW.json',dict(new_cases=30,reused_baselines=15,weighted_comparisons=9,raw_archive_verified=True,raw_bytes=info['bytes'],raw_members_verified=len(seen),
  baseline_outputs_unchanged=15,id8_archive_unchanged=True,original_numerical_archives_unchanged=count,original_numerical_archive_bytes=original_bytes,
  production_sources_unchanged=len(source),confidential_pattern_findings=findings,public_bytes_excluding_self_manifests=total,public_files_excluding_self_manifests=len(files),all_new_files_below_50_MiB=True,Vivado_executed=False))
 print('Publication review PASS:',len(files),'files,',total,'bytes',flush=True)
if __name__=='__main__':main()
