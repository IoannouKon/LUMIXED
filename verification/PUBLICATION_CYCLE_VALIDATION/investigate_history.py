from pathlib import Path
import os,json,hashlib,tarfile,csv,re,subprocess
import common as c
ROOT=c.ROOT;LMX=ROOT.parents[1];CY=c.CY;OLD=Path(os.environ['ACCURACY_ROOT'])
sources=json.loads((ROOT/'source_comparison.json').read_text())
comparisons=[]
for setting,suite in [('OFF','Rounded_Pipelined_ID8_Sweep'),('ON','Rounded_Scaled_ID8_Sweep')]:
 with tarfile.open(LMX/'Hardware_Estimation'/suite/'reports.tar.gz') as a:
  prov=json.load(a.extractfile('provenance/provenance.json'))
  for member in a.getnames():
   if not member.endswith('/configuration.json'):continue
   cfg=json.load(a.extractfile(member));b,rf,ys=cfg['B'],cfg['RF'],cfg['YS']
   source_equal=all(sources['current'].get(k)==v for k,v in prov['snapshot_source_sha256'].items())
   comparisons.append(dict(B=b,RF=rf,YS=ys,DMA_ID=cfg['DMA_ID'],scaling=setting,Rmax=cfg['Rin'],Kmax=cfg['Cin'],Nmax=cfg['Cout'],FP_BITS=cfg['FP_BITS'],ROUNDED_ACCUMULATION=cfg['ROUNDED_ACCUMULATION'],GROUP_SCALE_YS=cfg.get('GROUP_SCALE_YS','unused when OFF'),DMA_Bytes=cfg['DMA_Bytes'],W_BUFFS=cfg['W_BUFFS'],source_revision=prov['production_head'],all_source_hashes_identical=source_equal,source_comparison_method='13/13 source hashes' if setting=='ON' else 'normalized synthesis-visible generated RTL, all geometries',core_compatible='PENDING' if setting=='OFF' else 'YES',PPA_boundary='registered wrapper including context',cycle_boundary='unchanged accelerator PC_*; fixed latency6 TileLink; no Rocket',same_memory_environment_as_PPA_wrapper=False,Vivado_run=False))
c.save(ROOT/'cache/ppa_compat_pending.json',comparisons)
# Preserve raw historical provenance locally; public metadata uses logical locations.
with tarfile.open(LMX/'verification/QWEN_RESULTS_UNSCALED/logs/provenance.tar.gz') as a:
 exact=json.load(a.extractfile('provenance.json'))
 (ROOT/'raw/provenance').mkdir(parents=True,exist_ok=True)
 (ROOT/'raw/provenance/exact_run_benchmark.py').write_bytes(a.extractfile('test_sources/run_benchmark.py').read())
 oldsrc={Path(k).name:v for k,v in exact['source_hashes'].items() if '/src/main/scala/' in k}
 history=dict(exact_revision=exact['commit'],rounded_accuracy_source_revision='19e3ea2e19634407d423128f54c3af816a77db9b',standalone_source_revision='13c701bce0dc2e45fd0dba9877b65ab35b2beae8',exact_full_jar_sha256=exact['current_jar_sha256'],controlled_base_jar_sha256=c.sha(c.BASE_JAR),exact_tools=exact['tools'],source_comparison={k:dict(exact=v,rounded=sources['current'].get(k),equal=v==sources['current'].get(k)) for k,v in oldsrc.items()},dependency_identity_across_historical_campaigns='Not established: full generator JARs differ; archived dependency gitlinks/class inventory absent',controlled_dependency_identity='Same original base and generator classes for each exact/rounded pair')
 c.save(ROOT/'historical_build_comparison.json',history)
 # Source/API and host binary hashes: do not infer ELF equality from operand identity.
 baseline={}
 with (LMX/'verification/QWEN_RESULTS_UNSCALED/matmul_stage_cycles.csv').open() as f:
  for row in csv.DictReader(f):baseline[(row['configuration'],row['weight_bits'],row['projection'])]=row
 data=[]
 for p in (OLD/'runs/soc_crosscheck').glob('*/result.json'):
  z=json.loads(p.read_text());m=z['metadata'];cfg=f"B{z['B']}_RF{z['RF']}_YS{z['YS']}_ID8_R4"
  e=baseline[(cfg,str(z['precision']),z['case'])]
  data.append(dict(case=p.parent.name,exact_elf_sha256=e.get('elf_sha256'),rounded_elf_sha256=c.sha(p.parent/'test.riscv'),rounded_compile_command_sha256=c.sha(p.parent/'compile.command.json'),rounded_memory_command_sha256=c.sha(p.parent/'simulation.command.json'),harness_sha256=z['cache_key']['harness'],same_input_hash=m['input_sha256']==e['input_sha256'],same_weight_hash=m['weights_sha256']==e['weights_sha256'],same_reference_hash=m['expected_sha256']==e['expected_sha256']))
 c.save(ROOT/'historical_host_identity.json',data)
 print('HISTORY',history['controlled_base_jar_sha256'],'source changes',sum(not v['equal'] for v in history['source_comparison'].values()),'cases',len(data),flush=True)
# Copy the requested SOTA subset as a source table, retaining its original bytes.
sota=Path(os.environ['SOTA_ROOT'])/'research/STATE_OF_THE_ART/sources/rounded_soc_cycle_subset.csv'
(ROOT/'historical_rocket_cycle_comparison.csv').write_bytes(sota.read_bytes())
# build_control.py is the published path-configurable bootstrap; its original is in the separate raw archive.
print('PROVENANCE PREPARED',flush=True)
