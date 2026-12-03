import sys
sys.dont_write_bytecode=True
from common import *
from build import build,status
from execute import execute
from units import run
os.sched_setaffinity(0,{6,18});os.nice(10)
try:
 gate=E/'initial_smoke_G44_W2_ID8.json'
 while not gate.exists():
  # Explicit dependency on the initial private smoke worker, not a simulator poll.
  if not pathlib.Path('/proc/1103716').exists():raise RuntimeError('Initial W2 smoke stopped without passing')
  time.sleep(5)
 configs=json.loads((E/'configuration_manifest.json').read_text())
 c=next(c for c in configs if c['configuration']=='G44_W2_ID8');gen=next((CACHE/'build'/c['configuration']).glob('generated-src/*/gen-collateral'));run(c,gen)
 c=next(c for c in configs if c['configuration']=='G44_W4_ID8');sim=build(c)
 for name,k,n in [('fp32_precision',1,16),('partial_tail',33,7),('multi_k_chunk',257,65)]:
  row=execute(c,sim,name,k,n,0,True);assert row['result']=='PASS',row
 gen=next((CACHE/'build'/c['configuration']).glob('generated-src/*/gen-collateral'));run(c,gen)
 save(E/'initial_gate.json',dict(result='PASS',low_bit_configs=['G44_W2_ID8','G44_W4_ID8'],scalar_and_bank_units=True,smoke_cases=6));status('INITIAL_GATES_PASS')
except Exception as ex:
 save(E/'initial_gate_failure.json',dict(error=str(ex),traceback=__import__('traceback').format_exc()));status('INITIAL_GATE_FAILED',error=str(ex));raise
