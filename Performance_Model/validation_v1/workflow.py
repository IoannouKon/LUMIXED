#!/usr/bin/env python3
"""Fixed-protocol calibration, leakage-purged validation and compact publication.
No simulators or synthesis tools are called by this workflow.
"""
import collections,fcntl,hashlib,importlib.util,itertools,json,math,os,re,statistics,subprocess,sys,time,traceback
from pathlib import Path
import collect as c
ROOT=c.ROOT;REPO=c.REPO;OUT=c.OUT
RIDGE=1e-4
PROTOCOL={'ridge':RIDGE,'locked_component_fraction':0.2,'locked_selection':'lexicographic SHA256 of transitive operand component; first ceil(20%); independent of cycles/errors','cross_validation':'purge every input/weight-related component overlapping test; never share locked groups with development','combined_cv':'test shape x geometry intersection, remove both shape and geometry from training, then purge operands','model_selection':'one fixed global work basis per memory/source cohort; no hyperparameter search, per-workload constants or measured cycle lookup','sharing_calibration':'reduced-lane combined-stage targets never used to fit base memory/selection coefficients; concurrency roof derived from fragment work','acceptance':'structural/data/unit/publication checks; numerical accuracy objectives are not pass thresholds; unfavorable errors and unsupported holdouts retained'}
DONE=[]
def status(s,**kw):c.save(OUT/'status.json',dict(state=s,pid=os.getpid(),updated_utc=time.strftime('%Y-%m-%dT%H:%M:%SZ',time.gmtime()),completed_folds=len(DONE),**kw))
def module(name,path):
 spec=importlib.util.spec_from_file_location(name,path);m=importlib.util.module_from_spec(spec);sys.modules[name]=m;spec.loader.exec_module(m);return m

def params(d):
 return dict(r=d['R'],k=d['K'],n=d['N'],b=d['B'],rf=d['RF'],ys=d['YS'],ids=d['DMA_ID'],w=d['W'],activation=d['activation'],scaled=d['scaled'],group_size=d['group_size'] or None,group_scale_ys=d['group_scale_ys'],rounded_accumulation=d['rounded'],memory_profile=d['profile'],rtl_cohort=d['cohort'])
def work(m,d):
 return m.v1_work(d['R'],d['K'],d['N'],d['B'],d['RF'],d['YS'],d['DMA_ID'],d['W'],d['activation'],d['scaled'],d['group_size'] or 32,d['group_scale_ys'],d['rounded'])
def fit(m,data):
 import numpy as np
 eligible=[d for d in data if d['calibration_eligible']]
 grouped=collections.defaultdict(list)
 for d in eligible:grouped[d['profile']+'|'+d['cohort']].append(d)
 models={}
 for key,group in grouped.items():
  coeff={}
  for stage in ['load_x','load_w_and_select','store_o','boundary_residue']:
   train=[d for d in group if stage!='load_w_and_select' or not(d['scaled'] and d['group_scale_ys']<d['YS'])]
   if not train:continue
   x=np.array([m.v1_feature_vector(stage,work(m,d)) for d in train],dtype=float)
   y=np.array([d[stage]-(work(m,d)['rounded_drain'] if stage=='load_w_and_select' else 0) for d in train],dtype=float)
   if np.all(y==0):coef=np.zeros(x.shape[1])
   else:
    # Equal relative squared-error weights; fixed normalized ridge, no tuning.
    a=x/np.maximum(np.abs(y),1)[:,None];target=y/np.maximum(np.abs(y),1)
    norm=np.sqrt(np.mean(a*a,axis=0));norm[norm<1e-12]=1
    z=a/norm
    coef=np.linalg.solve(z.T@z+RIDGE*len(train)*np.eye(z.shape[1]),z.T@target)/norm
   assert np.all(np.isfinite(coef));coeff[stage]=coef.tolist()
  if len(coeff)==4:models[key]=coeff
 coverage={}
 for d in eligible:
  family=m.v1_family(d['R'],d['K'],d['N'],d['B'],d['RF'],d['YS'],d['DMA_ID'],d['W'],d['activation'],d['scaled'],d['group_scale_ys'],d['group_size'],d['rounded'],d['profile'],d['cohort'])
  key=json.dumps(family);entry=coverage.setdefault(key,{'family':family,'shapes':[]})
  if [d['K'],d['N']] not in entry['shapes']:entry['shapes'].append([d['K'],d['N']])
 return {'schema':'lumixed-v1-global-work-v1','models':models,'coverage':list(coverage.values()),'fit_protocol':PROTOCOL,'training_measurements':len(eligible)}

def prediction(m,d,cal,protocol,fold):
 row=dict(measurement_id=d['measurement_id'],protocol=protocol,fold=str(fold),B=d['B'],RF=d['RF'],YS=d['YS'],DMA_ID=d['DMA_ID'],R=d['R'],K=d['K'],N=d['N'],W=d['W'],activation=d['activation'],scaling=d['scaled'],GROUP_SCALE_YS=d['group_scale_ys'],rounded=d['rounded'],profile=d['profile'],cohort=d['cohort'],measured=d['total'],measured_boundary_total=d['measurement_total'])
 try:
  p=m.predict(**params(d),calibration=cal,allow_extrapolation=True)
  row.update(status='PREDICTED',prediction_status=p['prediction_status'],predicted=p['total_cycles'],predicted_boundary_total=p['boundary_total_cycles'],ape=100*abs(p['total_cycles']/d['total']-1),signed_error_pct=100*(p['total_cycles']/d['total']-1))
  for s in c.STAGES:row['measured_'+s]=d[s];row['predicted_'+s]=p['predicted_stages'][s]
  assert p['total_cycles']==sum(p['predicted_stages'].values())
 except ValueError as e:row.update(status='UNSUPPORTED',reason=str(e))
 return row

def metrics(data):
 ok=[r for r in data if r.get('status')=='PREDICTED'];err=[float(r['ape']) for r in ok]
 def q(a,p):
  if not a:return None
  a=sorted(a);v=(len(a)-1)*p;i=int(v);return a[i]+(a[min(i+1,len(a)-1)]-a[i])*(v-i)
 return dict(n=len(data),predicted=len(ok),unsupported=len(data)-len(ok),coverage_pct=100*len(ok)/max(1,len(data)),MAPE_pct=statistics.mean(err) if err else None,median_APE_pct=statistics.median(err) if err else None,P95_APE_pct=q(err,.95),maximum_APE_pct=max(err) if err else None,signed_bias_pct=statistics.mean(float(r['signed_error_pct']) for r in ok) if ok else None)

def baseline(old,data):
 results=[]
 for d in data:
  if d['cohort']!='historical_v81':continue
  try:
   p=old.predict(d['R'],d['K'],d['N'],d['B'],d['RF'],d['YS'],d['DMA_ID'],d['W'],d['scaled'])
   r=dict(measurement_id=d['measurement_id'],protocol='unchanged_v81_in_sample_historical',fold='embedded_full_240',status='PREDICTED',measured=d['total'],predicted=p['total_cycles'],ape=100*abs(p['total_cycles']/d['total']-1),signed_error_pct=100*(p['total_cycles']/d['total']-1),W=d['W'],cohort=d['cohort'],profile=d['profile'],activation=d['activation'],scaling=d['scaled'])
   results.append(r)
  except Exception as e:results.append(dict(measurement_id=d['measurement_id'],protocol='unchanged_v81_in_sample_historical',status='UNSUPPORTED',reason=str(e)))
 assert len(results)==240
 c.write(ROOT/'old_v81_predictions.csv',results)
 # Reproduce original grouped holdouts using only original-compatible rows.
 hist=[d for d in data if d['cohort']=='historical_v81'];oldcv=[]
 for axis,selector in [('shape',lambda d:(d['K'],d['N'])),('configuration',lambda d:(d['B'],d['RF'],d['YS'],d['DMA_ID'])),('geometry',lambda d:(d['B'],d['RF'],d['YS']))]:
  for hold in sorted(set(selector(d) for d in hist)):
   train=[d for d in hist if selector(d)!=hold];test=[d for d in hist if selector(d)==hold]
   converted=[]
   for d in train:
    dd={**d,'weight_bits':d['W'],'key':old.group_key(d['B'],d['RF'],d['YS'],d['DMA_ID'],d['W'],d['scaled'])}
    dd['features']=old.geometric_features(d['R'],d['K'],d['N'],d['B'],d['RF'],d['YS'],d['DMA_ID'],d['W'],d['scaled']);converted.append(dd)
   cal=old.fit(converted)
   for d in test:
    p=old.predict(d['R'],d['K'],d['N'],d['B'],d['RF'],d['YS'],d['DMA_ID'],d['W'],d['scaled'],calibration=cal,allow_extrapolation=True)
    oldcv.append(dict(measurement_id=d['measurement_id'],protocol='v81_original_conditional_'+axis,fold=str(hold),status='PREDICTED',measured=d['total'],predicted=p['total_cycles'],ape=100*abs(p['total_cycles']/d['total']-1),signed_error_pct=100*(p['total_cycles']/d['total']-1),W=d['W'],note='Original protocol, reused operands across configurations; not strict purged validation'))
 c.write(ROOT/'old_v81_original_cross_validation.csv',oldcv)
 c.save(ROOT/'old_v81_accuracy.json',{'unchanged_embedded':metrics(results),'original_protocols':{name:metrics([r for r in oldcv if r['protocol']==name]) for name in sorted(set(r['protocol'] for r in oldcv))},'limitation':'Historical embedded coefficients already saw all 240 old targets, including later locked components. In-sample comparator only; original CV protocols reported separately. Other profiles and INT8/R1/shared modes are outside v8.1 applicability.'})
 return results

def folds(dev):
 selectors={
  'shape':lambda d:(d['K'],d['N']),
  'configuration':lambda d:(d['B'],d['RF'],d['YS'],d['DMA_ID'],d['group_scale_ys'],d['profile'],d['cohort']),
  'geometry':lambda d:(d['B'],d['RF'],d['YS']),
  'dma_id':lambda d:d['DMA_ID'],
  'group_scale_lanes':lambda d:d['group_scale_ys'] if d['scaled'] else 'unscaled',
  'activation_rows':lambda d:d['R']}
 for axis,selector in selectors.items():
  for hold in sorted(set(selector(d) for d in dev),key=str):
   test=[d for d in dev if selector(d)==hold]
   candidate=[d for d in dev if selector(d)!=hold]
   if axis=='group_scale_lanes' and hold=='unscaled':continue
   yield axis,str(hold),candidate,test
 shapes=sorted(set((d['K'],d['N']) for d in dev));geoms=sorted(set((d['B'],d['RF'],d['YS']) for d in dev))
 for shape in shapes:
  for geom in geoms:
   test=[d for d in dev if (d['K'],d['N'])==shape and (d['B'],d['RF'],d['YS'])==geom]
   if not test:continue
   candidate=[d for d in dev if (d['K'],d['N'])!=shape and (d['B'],d['RF'],d['YS'])!=geom]
   yield 'combined_unseen_shape_geometry',str((shape,geom)),candidate,test

def historical_prediction(old,train,d,protocol,fold):
 row=dict(measurement_id=d['measurement_id'],protocol=protocol,fold=str(fold),B=d['B'],RF=d['RF'],YS=d['YS'],DMA_ID=d['DMA_ID'],R=d['R'],K=d['K'],N=d['N'],W=d['W'],activation=d['activation'],scaling=d['scaled'],GROUP_SCALE_YS=d['group_scale_ys'],rounded=d['rounded'],profile=d['profile'],cohort=d['cohort'],measured=d['total'])
 try:
  converted=[]
  for x in train:
   if x['cohort']!='historical_v81':continue
   dd={**x,'weight_bits':x['W'],'key':old.group_key(x['B'],x['RF'],x['YS'],x['DMA_ID'],x['W'],x['scaled'])}
   dd['features']=old.geometric_features(x['R'],x['K'],x['N'],x['B'],x['RF'],x['YS'],x['DMA_ID'],x['W'],x['scaled']);converted.append(dd)
  if not converted:raise ValueError('No compatible historical training labels after operand purge')
  key=hashlib.sha256('|'.join(sorted(x['measurement_id'] for x in converted)).encode()).hexdigest()
  if not hasattr(old,'_purged_cal'):old._purged_cal={}
  if key not in old._purged_cal:old._purged_cal[key]=old.fit(converted)
  p=old.predict(d['R'],d['K'],d['N'],d['B'],d['RF'],d['YS'],d['DMA_ID'],d['W'],d['scaled'],calibration=old._purged_cal[key],allow_extrapolation=True)
  row.update(status='PREDICTED',predicted=p['total_cycles'],ape=100*abs(p['total_cycles']/d['total']-1),signed_error_pct=100*(p['total_cycles']/d['total']-1))
  for stage in c.STAGES:row['measured_'+stage]=d[stage];row['predicted_'+stage]=p['predicted_stages'][stage]
 except (ValueError,KeyError) as e:row.update(status='UNSUPPORTED',reason=str(e))
 return row

def validate(m,dev,data_fingerprint,old):
 predictions=[];audit=[];historical=[]
 for axis,hold,candidate,test in folds(dev):
  groups={d['leakage_group'] for d in test}
  train=[d for d in candidate if d['leakage_group'] not in groups]
  assert not ({d['leakage_group'] for d in train}&groups)
  tag=hashlib.sha256((data_fingerprint+axis+hold).encode()).hexdigest()
  cache=OUT/'folds'/f'{tag}.json'
  if cache.exists():
   cached=json.loads(cache.read_text());rr=cached['new'];oldrr=cached['old']
  else:
   cal=fit(m,train);rr=[prediction(m,d,cal,'strict_'+axis,hold) for d in test]
   oldrr=[historical_prediction(old,train,d,'v81_strict_'+axis,hold) for d in test if d['cohort']=='historical_v81']
   c.save(cache,{'new':rr,'old':oldrr})
  predictions+=rr;historical+=oldrr
  audit.append(dict(protocol='strict_'+axis,fold=hold,train=len(train),test=len(test),purged=len(candidate)-len(train),overlapping_operand_groups=0,**metrics(rr)))
  DONE.append(tag);status('CROSS_VALIDATING',protocol=axis)
 c.write(ROOT/'cross_validation_predictions.csv',predictions);c.write(ROOT/'fold_audit.csv',audit)
 c.write(ROOT/'old_v81_strict_cross_validation.csv',historical)
 return predictions,historical

def tests(m,old,cal):
 checks=[]
 for act in ['int16','fp16']:
  args=(1,17,7,16,2,4,4,8)
  a=m.compute_cycles(*args,activation=act,memory_profile='uniform');b=old.compute_cycles(*args,activation=act,memory_profile='uniform')
  assert a==b;checks.append('unchanged legacy '+act)
 assert m.dma_finish_time_exact_bits(5*64,1,L=6)==34
 checks.append('finite source credit returns on next edge')
 for b,rf,ys in [(4,4,4),(8,4,4),(8,8,2),(16,4,2),(16,8,1),(32,4,1)]:
  for r in [1,4,5]:
   for w in [2,4,8]:
    p=m.predict(r,33,7,b,rf,ys,8,w,calibration=cal,allow_extrapolation=True)
    assert p['total_cycles']==sum(p['predicted_stages'].values()) and p['total_cycles']>=0
 checks.append('partial windows, row groups, R<YS and new banking geometries')
 f=m.v1_work(4,3072,1024,8,4,4,8,8,'fp32',True,32,1,True)
 assert f['fragments']==96*8*1024 and f['scaler_service']==f['fragments']*4+1024
 g=m.v1_work(4,3072,1024,8,4,4,8,8,'fp32',True,32,4,True)
 assert f['scaler_service']-g['scaler_service']==f['fragments']*3
 checks.append('full-width shared-scaler service work, physical row batching')
 a=m.v1_work(1,33,7,8,4,4,8,8);b=m.v1_work(4,33,7,8,4,4,8,8)
 assert a['generation']==b['generation'] and a['x_beats']<b['x_beats']
 checks.append('active activation rows versus physical generation lanes')
 for kw in [dict(activation='int8',scaled=True),dict(activation='fp16',rounded_accumulation=True),dict(group_scale_ys=5)]:
  try:m.predict(4,32,8,8,4,4,8,8,calibration=cal,allow_extrapolation=True,**kw)
  except ValueError:pass
  else:raise AssertionError('Expected invalid parameter rejection')
 checks.append('unsupported arithmetic and scaler counts rejected')
 c.save(ROOT/'unit_tests.json',{'status':'PASS','checks':checks,'no_hardware_simulation':True})


def summarize(allpred):
 summaries=[]
 for name in sorted(set(r['protocol'] for r in allpred)):
  group=[r for r in allpred if r['protocol']==name];summaries.append(dict(protocol=name,category='all',value='all',**metrics(group)))
  for field in ['W','activation','scaling','B','RF','YS','DMA_ID','GROUP_SCALE_YS','profile','cohort','R']:
   for value in sorted(set(str(r.get(field,'')) for r in group)):
    summaries.append(dict(protocol=name,category=field,value=value,**metrics([r for r in group if str(r.get(field,''))==value])))
 c.write(ROOT/'accuracy_summary.csv',summaries)
 stage=[]
 for protocol in sorted(set(r['protocol'] for r in allpred)):
  group=[r for r in allpred if r['protocol']==protocol and r['status']=='PREDICTED' and 'measured_load_x' in r]
  for s in c.STAGES:
   errs=[100*abs(r['predicted_'+s]-r['measured_'+s])/r['measured_'+s] for r in group if r['measured_'+s]!=0]
   stage.append(dict(protocol=protocol,stage=s,n=len(group),nonzero_stage_n=len(errs),zero_stage_n=len(group)-len(errs),MAPE_pct=statistics.mean(errs) if errs else None,mean_absolute_cycles=statistics.mean(abs(r['predicted_'+s]-r['measured_'+s]) for r in group) if group else None))
 c.write(ROOT/'stage_errors.csv',stage)
 worst=sorted([r for r in allpred if r['status']=='PREDICTED'],key=lambda x:x['ape'],reverse=True)[:50]
 c.write(ROOT/'worst_cases.csv',worst)
 return summaries,worst

def plots(preds):
 import numpy as np
 import matplotlib;matplotlib.use('Agg')
 import matplotlib.pyplot as plt
 plt.rcParams.update({'font.family':'DejaVu Serif','font.size':9,'pdf.fonttype':42,'axes.spines.top':False,'axes.spines.right':False})
 group=[r for r in preds if r['protocol']=='locked_holdout' and r['status']=='PREDICTED']
 if not group:group=[r for r in preds if r['protocol']=='training' and r['status']=='PREDICTED']
 measured=np.array([r['measured'] for r in group]);pred=np.array([r['predicted'] for r in group]);err=np.array([r['ape'] for r in group])
 figures=[]
 fig,ax=plt.subplots(figsize=(4.5,4),layout='constrained');ax.scatter(measured,pred,s=12,alpha=.7);lo=max(1,min(measured.min(),pred.min()));hi=max(measured.max(),pred.max());ax.plot([lo,hi],[lo,hi],'k--',lw=1,label='y=x');ax.set_xscale('log');ax.set_yscale('log');ax.set_xlabel('Measured exclusive controller cycles');ax.set_ylabel('Predicted cycles');ax.legend();figures.append(('predicted_vs_measured',fig))
 fig,ax=plt.subplots(figsize=(5,3),layout='constrained');ax.hist(err,bins=30,color='#2878b5');ax.set_xlabel('Absolute percentage prediction error');ax.set_ylabel('Locked-holdout case count');figures.append(('error_distribution',fig))
 fig,ax=plt.subplots(figsize=(5,3),layout='constrained');ax.plot(np.sort(err),np.arange(1,len(err)+1)/len(err));ax.set_xlabel('Absolute percentage error');ax.set_ylabel('Empirical cumulative fraction');ax.grid(alpha=.2);figures.append(('error_cdf',fig))
 for name,fig in figures:
  for ext in ['svg','pdf','png']:
   path=ROOT/f'figures/{name}.{ext}';path.parent.mkdir(exist_ok=True);fig.savefig(path,dpi=300)
   if ext=='svg':path.write_text('\n'.join(x.rstrip() for x in path.read_text().splitlines())+'\n')
  plt.close(fig)

def dse(m,cal):
 data=[]
 for b,rf,ys,ids,w,scaled in itertools.product([4,8,16,32],[4,8],[1,2,4],[8,16],[2,4,8],[False,True]):
  try:
   p=m.predict(4,3072,1024,b,rf,ys,ids,w,scaled=scaled,rounded_accumulation=True,calibration=cal,allow_extrapolation=True)
   data.append(dict(B=b,RF=rf,YS=ys,DMA_ID=ids,W=w,scaled=scaled,predicted_cycles=p['total_cycles'],status=p['prediction_status'],scope='Estimator exploration, not additional hardware validation'))
  except ValueError as e:data.append(dict(B=b,RF=rf,YS=ys,DMA_ID=ids,W=w,scaled=scaled,status='UNSUPPORTED',reason=str(e)))
 c.write(ROOT/'design_space_examples.csv',data)

def write_report(data,summaries,worst,dev,locked):
 main=[s for s in summaries if s['category']=='all']
 lines=['# Frozen V1 performance-model validation','',
  'This is an architectural cycle estimator with global per-memory/source-cohort calibration, not a cycle-exact simulator. No new Verilator simulations or Vivado runs were executed. Accuracy objectives are aspirations; observed errors and unsupported folds below remain included.','',
  f'Unified measurements: {len(data)}; development: {len(dev)}; locked: {len(locked)}. See dataset_audit.json for original 240 recovery, reused evidence deduplication and omitted numerical-only/KU tables. Only LUMIXED labels are used. Historical source/class provenance is explicitly separate from frozen V1.','',
  '## Validation protocol','',
  'The protocol and feature basis are fixed before executing calibration. Connected components of shared activation OR weight hashes span geometry, precision, arithmetic, profile and row-subset experiments. Locked components are chosen by hash before fitting. All locked targets remain excluded from published coefficients. Each CV fold additionally purges related input components; zero compatible training data is reported as unsupported, not silently dropped or borrowed from another memory/revision cohort. Combined shape/geometry tests use held-out intersections and exclude both dimensions from training. No workload names or measured-cycle lookups enter predictions.','',
  'A conventional marginal geometry/configuration/R/lane holdout can purge nearly all compatible labels because the original sweeps reuse the same input tensors. Coverage is therefore a primary result. Low MAPE on the remaining subset does not establish accuracy on unsupported cases. Reproduced v8.1 historical CV is supplemental and retains its original same-operand protocol; its scores are not interchangeable with strict new CV. Embedded old v8.1 coefficients saw all original 240 targets and are an in-sample baseline.','',
  '| Protocol | Cases | Predicted | Unsupported | MAPE % | Median % | P95 % | Maximum % | Signed bias % |',
  '|---|---:|---:|---:|---:|---:|---:|---:|---:|']
 fmt=lambda x:'unavailable' if x is None else f'{x:.4f}'
 for s in main:lines.append(f"| {s['protocol']} | {s['n']} | {s['predicted']} | {s['unsupported']} | {fmt(s['MAPE_pct'])} | {fmt(s['median_APE_pct'])} | {fmt(s['P95_APE_pct'])} | {fmt(s['maximum_APE_pct'])} | {fmt(s['signed_bias_pct'])} |")
 lines+=['','## Architecture and arithmetic modes','',
  'Product-table capacity is RF*2^(8-W) per bank times eligible integer activation-residency factor. Generation is row-groups*sum(bank span*(2^(W-2)+1)). Counts use physical YS for compute but only active R rows for activation transfers. Scale preload is once per matmul, not once per activation-row group. Packed-read work accounts for source-word and destination-bank word boundaries. Output DMA uses row-ordered 32-bit words.','',
  'The base selection/DMA stage uses a single global work regression per memory+source cohort. Two-buffer reservation/release, ordered source credits and cold/warm memory effects are represented through work/credit/bank features; this is not an exact reproduction of their arbitration. Group engine service is an independent concurrency roof: fragment_vectors*ceil(YS/scalers)+initializations, plus pipeline drain. It is maxed against base selection/memory, never added as fully serial extra work. Reduced-lane labels are withheld from combined-stage fitting, so lane-sharing predictions test the structural service bound. FIFO depths8, <4 issue-credit guard, initialization priority and RR scheduling justify the bound but burstiness and phase interference remain estimator limitations.','',
  'Unscaled rounded accumulation adds a registered final subtotal drain per K window intrinsically. Rocket memory-phase effects can amplify that difference, as established in prior controlled evidence; no claim that exact/rounded total cycles are identical. Full-parallel group-rounded arithmetic retains scheduling boundaries. Pipeline depths are not inferred from achieved clock timing.','',
  'Exclusive total is load_x + generate_brams + load_w_and_select + store_o. Overlapping load_w/select diagnostics are retained as measurements and are not summed or claimed independently predicted. Native reset/configuration/residue is predicted and reported separately as boundary_total_cycles. Rocket mm_magic, deterministic TL1/TL6 and historical/frozen source cohorts have independent fitted coefficients; no cross-profile substitution.','',
  '## Coverage and limitations','',
  'Measured families cover FP32 W2/W4/W8 ID8/16 exact/rounded and deferred group scales where present; shared lanes1/2 measured only B8/RF4/YS4/ID8 rounded. Native INT8/FP32 ternary data covers R1/4 and the new YS1 geometries. Legacy INT16/FP16 event-simulator semantics/API are retained and regression checked, but no compatible timing campaign for those activation types was recovered from the requested sources. New V1 estimates for them require explicit extrapolation; no validation claim. Group-size variations and tails exist mainly in controlled TL6 tests; unknown operand hashes remain diagnostic holdouts, not calibration labels. INT group scaling and non-FP32 rounded arithmetic are rejected. Optional early-release/burst/zero-skip/flexible-banking architectures are outside the calibrated scope.','',
  'Architectural floors are necessary-work approximations rather than a complete bounded-FIFO controller simulator. Warm-cache/interconnect phase and data-dependent special-value paths are not simulated. Latency/bandwidth overrides are explicit extrapolations. Work-count generation errors, if any, appear in per-stage tables rather than being patched with shape constants. No acceptance tolerances or feature selection were tuned after reading results.','',
  'The 280 NaNs and cancellation failures in the original numerical investigation remain archived, unmodified. Numerical-only tables have no performance targets and are audited as such; they are not discarded for being unfavorable. This performance investigation makes no new model arithmetic-accuracy claim.','',
  '## Worst cases','']
 for r in worst[:12]:lines.append(f"- {r['protocol']}: {r['profile']}/{r['cohort']}, B{r['B']}/RF{r['RF']}/YS{r['YS']}/ID{r['DMA_ID']}, R{r['R']} K{r['K']} N{r['N']} W{r['W']}, scale={r['scaling']}, lanes={r['GROUP_SCALE_YS']}: {r['ape']:.3f}% (measured {r['measured']}, predicted {r['predicted']}). Potential contributions are effective DMA/cache phase, buffer timing and bounded FIFO scheduling; aggregate counters do not uniquely identify causality.")
 lines+=['','Reproduction: python3 workflow.py under the prepared environment, or launch.py for fully detached execution. See README.md, PROTOCOL.json, source_branches.json, source_manifest.json, split_manifest.json and fold_audit.csv. Ordinary predictions use only Model.py and Python standard library.']
 (ROOT/'REPORT.md').write_text('\n'.join(lines)+'\n')
 # Explicit objectives with coverage; no threshold-based suppression/publication.
 objectives={}
 for axis,goal in [('shape',3),('configuration',5),('geometry',5)]:
  s=next((x for x in main if x['protocol']=='strict_'+axis),None)
  objectives[axis]={'objective_MAPE_pct':goal,'observed':s,'objective_demonstrated':bool(s and s['unsupported']==0 and s['MAPE_pct'] is not None and s['MAPE_pct']<goal)}
 c.save(ROOT/'accuracy_objectives.json',objectives)


def publish():
 assert not c.git('diff','--name-only','origin/main','--','src/main/scala').decode().strip()
 allowed=['Performance_Model/Model.py','Performance_Model/README.md','Performance_Model/.gitattributes','Performance_Model/validation_v1/']
 changes=c.git('status','--porcelain','--untracked-files=all').decode().splitlines()
 assert all(any(line[3:].replace('"','').startswith(a) for a in allowed) for line in changes),changes
 public=[p for p in ROOT.rglob('*') if p.is_file() and '__pycache__' not in p.parts]
 assert sum(p.stat().st_size for p in public)<20*1024**2
 for p in public:
  if p.suffix not in ['.png','.pdf']:
   txt=p.read_text(errors='replace');assert not re.search(r'-----BEGIN (?:RSA |OPENSSH |EC )?PRIVATE KEY-----|github_pat_[A-Za-z0-9_]{40,}|ghp_[A-Za-z0-9]{30,}',txt),p
 c.save(ROOT/'PUBLICATION_REVIEW.json',{'unit_tests':'PASS','production_RTL_unchanged':True,'compiled_binaries_published':False,'compact_bytes_before_review':sum(p.stat().st_size for p in public),'accuracy_objectives_are_not_acceptance_thresholds':True,'unfavorable_and_unsupported_cases_preserved':True,'only_LUMIXED_targets':True,'new_Verilator_runs':0,'Vivado_runs':0})
 main_before=c.git('ls-remote','--heads','origin','refs/heads/main')
 c.git('add','--',*allowed);c.git('diff','--cached','--check')
 staged=c.git('diff','--cached','--name-only').decode().splitlines();assert staged and all(any(x.startswith(a) for a in allowed) for x in staged)
 c.git('-c','user.name=Kostis Ioannou','-c','user.email=132226067+IoannouKon@users.noreply.github.com','-c','commit.gpgsign=false','commit','-m','research: finalize V1 architectural performance estimator and validation')
 commit=c.git('rev-parse','HEAD').decode().strip()
 c.git('-c','push.followTags=false','push','-u','origin','refs/heads/research/performance-model-v1-finalization:refs/heads/research/performance-model-v1-finalization')
 assert c.git('ls-remote','--heads','origin','refs/heads/research/performance-model-v1-finalization').decode().split()[0]==commit
 assert c.git('ls-remote','--heads','origin','refs/heads/main')==main_before
 assert not c.git('status','--porcelain').decode().strip()
 c.save(OUT/'publication.json',{'commit':commit,'remote_verified':True,'url':'https://github.com/IoannouKon/LUMIXED/tree/research/performance-model-v1-finalization'})
 return commit

def main():
 OUT.mkdir(parents=True,exist_ok=True);lock=(OUT/'workflow.lock').open('a');fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
 if (OUT/'publication.json').exists():return
 assert c.git('branch','--show-current').decode().strip()=='research/performance-model-v1-finalization'
 assert c.git('remote','get-url','origin').decode().strip()=='https://github.com/IoannouKon/LUMIXED.git'
 c.save(ROOT/'PROTOCOL.json',PROTOCOL);status('COLLECTING')
 data=c.collect();old=module('unchanged_v81',OUT/'Model_v81.py')
 status('BASELINE_V81');oldpred=baseline(old,data)
 m=module('v1_estimator',REPO/'Performance_Model/Model.py')
 groups=sorted({d['leakage_group'] for d in data if d['calibration_eligible']},key=lambda x:hashlib.sha256(x.encode()).hexdigest())
 locked_groups=set(groups[:max(1,math.ceil(len(groups)*.2))])
 dev=[d for d in data if d['leakage_group'] not in locked_groups and d['calibration_eligible']]
 locked=[d for d in data if d['leakage_group'] in locked_groups or not d['calibration_eligible']]
 assert not ({d['leakage_group'] for d in dev}&{d['leakage_group'] for d in locked})
 c.save(ROOT/'split_manifest.json',{'protocol':PROTOCOL,'locked_groups':sorted(locked_groups),'development_ids':[d['measurement_id'] for d in dev],'locked_ids':[d['measurement_id'] for d in locked],'unknown_operand_controls':'diagnostic locked controls; independence of unknown operands cannot be established','no_fit_on_locked_targets':True})
 status('CALIBRATING');cal=fit(m,dev)
 c.save(ROOT/'calibration.json',cal)
 fingerprint=hashlib.sha256((json.dumps(data,sort_keys=True)+json.dumps(PROTOCOL,sort_keys=True)+c.sha(ROOT/'collect.py')+c.sha(ROOT/'workflow.py')+hashlib.sha256(re.sub(r'# V1_CALIBRATION_BEGIN\\n.*?\\n# V1_CALIBRATION_END','EMBEDDED', (REPO/'Performance_Model/Model.py').read_text(),flags=re.S).encode()).hexdigest()).encode()).hexdigest()
 cv,oldstrict=validate(m,dev,fingerprint,old)
 # Locked targets are scored only after fixed calibration/CV. Never refit on them.
 status('LOCKED_HOLDOUT');trainpred=[prediction(m,d,cal,'training','development') for d in dev]
 lockpred=[prediction(m,d,cal,'locked_holdout','locked_components') for d in locked]
 full=trainpred+lockpred
 oldlocked=[historical_prediction(old,dev,d,'v81_locked_holdout','locked_components') for d in locked if d['cohort']=='historical_v81']
 c.write(ROOT/'old_v81_locked_holdout.csv',oldlocked)
 c.write(ROOT/'predicted_vs_measured.csv',full)
 summaries,worst=summarize(full+cv+oldstrict+oldlocked)
 oldindex={x['measurement_id']:x for x in oldpred if x['status']=='PREDICTED'}
 comparison=[dict(measurement_id=x['measurement_id'],W=x['W'],new_protocol=x['protocol'],old_APE=oldindex[x['measurement_id']]['ape'],new_APE=x['ape'],improvement_percentage_points=oldindex[x['measurement_id']]['ape']-x['ape'],scope='Identical historical targets; old embedded fit already saw these targets') for x in full if x['status']=='PREDICTED' and x['measurement_id'] in oldindex]
 c.write(ROOT/'old_vs_new_same_targets.csv',comparison)
 status('REGRESSION_TESTS');tests(m,old,cal)
 subprocess.run([sys.executable,str(ROOT/'test_model_v1.py')],check=True)
 text=(REPO/'Performance_Model/Model.py').read_text()
 pattern=r'# V1_CALIBRATION_BEGIN\n.*?\n# V1_CALIBRATION_END'
 replacement='# V1_CALIBRATION_BEGIN\nV1_CALIBRATION = '+repr(cal)+'\n# V1_CALIBRATION_END'
 text,count=re.subn(pattern,lambda _:replacement,text,flags=re.S);assert count==1
 (REPO/'Performance_Model/Model.py').write_text(text)
 embedded=module('embedded_v1_estimator',REPO/'Performance_Model/Model.py')
 # Ordinary prediction must work without the original datasets or calibration JSON.
 for d in dev[:5]:
  assert embedded.predict(**params(d),allow_extrapolation=True)==m.predict(**params(d),calibration=cal,allow_extrapolation=True)
 c.save(ROOT/'source_manifest.json',{'production_revision':'13c701bce0dc2e45fd0dba9877b65ab35b2beae8','unchanged_v81_sha256':c.sha(OUT/'Model_v81.py'),'updated_model_sha256':c.sha(REPO/'Performance_Model/Model.py'),'production_worktree_sha256':{p.name:c.sha(p) for p in (REPO/'src/main/scala').glob('*.scala')},'dataset_sha256':c.sha(ROOT/'unified_measurements.csv'),'protocol':PROTOCOL,'raw_artifact_location':str(OUT),'no_new_simulation_or_synthesis':True})
 status('GENERATING_REPORTS');plots(full);dse(embedded,cal);write_report(data,summaries,worst,dev,locked)
 c.save(ROOT/'completion_validation.json',{'dataset_rows':len(data),'predicted_rows':sum(x['status']=='PREDICTED' for x in full),'unsupported_rows':sum(x['status']=='UNSUPPORTED' for x in full),'strict_fold_rows':len(cv),'unit_tests':'PASS','exclusive_stage_accounting':'PASS','no_input_group_overlap':'PASS','accuracy_objectives':json.loads((ROOT/'accuracy_objectives.json').read_text()),'unfavorable_errors_preserved':True})
 status('PUBLISHING');commit=publish();status('COMPLETE',commit=commit,published=True)

if __name__=='__main__':
 try:main()
 except Exception:
  err=traceback.format_exc();print(err,flush=True);c.save(OUT/'failure.json',{'trace':err});status('FAILED',error='See failure.json and workflow.log; no simulations launched');sys.exit(1)
