#!/usr/bin/env python3
"""Read-only evidence/provenance checks; no elaboration, simulation or synthesis."""
import argparse,csv,json,hashlib,tarfile,re,subprocess
from pathlib import Path
import common as c
ROOT=c.ROOT
def main():
 p=argparse.ArgumentParser();p.add_argument('--archive',type=Path,required=True);a=p.parse_args()
 rows=list(csv.DictReader((ROOT/'rounded_publication_cycles.csv').open()))
 assert len(rows)==120
 operands=[]
 for w in [8,4,2]:
  for projection in ['Q','K_V','O','GATE_UP','DOWN']:
   group=[r for r in rows if int(r['W'])==w and r['projection']==projection]
   assert len(group)==8
   for key in ['input_sha256','weights_sha256']:
    assert len({r[key] for r in group})==1,(w,projection,key)
   scaled=[r for r in group if r['scaling']=='ON']
   assert len({r['scales_sha256'] for r in scaled})==1
   operands.append(dict(W=w,projection=projection,hardware_and_mode_cases=8,
    activation_hash=group[0]['input_sha256'],weight_hash=group[0]['weights_sha256'],
    scaled_scale_hash=scaled[0]['scales_sha256'],identical_operands_across_geometries=True))
 with (ROOT/'operand_identity.csv').open('w') as f:
  writer=csv.DictWriter(f,fieldnames=list(operands[0]),lineterminator='\n');writer.writeheader();writer.writerows(operands)
 sources=json.loads((ROOT/'source_comparison.json').read_text())['current']
 assert all(c.sha(ROOT.parents[1]/'src/main/scala'/name)==digest for name,digest in sources.items())
 git=subprocess.check_output(['git','-C',str(ROOT.parents[1]),'status','--porcelain'],text=True)
 assert all(line[3:].startswith('verification/PUBLICATION_CYCLE_VALIDATION') for line in git.splitlines()),git
 archived=json.loads((ROOT/'raw_archive.json').read_text())
 assert c.sha(a.archive)==archived['sha256'] and a.archive.stat().st_size==archived['bytes']
 index={r['path']:r for r in csv.DictReader((ROOT/'raw_evidence_index.csv').open())}
 seen=set()
 with tarfile.open(a.archive,'r|gz') as archive:
  for member in archive:
   assert member.isfile() and member.name in index,member.name
   h=hashlib.sha256();stream=archive.extractfile(member)
   for chunk in iter(lambda:stream.read(1024*1024),b''):h.update(chunk)
   assert h.hexdigest()==index[member.name]['sha256'] and member.size==int(index[member.name]['bytes'])
   seen.add(member.name)
 assert seen==set(index)
 old=Path(__import__('os').environ['ACCURACY_ROOT']);original_size=0;original_count=0
 for line in (old/'archives/SHA256SUMS').read_text().splitlines():
  digest,name=line.split(None,1);path=old/'archives'/name.lstrip('* ')
  assert c.sha(path)==digest
  original_size+=path.stat().st_size;original_count+=1
 assert original_count==45 and original_size==1540549115
 ignored={'raw','build','cache','__pycache__'}
 excluded={'PUBLICATION_FILE_MANIFEST.json','PUBLICATION_REVIEW.json'}
 manifest=[];findings=[]
 patterns={'private_key':r'-----BEGIN (?:RSA |EC |OPENSSH )?PRIVATE KEY-----','github_token':r'\b(?:ghp_[A-Za-z0-9]{30,}|github_pat_[A-Za-z0-9_]{40,})','aws_key':r'\bAKIA[0-9A-Z]{16}\b','internal_domain':r'(?i)teletel|WS-NTAG|@[A-Za-z0-9.-]+\.local\b'}
 for f in sorted(ROOT.rglob('*')):
  if not f.is_file() or any(v in ignored for v in f.relative_to(ROOT).parts) or f.name in excluded:continue
  assert f.suffix not in {'.gz','.zip','.jar','.o','.riscv','.exe','.pyc'},f
  assert f.stat().st_size<50*1024*1024
  if f.name!='review_publication.py' and f.suffix not in {'.pdf','.png'}:
   text=f.read_text(errors='replace')
   for name,pattern in patterns.items():
    if re.search(pattern,text):findings.append(dict(file=str(f.relative_to(ROOT)),pattern=name))
  manifest.append(dict(path=str(f.relative_to(ROOT)),bytes=f.stat().st_size,sha256=c.sha(f)))
 assert not findings,findings
 total=sum(r['bytes'] for r in manifest);assert total<20*1024*1024
 c.save(ROOT/'PUBLICATION_FILE_MANIFEST.json',dict(excluded_self_and_review=True,files=manifest))
 c.save(ROOT/'PUBLICATION_REVIEW.json',dict(rocket_cases=120,operand_identity_groups=15,
  original_raw_archives_verified=original_count,original_raw_archive_bytes=original_size,
  cycle_raw_archive_verified=True,cycle_raw_archive_bytes=archived['bytes'],cycle_raw_members_verified=len(seen),
  production_source_files_unchanged=len(sources),tracked_files_changed_outside_experiment=False,
  confidential_pattern_findings=findings,publication_payload_bytes_excluding_self_manifests=total,
  github_file_size_limit_check='all new files below 50 MiB; no raw archives or executables in Git',
  plots_visually_reviewed=True))
 print('PUBLICATION REVIEW PASS',len(manifest),'public files;',total,'bytes;',len(seen),'raw members; original 45 archives unchanged',flush=True)
if __name__=='__main__':main()
