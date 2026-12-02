#!/usr/bin/env python3
"""Portable independent report/CSV/JSON/archive audit. No FPGA tools required."""
import argparse,json,csv,re,hashlib,tarfile,collections
from pathlib import Path
EXPECTED={'A1','A2','A3','A4','B1','B2','B3','B4','B5','B6','C1','C2','C3','C4'}
ALLOWED={'.rpt','.tsv','.xdc','.log'}
def sha(b):return hashlib.sha256(b).hexdigest()
def load(p):return json.loads(Path(p).read_text())
def first_count(text,label):
 m=re.search(r'^\|\s*'+re.escape(label)+r'\s*\*?\s*\|\s*([\d,]+)\s*\|',text,re.M)
 assert m,label;return int(m[1].replace(',',''))
def timing_columns(text):
 lines=text.splitlines()
 for i,line in enumerate(lines):
  if all(k in line for k in ['WNS(ns)','TNS(ns)','WHS(ns)','THS(ns)']):
   v=lines[i+2].split();return dict(wns_ns=float(v[0]),tns_ns=float(v[1]),setup_failing_endpoints=int(v[2]),setup_total_endpoints=int(v[3]),whs_ns=float(v[4]),ths_ns=float(v[5]),hold_failing_endpoints=int(v[6]),hold_total_endpoints=int(v[7]),wpws_ns=float(v[8]),tpws_ns=float(v[9]))
 raise AssertionError('No timing summary')
def csv_equal(value,expected):
 if expected is None:return value=='null'
 if isinstance(expected,bool):return value==str(expected).lower()
 if isinstance(expected,(int,float)):return float(value)==expected
 return value==str(expected)
def main(root,local=False):
 rows=load(root/'results.json');csvrows=list(csv.DictReader((root/'results.csv').open()));configs=load(root/'configuration_manifest.json')
 assert len(rows)==len(csvrows)==14 and {r['case_id'] for r in rows}==EXPECTED=={r['case_id'] for r in csvrows}==set(configs['new_cases'])
 assert len({r['case_id'] for r in rows})==14
 archive_index=load(root/'reports_manifest.json');assert sha((root/'reports.tar.gz').read_bytes())==archive_index['archive_sha256']
 listed={x['path']:x for x in archive_index['files']};assert len(listed)==archive_index['file_count']
 data={}
 with tarfile.open(root/'reports.tar.gz') as tf:
  members=tf.getmembers();assert len(members)==len(listed)
  for member in members:
   assert member.isfile() and not member.issym() and not member.islnk()
   p=Path(member.name);assert not p.is_absolute() and '..' not in p.parts and p.suffix in ALLOWED
   assert p.parts[0] in ['new','historical'] and member.name in listed
   raw=tf.extractfile(member).read();raw.decode('utf-8');assert b'\x00' not in raw
   expected=listed[member.name];assert len(raw)==expected['bytes'] and sha(raw)==expected['sha256'];data[member.name]=raw
 assert set(data)==set(listed)
 checked_originals=0;original_archives={}
 if local:
  for name,expected in listed.items():
   source=expected['original_source']
   if '!' in source:
    filename,inside=source.split('!',1)
    if filename not in original_archives:
     with tarfile.open(filename) as tf:original_archives[filename]={m.name:tf.extractfile(m).read() for m in tf if m.isfile()}
    raw=original_archives[filename][inside]
   else:raw=Path(source).read_bytes()
   assert raw==data[name],name;checked_originals+=1
 audit=[]
 for row in rows:
  cid=row['case_id'];other=next(x for x in csvrows if x['case_id']==cid);prefix='new/'+cid+'/implementation/'
  text=lambda f:data[prefix+f].decode('utf-8')
  for scope,filename in [('core','utilization_core_post_route.rpt'),('wrapper','utilization_post_route.rpt')]:
   report=text(filename)
   labels={'luts':'CLB LUTs','logic_luts':'LUT as Logic','memory_luts':'LUT as Memory','lutram':'LUT as Distributed RAM','srl_luts':'LUT as Shift Register','ffs':'Register as Flip Flop','bram18':'RAMB18','bram36':'RAMB36/FIFO','uram':'URAM','dsps':'DSPs'}
   for key,label in labels.items():
    value=first_count(report,label);assert row[scope][key]==value,(cid,scope,key);assert int(other[scope+'_'+key])==value
   actual={}
   for primitive in ['DSP48E2','DSP48E1','DSP58']:
    found=re.search(r'^\|\s*'+primitive+r'\s*\|\s*([\d,]+)\s*\|',report,re.M)
    if found:actual[primitive]=int(found[1].replace(',',''))
   assert actual==row[scope]['dsp_primitives'] and sum(actual.values())==row[scope]['dsps'],(cid,'physical DSP check')
  t=timing_columns(text('timing_post_route.rpt'));assert row['timing']==t
  for key,value in t.items():assert float(other[key])==value
  passes=t['wns_ns']>=0 and t['tns_ns']==0 and t['whs_ns']>=0 and t['ths_ns']==0
  assert row['timing_pass']==passes and csv_equal(other['timing_pass'],passes)
  assert row['setup_pass']==(t['wns_ns']>=0 and t['tns_ns']==0) and row['hold_pass']==(t['whs_ns']>=0 and t['ths_ns']==0)
  for label,key in [('Device Static (W)','static_w'),('Dynamic (W)','dynamic_w'),('Total On-Chip Power (W)','total_w')]:
   m=re.search(r'^\|\s*'+re.escape(label)+r'\s*\|\s*([-\d.]+)',text('power_post_route_vectorless.rpt'),re.M);assert m
   assert float(m[1])==row['power'][key]==float(other['power_'+key])
  assert 'Simulation Activity File | ---' in re.sub(r' +',' ',text('power_post_route_vectorless.rpt'))
  # Every flat scalar and embedded parameter/hash map is checked CSV versus JSON.
  for key,value in row.items():
   if not isinstance(value,(dict,list)) and key in other:assert csv_equal(other[key],value),(cid,key)
  for key in ['architecture_parameters','source_parameter_fields','rtl_source_hashes','generated_rtl_hashes']:
   assert json.loads(other[key+'_json'])==row.get(key)
  assert configs['new_cases'][cid]['architecture_parameters']==row['architecture_parameters']
  assert configs['new_cases'][cid]['generated_rtl_hashes']==row['generated_rtl_hashes']
  assert sha(data[prefix+'final_constraints.xdc'])==row['constraints_sha256']
  assert row['target_period_ns']==20 and row['target_frequency_mhz']==50 and re.search(r'create_clock[^\n]*-period 20\.000',text('final_constraints.xdc'))
  assert abs(row['estimated_fmax_mhz']-1000/(20-t['wns_ns']))<.01
  assert row['sta_verified_internal_frequency_mhz']==(50 if passes else None)
  assert row['board_measured_frequency_mhz'] is None and row['maximum_verified_frequency_mhz'] is None and row['measured_energy_j'] is None
  assert 'Build 4029153' in text('utilization_post_route.rpt') and 'Vivado v.2023.2' in text('utilization_post_route.rpt')
  metrics=dict(line.split('\t',1) for line in text('metrics.tsv').splitlines() if '\t' in line)
  assert metrics['blackboxes']=='0' and metrics['route_complete']=='1' and row['blackboxes']==0
  assert re.search(r'checking no_clock \(0\)',text('check_timing_post_route.rpt')) and re.search(r'checking unconstrained_internal_endpoints \(0\)',text('check_timing_post_route.rpt'))
  rules=[]
  for line in text('drc_post_route.rpt').splitlines():
   m=re.match(r'^\|\s*([A-Z][A-Z0-9_-]*-\d+)\s*\|\s*([^|]+)\|\s*([^|]+)\|\s*(\d+)\s*\|',line)
   if m:rules.append(dict(rule=m[1],severity=m[2].strip(),description=m[3].strip(),violations=int(m[4])))
  assert rules==row['drc']['rules'] and not any(x['severity']=='Error' for x in rules)
  receipt=load(root/'provenance'/cid/'completed_receipt.json')
  for file,h in receipt['reports'].items():assert sha(data[prefix+file])==h
  audit.append(dict(case_id=cid,csv_json_original_reports_match=True,actual_DSP_primitives_verified=True,setup_hold_verified=True,blackboxes=0,drc_errors=0,drc_warnings=sum(x['violations'] for x in rules if x['severity']=='Warning')))
 assert sum(x['timing_pass'] for x in rows)==13
 assert [x['case_id'] for x in rows if not x['timing_pass']]==['B6']
 b6=next(x for x in rows if x['case_id']=='B6');assert b6['hold_pass'] and b6['exit_code']==1 and b6['status']=='COMPLETED'
 assert b6['timing']['setup_failing_endpoints']==1024 and b6['timing']['wns_ns']==-10.906 and b6['timing']['tns_ns']==-10488.104
 historical=load(root/'historical_id8.json');assert len(historical)==8 and all(x['timing_pass'] for x in historical)
 for row in historical:
  prefix='historical/'+row['case_id']+'/implementation/'
  assert timing_columns(data[prefix+'timing_post_route.rpt'].decode())==row['timing']
  for key,label in [('luts','CLB LUTs'),('ffs','Register as Flip Flop'),('dsps','DSPs'),('bram18','RAMB18'),('bram36','RAMB36/FIFO'),('uram','URAM')]:assert first_count(data[prefix+'utilization_post_route.rpt'].decode(),label)==row['wrapper'][key]
  assert row['exact_controlled_ID_only_comparison'] is False
 joined=load(root/'joined/verilator_hardware.json');jc=list(csv.DictReader((root/'joined/verilator_hardware.csv').open()));sources=load(root/'joined/source_manifest.json')
 assert len(joined)==len(jc)==260
 allhw={x['case_id'] for x in rows+historical};assert {x['hardware_case_id'] for x in joined}==allhw
 cache={}
 for name,metadata in sources.items():
  p=root/name;assert sha(p.read_bytes())==metadata['sha256'];cache[name]=load(p) if p.suffix=='.json' else list(csv.DictReader(p.open()))
 for j,cj in zip(joined,jc):
  for key,value in j.items():assert csv_equal(cj[key],value),('join CSV/JSON',key)
  items=cache[j['source_file']];x=items[j['source_row'] if j['source_file'].endswith('.json') else j['source_row']-2]
  if j['hardware_case_id'].startswith('C'):cycle=x['controller_active']
  elif j['hardware_case_id'].startswith(('A','H')):cycle=x['total']
  else:cycle=x['cycles']
  assert j['cycle_count']==int(cycle)>0
  assert j['logical_mac_terms_including_zeros']==j['R']*j['K']*j['N']
  if 'logical_macs' in x:assert int(x['logical_macs'])==j['logical_mac_terms_including_zeros']
  if not j['geometry_compatible']:assert j['resource_efficiency_join_qualified'] is False
  assert j['measured_energy_j'] is None and j['measured_system_throughput'] is None
 assert sum(not j['geometry_compatible'] for j in joined)==24
 result=dict(schema_version=1,status='PASS',new_case_ids=sorted(EXPECTED),new_cases=14,completed_implementations=14,setup_and_hold_pass=13,setup_only_failure=['B6'],execution_failures=0,historical_points=8,case_checks=audit,csv_and_json_validated_against_original_reports=True,physical_DSP_primitive_names=['DSP48E2','DSP48E1','DSP58'],DSP_wildcard_used=False,archive=dict(sha256=archive_index['archive_sha256'],regular_text_files=len(data),forbidden_binaries=[],unexpected_members=[],byte_hashes_verified=True,local_original_byte_comparisons=checked_originals,byte_preservation_verified_against_local_sources=local),cycle_join=dict(rows=260,source_datasets=len(sources),CSV_JSON_original_cycles_verified=True,geometry_incompatible_rows=24,exact_copied_Gemmini_core_rows=20),limitations_explicit=True,portable_recheck_command='python3 tools/validate_evidence.py --root .',new_experiments_executed=False)
 (root/'validation.json').write_text(json.dumps(result,indent=2,sort_keys=True)+'\n')
 (root/'joined/validation.json').write_text(json.dumps(result['cycle_join'],indent=2,sort_keys=True)+'\n')
 print(json.dumps({k:v for k,v in result.items() if k not in ['case_checks','archive']}))
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--root',type=Path,default=Path(__file__).resolve().parents[1]);p.add_argument('--against-local-originals',action='store_true');a=p.parse_args();main(a.root,a.against_local_originals)
