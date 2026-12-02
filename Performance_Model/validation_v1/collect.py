"""Collect only LUMIXED timing targets; retain other research evidence in the audit."""
import csv,hashlib,io,json,subprocess,tarfile
from pathlib import Path
ROOT=Path(__file__).resolve().parent
REPO=ROOT.parents[1]
OUT=Path('/home/kioannou/lumixed-model-v1-build')
GIT='/mnt/c/Users/k.ioannou/AppData/Local/Programs/Git/cmd/git.exe'
WIN='E:\\Storage\\ChipyardSetup\\LUMIXED-model-v1'
BRANCHES={
 'publication-cycle-validation':'verification/PUBLICATION_CYCLE_VALIDATION',
 'id16-publication-evaluation':'verification/ID16_PUBLICATION_EVALUATION',
 'group-scale-lane-evaluation':'verification/GROUP_SCALE_LANE_EVALUATION',
 'ku-leuven-matched-benchmark':'research/KU_LEUVEN_MATCHED_BENCHMARK',
 'ku-leuven-r1-optimization':'research/KU_LEUVEN_R1_OPTIMIZATION',
 'ku-leuven-configuration-sweep':'research/KU_LEUVEN_CONFIGURATION_SWEEP',
 'rounded-accuracy-publication':'verification/ROUNDED_NUMERICAL_ACCURACY'}
STAGES=['load_x','generate_brams','load_w_and_select','store_o']
def git(*args):return subprocess.check_output([GIT,'-C',WIN,*args])
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def save(p,data):
 p=Path(p);p.parent.mkdir(parents=True,exist_ok=True);p.write_text(json.dumps(data,indent=2)+'\n')
def rows(p):
 with Path(p).open(newline='',encoding='utf-8-sig') as f:return list(csv.DictReader(f))
def write(p,data):
 p.parent.mkdir(parents=True,exist_ok=True)
 if not data:return
 with p.open('w',newline='') as f:
  w=csv.DictWriter(f,fieldnames=list(dict.fromkeys(k for r in data for k in r)),lineterminator='\n');w.writeheader();w.writerows(data)
def retrieve():
 OUT.mkdir(parents=True,exist_ok=True);refs={};paths={}
 for branch,prefix in BRANCHES.items():
  ref='origin/research/'+branch;commit=git('rev-parse',ref).decode().strip();dest=OUT/'sources'/branch
  mark=dest/'revision.json'
  if not mark.exists() or json.loads(mark.read_text())['commit']!=commit:
   data=git('archive',commit,prefix)
   dest.mkdir(parents=True,exist_ok=True)
   with tarfile.open(fileobj=io.BytesIO(data)) as archive:
    for member in archive.getmembers():
     target=(dest/member.name).resolve();assert target.is_relative_to(dest.resolve())
    archive.extractall(dest)
   save(mark,{'commit':commit})
  refs[branch]={'commit':commit,'prefix':prefix,'csvs':[]};paths[branch]=dest/prefix
  for p in paths[branch].rglob('*.csv'):
   rr=rows(p);refs[branch]['csvs'].append({'path':str(p.relative_to(dest)),'sha256':sha(p),'rows':len(rr),'columns':list(rr[0]) if rr else []})
 baseline=OUT/'Model_v81.py';baseline.write_bytes(git('show','13c701b:Performance_Model/Model.py'))
 save(ROOT/'source_branches.json',refs)
 return paths,refs

def collect():
 paths,refs=retrieve();dataset=[];consumed={};excluded=[]
 def append(raw,path,branch,profile='rocket_mm_magic',cohort='frozen_v1',activation='fp32',rounded=True,geom=None,lanes=None,kind='standard',prefix=''):
  if kind=='native' and not raw.get('engine','').startswith('lumixed-'):
   excluded.append({'source':str(path),'reason':'Non-LUMIXED engine excluded from all calibration and validation targets','engine':raw.get('engine')});return
  if raw.get('status',raw.get('result','PASS')) not in ['PASS','COMPLETE'] or int(raw.get('simulator_exit',0))!=0:
   excluded.append({'source':str(path),'reason':'Failed simulator/numerical case','case':raw.get('case',raw.get('workload',''))});return
  if int(raw.get('arithmetic_mismatches',raw.get('arithmetic_bit_mismatches',0)))!=0:raise ValueError('Arithmetic-invalid timing row')
  def take(*names,default=None):
   for name in names:
    if name in raw and raw[name]!='':return raw[name]
   return default
  b,rf,ys=geom if geom else [int(take(name,name.lower())) for name in ['B','RF','YS']]
  scaled=str(take('scaling','mode',default='OFF')).lower() in ['on','scaled','true']
  if kind=='original':scaled='GROUP_SCALED' in str(path)
  if branch=='group-scale-lane-evaluation':scaled=True
  if kind=='native':scaled=False
  w=int(take('W','weight_bits','precision',default=2))
  g=int(take('group_size','G',default=64 if w==2 else 32)) if scaled else 0
  r,k,n=[int(take(key,key.lower())) for key in ['R','K','N']]
  fieldmap={'generate_brams':'generate','load_w_and_select':'weight_select_overlap','store_o':'store_output'}
  stages={s:int(take(prefix+s,prefix+fieldmap.get(s,s),default=0)) for s in STAGES}
  total=sum(stages.values());reported=int(take(prefix+'total','cycles',default=total))
  if kind!='native':assert total==reported,('stage accounting',str(path),raw)
  inp=take('input_sha256','x_sha256',default='');weight=take('weights_sha256','ternary_sha256',default='')
  ls=lanes if lanes is not None else int(take('GROUP_SCALE_YS',default=ys))
  d=dict(B=b,RF=rf,YS=ys,DMA_ID=int(take('DMA_ID',default=8)),R=r,K=k,N=n,W=w,
   activation=activation,scaled=scaled,group_size=g,group_scale_ys=ls,rounded=rounded,
   profile=profile,cohort=cohort,projection=take('projection','workload',default=f'{r}x{k}x{n}'),
   boundary='native_reset_start_done_readout' if kind=='native' else 'exclusive_PC_controller',
   measurement_total=reported,total=total,boundary_residue=reported-total,**stages,
   load_w=int(take(prefix+'load_w',default=0)),select_accumulate=int(take(prefix+'select_accumulate','select_with_pipe',default=0)),
   input_sha256=inp,weights_sha256=weight,scales_sha256=take('scales_sha256',default=''),
   reference_sha256=take('reference_sha256','expected_sha256',default=''),output_sha256=take('output_sha256',default=''),
   simulator_sha256=take('simulator_sha256',default=''),firmware_sha256=take('elf_sha256','firmware_sha256',default=''),
   source_branch=branch,source_commit=refs[branch]['commit'] if branch in refs else '13c701bce0dc2e45fd0dba9877b65ab35b2beae8',
   source_file=str(path.relative_to(OUT)) if path.is_relative_to(OUT) else str(path.relative_to(REPO)),
   source_row_sha256=hashlib.sha256(json.dumps(raw,sort_keys=True).encode()).hexdigest(),
   provenance_status='historical class-byte/ELF equivalence unproven' if cohort=='historical_v81' else 'pinned frozen V1 research provenance',
   calibration_eligible=bool(inp and weight))
  d['activation_bits']={'int8':8,'int16':16,'fp16':16,'fp32':32}[activation]
  d['arithmetic_mode']='rounded_group_fma' if rounded and scaled else 'rounded_subtotal_add' if rounded else 'exact_final_round'
  d['DMA_bits']=64;d['W_BUFFS']=2;d['output_bits']=32
  d['memory_latency']='mm_magic functional plus cache/interconnect' if profile=='rocket_mm_magic' else int(profile.rsplit('latency',1)[1])
  d['source_revision']='9673f0b (archive metadata; classes not established)' if cohort=='historical_v81' else '13c701bce0dc2e45fd0dba9877b65ab35b2beae8'
  dataset.append(d)
 def consume(branch,name,**kw):
  p=paths[branch]/name;rr=rows(p);consumed[str(p)]=len(rr)
  for raw in rr:append(raw,p,branch,**kw)
 for dirname in ['QWEN_RESULTS_GROUP_SCALED','QWEN_RESULTS_UNSCALED']:
  p=REPO/'verification'/dirname/'matmul_stage_cycles.csv';rr=rows(p);assert len(rr)==120
  consumed[str(p)]=len(rr)
  for raw in rr:append(raw,p,'standalone-main',cohort='historical_v81',rounded=False,kind='original')
 consume('publication-cycle-validation','rounded_publication_cycles.csv')
 consume('publication-cycle-validation','rounded_tilelink_cycles.csv',profile='tilelink_latency6')
 consume('id16-publication-evaluation','id16_projection_cycles.csv')
 consume('group-scale-lane-evaluation','new_projection_cycles.csv',geom=(8,4,4))
 branch='publication-cycle-validation';p=paths[branch]/'exact_vs_rounded_cycles.csv';consumed[str(p)]=len(rows(p))
 for raw in rows(p):
  for mode in ['exact','rounded']:
   profile='tilelink_latency6' if 'TileLink' in raw.get('boundary','') else 'rocket_mm_magic'
   append(raw,p,branch,profile=profile,rounded=mode=='rounded',prefix=mode+'_')
 for name in ['int-qwen.csv','fp32-qwen.csv','int-smoke.csv','fp32-smoke.csv','int-latency6.csv','int-sensitivity.csv']:
  p=paths['ku-leuven-matched-benchmark']/'results'/name
  if not p.exists():continue
  rr=rows(p);consumed[str(p)]=len(rr)
  for raw in rr:
   if not raw.get('engine','').startswith('lumixed-'):
    excluded.append({'source':str(p.relative_to(OUT)),'reason':'KU engine; not a LUMIXED calibration target','engine':raw.get('engine')});continue
   geom=(8,8,2) if 'compact' in raw['engine'] else (8,4,4)
   lat=raw.get('service_latency','1')
   append(raw,p,'ku-leuven-matched-benchmark',profile='tilelink_latency'+lat,activation='fp32' if name.startswith('fp32') else 'int8',rounded=False,geom=geom,kind='native')
 p=paths['ku-leuven-r1-optimization']/'results/projection_cycles.csv';rr=rows(p);consumed[str(p)]=len(rr)
 for raw in rr:
  geom=(16,8,1) if 'compactr1' in raw['engine'] else (32,4,1)
  append(raw,p,'ku-leuven-r1-optimization',profile='tilelink_latency1',activation='fp32' if raw['format']=='fp32' else 'int8',rounded=False,geom=geom,kind='native')
 # Summary accuracy CSVs deliberately have no timing targets. Retain their audit.
 audits=[]
 for branch,root in paths.items():
  for p in root.rglob('*.csv'):
   if str(p) not in consumed:
    audits.append({'branch':branch,'path':str(p.relative_to(root)),'reason':('KU-only configuration sweep, never a calibration target' if branch=='ku-leuven-configuration-sweep' else 'Numerical-only, aggregate/weighted, duplicate baseline or diagnostic/comparison table; canonical timing tables selected explicitly')})
 # Collapse reused records; preserve every contributing provenance alias.
 unique={};aliases=[]
 fields=['B','RF','YS','DMA_ID','R','K','N','W','activation','scaled','group_size','group_scale_ys','rounded','profile','cohort','boundary','input_sha256','weights_sha256','scales_sha256',*STAGES,'boundary_residue']
 for d in dataset:
  key=hashlib.sha256(json.dumps([d[f] for f in fields],sort_keys=True).encode()).hexdigest()
  if key in unique:
   aliases.append({'measurement_id':key,'source_branch':d['source_branch'],'source_file':d['source_file'],'row_sha256':d['source_row_sha256']});continue
  d['measurement_id']=key;unique[key]=d
 data=list(unique.values())
 # Related input/weight hashes form transitive components across arithmetic,
 # scaling, geometries, DMA IDs, profiles and R subsets (shared weight hash).
 parent=list(range(len(data)));seen={}
 def find(i):
  while parent[i]!=i:parent[i]=parent[parent[i]];i=parent[i]
  return i
 for i,d in enumerate(data):
  for field in ['input_sha256','weights_sha256']:
   h=d[field]
   if not h:continue
   token=(field,h)
   if token in seen:parent[find(i)]=find(seen[token])
   else:seen[token]=i
 members={}
 for i,d in enumerate(data):members.setdefault(find(i),[]).append(d)
 for group in members.values():
  identity=sorted({d[f] for d in group for f in ['input_sha256','weights_sha256'] if d[f]})
  key=hashlib.sha256('|'.join(identity or sorted(d['measurement_id'] for d in group)).encode()).hexdigest()
  for d in group:d['leakage_group']=key
 for d in data:d['group_known_operands']=bool(d['input_sha256'] and d['weights_sha256'])
 write(ROOT/'unified_measurements.csv',data);write(ROOT/'deduplicated_aliases.csv',aliases);write(ROOT/'exclusions.csv',excluded+audits)
 save(OUT/'dataset.json',data)
 save(ROOT/'dataset_audit.json',{'raw_canonical_rows':len(dataset),'unique_rows':len(data),'deduplicated_rows':len(aliases),'original_v81_rows':sum(d['cohort']=='historical_v81' for d in data),'non_LUMIXED_targets':0,'input_weight_components':len(members),'unknown_operand_controls':sum(not d['calibration_eligible'] for d in data),'boundary_accounting':'total=sum four exclusive PC stages; native setup/residue retained separately','historical_cohort_not_merged_with_frozen':True,'branches_retrieved':list(refs),'numerical_stress_results_preserved':'280 NaNs and cancellation failures remain in rounded-accuracy-publication; no cycle labels in summary; excluded for lack of timing target, not numerical favorability'})
 return data
