"""Read-only PPA reuse audit; does not launch Vivado."""
from common import *
from build import compare,closure,normalized
import csv

def audit():
 old=pathlib.Path('/var/tmp/lumixed-rounded-scaling.3q0lokdm/evidence/cases')
 off=pathlib.Path('/home/kioannou/artifacts/lumixed_pipelined_rounded_id8_sweep_20261126/cases/B8_RF4_YS4_ID8_OFF_ROUNDED_PIPELINED')
 on=pathlib.Path('/var/tmp/lumixed-rounded-scaling.3q0lokdm/rounded_on_ppa_20261127/cases/B8_RF4_YS4_ID8_ON_ROUNDED_FMA')
 refs={'OffExact':old/'off_exact/rtl/off_exact.json','OnExact':old/'on_exact/rtl/on_exact.json'}
 for mode,d in [('OffRounded',off),('OnRounded',on)]:
  refs[mode]=next((d/'rtl').glob('*.json'))
 rows=[]
 for mode,meta in refs.items():
  data=json.loads(meta.read_text());gen=pathlib.Path(data['sources'][0]).parent;new=next((C/'rtl/release'/mode).glob('generated-src/*/gen-collateral'))
  result=compare(gen,new)
  row=dict(mode=mode,compatible_core=result['result']=='PASS',comparison=result,archived_rtl_manifest=str(meta),archived_manifest_sha256=sha(meta),release_top_sha256=sha(new/'LUMIXEDExample.sv'),new_vivado_runs=0)
  if mode.endswith('Rounded'):
   folder='Rounded_Scaled_ID8_Sweep' if mode.startswith('On') else 'Rounded_Pipelined_ID8_Sweep'
   p=E/'reused_ppa/source_metrics'/folder/'results.csv';record=next(r for r in csv.DictReader(p.open()) if r['B']=='8' and r['RF']=='4' and r['YS']=='4' and r['DMA_ID']=='8')
   impl=(on if mode.startswith('On') else off)/'implementation'
   raw=(impl/'status.tsv').read_text().replace('\\t','\t');status=dict(line.split('\t',1) for line in raw.splitlines() if '\t'in line)
   assert status['status']=='ROUTED_TIMING_PASS' and status['part']=='xcu250-figd2104-2-e' and status['period_ns']=='20' and status['blackbox_count']=='0'
   for field in ['worst_setup_slack_ns','worst_hold_slack_ns']:
    assert float(status[field])>=0 and abs(float(status[field])-float(record[field]))<1e-6
   dest=E/'reused_ppa'/mode;dest.mkdir(parents=True,exist_ok=True)
   for name in ['status.tsv','timing_post_route.rpt','route_status.rpt','internal_timing.tsv']:
    shutil.copy2(impl/name,dest/name)
   row.update(routed_ppa_status='REUSED_SETUP_HOLD_PASS',archived_timing_verified=True,archived_status_sha256=sha(impl/'status.tsv'),archived_timing_sha256=sha(impl/'timing_post_route.rpt'))
   row.update(archived_ppa_path=str(p.relative_to(L)),archived_ppa_sha256=sha(p),archived_measurements=record,scope='Matched full-core registered-context post-route U250 / Vivado2023.2 / 50MHz; reuse only on core identity PASS',result='PASS' if row['compatible_core'] else 'BLOCKED')
  else:
   row.update(routed_ppa_status='BLOCKED_NO_MATCHED_POST_ROUTE_ARCHIVE',result='PASS' if row['compatible_core'] else 'BLOCKED',scope='Matched experimental synthesis RTL only; no matched full-core registered-context post-route archive asserted for exact mode. Older bare-core PPA retains its original hold/timing limitations.')
  rows.append(row)
 save(E/'ppa_compatibility.json',rows)
 return rows
if __name__=='__main__':print(json.dumps(audit(),indent=2))
