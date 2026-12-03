#!/usr/bin/env python3
from common import *
from ppa_audit import audit
import csv,tarfile,gzip,platform

def main():
 results=json.loads((E/'gemm_results.json').read_text());assert len(results)==12 and all(r['result']=='PASS' and r['bit_mismatches']==0 for r in results)
 for scaling in ['Off','On']:
  for bits in [8,4,2]:
   a=next(x for x in results if x['mode']==scaling+'Exact' and x['W']==bits)
   b=next(x for x in results if x['mode']==scaling+'Rounded' and x['W']==bits)
   assert a['input_hashes']==b['input_hashes'],'Exact/rounded logical inputs differ'
 provenance=json.loads(pathlib.Path('/var/tmp/lumixed-gemmini-mixed-20261202/cache/toolchain/generator_complete.json').read_text())
 assert provenance['sha256']==sha(C/'toolchain/publication-generator.jar')
 audited={}
 for name,digest in provenance['source_hashes'].items():
  if '/generators/LUMIXED/src/main/scala/' in name:
   filename=name.rsplit('/',1)[1];blob=subprocess.check_output(['git','show',FROZEN+':src/main/scala/'+filename],cwd=L)
   assert hashlib.sha256(blob).hexdigest()==digest,(filename,digest);audited[filename]=digest
 assert len(audited)==13
 save(E/'base_classpath_source_provenance.json',dict(generator_sha256=provenance['sha256'],audited_frozen_source_hashes=audited,base=FROZEN))

 eq=json.loads((E/'supported_rtl_equivalence.json').read_text());assert len(eq)==4 and all(v['result']=='PASS' for v in eq.values())
 ppa=audit()
 # Same production RTL except the explicit unsupported-configuration guard.
 changed=subprocess.check_output(['git','diff','--name-only','--','src/main/scala'],cwd=L,text=True).splitlines();assert changed==['src/main/scala/SignExtractor.scala'],changed
 sys.path.insert(0,'/var/tmp/lumixed-gemmini-mixed-20261202/lumixed/verification/GEMMINI_MIXED_PRECISION_EVALUATION')
 import importlib.util
 p=pathlib.Path('/var/tmp/lumixed-gemmini-mixed-20261202/lumixed/verification/GEMMINI_MIXED_PRECISION_EVALUATION/common.py');spec=importlib.util.spec_from_file_location('preservation_only',p);m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)
 assert m.snapshot()==json.loads((R/'original-preservation.json').read_text())
 compact=E/'logs';compact.mkdir(exist_ok=True)
 for p in (R/'raw').glob('probe_*/*.log'):shutil.copy2(p,compact/(p.parent.name+'.log'))
 for mode in eq:
  shutil.copy2(R/'raw'/mode/'verilator.log',compact/(mode+'.log'))
  for p in (R/'raw'/mode).glob('W*/replay.log'):shutil.copy2(p,compact/(mode+'_'+p.parent.name+'_replay.log'))
 for p in (C/'sim').glob('*/build.log'):
  with p.open('rb') as f,gzip.open(compact/(p.parent.name+'_build.log.gz'),'wb') as out:shutil.copyfileobj(f,out)
 # Compact test vectors and observed retirements; no simulators, ELFs, jars or DCPs.
 with tarfile.open(E/'small_gemm_evidence.tar.gz','w:gz') as out:
  for mode in eq:
   for p in sorted((R/'raw'/mode).rglob('*')):
    if p.is_file():out.add(p,arcname=str(p.relative_to(R/'raw')))
 keys=['mode','W','G','R','K','N','result','elements','bit_mismatches','exact_math_bit_matches','cycles','guards','reset_count','consecutive_without_reset','backpressure','output_sha256']
 with (E/'gemm_results.csv').open('w',newline='') as f:
  w=csv.DictWriter(f,fieldnames=keys);w.writeheader();w.writerows({k:r.get(k) for k in keys} for r in results)
 commands={str(p.relative_to(R)):json.loads(p.read_text()) for p in R.rglob('*.command.json') if '/lumixed/' not in str(p)};save(E/'commands.json',commands)
 source={str(p.relative_to(L)):sha(p) for p in (L/'src/main/scala').glob('*.scala')};save(E/'source_manifest.json',dict(base=FROZEN,release_branch='release/v1-validation',production_sources=source,original_sign_extractor_sha256=sha(C/'original/SignExtractor.scala')))
 dep={p.name:sha(p) for p in (C/'toolchain').glob('*.jar')};dep.update(exact_reference=sha(L/'software/tests/src/prepare_test_vectors.py'),rounded_replay=sha(E/'replay.cpp'),probe_firtool_162=sha(C/'xdg/llvm-firtool/1.62.1/bin/firtool'),verilator=sha(T/'bin/verilator'),firtool_175=sha(pathlib.Path('/home/kioannou/.local/opt/firtool-1.75.0/bin/firtool')))
 save(E/'dependency_manifest.json',dict(sha256=dep,compiler='Scala2.13.16/Chisel6.7.0/Java20.0.2',verilator=subprocess.check_output([T/'bin/verilator','--version'],text=True).strip(),full_core_firtool='1.75.0; generated through Chipyard make verilog',probe_firtool='Chisel-resolved1.62.1; expected undriven error and explicit require both executed',runtime='native accelerator RTL incl DMA, deterministic ordered 64-bit TL responder with A/response backpressure; no Rocket CPU, no performance comparison implied',dependency_source='Read-only copied verified classpath from completed Gemmini campaign; all instantiated LUMIXED classes compiled from frozen audited production source'))
 configurations=[]
 for mode in eq:
  configurations.append(dict(mode=mode,B=8,RF=4,YS=4,ID=8,FP_BITS=32,MIN_INT_BITS=8,minWeightBits=2,capacities=[4,3072,3072],ROUNDED_ACCUMULATION='Rounded'in mode,GROUP_SCALE_DEFERRED=mode.startswith('On'),GROUP_SCALE_ALIGNED=False,GROUP_SCALE_YS=4,precisions=[8,4,2],DMA_Bytes=8,W_BUFFS=2,DEBUG=True,other_optional_flags=False))
 save(E/'configurations.json',configurations)
 validation=dict(result='PASS',base=FROZEN,expected_gemms=12,passed_gemms=12,verified_output_elements=sum(r['elements'] for r in results),bit_mismatches=0,original_sign_issue_reproduced=True,unsupported_configuration_explicitly_rejected=True,supported_RTL_unchanged=True,source_files_changed=changed,original_dirty_checkout_preserved=True,new_vivado_runs=0,ppa_archive_compatible=sum(r['compatible_core'] for r in ppa),matched_routed_ppa_points=sum(r['compatible_core'] and 'archived_measurements'in r for r in ppa),matched_synthesis_only_points=sum(r['compatible_core'] and 'archived_measurements'not in r for r in ppa),numerical_contract='Exact RNE final reference; rounded observed-order RNE replay with independently reconstructed incoming subtotals/scales',limitations=['Small accelerator-only validation, not a new Rocket/publication benchmark campaign','Rounded outputs need not equal exact real-sum outputs; observed retirement association remains part of the numeric contract','Finite scales only; no new packed INT2/INT4 activation support','PPA scope and original archived setup/hold limitations are retained; synthesis-only evidence is not routed timing evidence'])
 save(E/'validation.json',validation)
 lines=['# LUMIXED V1 release validation','','Base: `'+FROZEN+'`. Branch: `release/v1-validation`. No tag, merge, or research campaign.','','The only production edit is an elaboration `require` in `SignExtractor.scala` rejecting XBitWidth=16 with MIN_INT_BITS=2. The original implementation fails with an undriven `io_out`; the release fails earlier with an explicit unsupported-activation message. Signed W2 weights, including −2, remain supported and tested.','','## Executed checks','','- Original issue reproduced and new explicit rejection verified (both expected nonzero exits).','- 12/12 fresh Verilator GEMMs PASS; 180/180 FP32 output elements match their intended references; assertions enabled and guards intact.','- Four elaborations: exact/rounded × OFF/deferred ON. Each simulator executes W8→W4→W2 with a single initial reset, so two consecutive precision changes are tested without resetting.','- Every GEMM: R=3, K=2081, N=5, B8/RF4/YS4/ID8; partial rows/columns, signed minima/maxima including −2, zero and mixed signs, multi-window operation and backpressure. Scaled W8/W4/W2 use G32/G64/G128 respectively.','- All four complete supported RTL closures match fresh pre-change elaborations after stripping only comments, source-location diagnostics and whitespace. No supported hardware change and no new Vivado routes.','','Exact cases use arbitrary-precision sums, exact FP16 scaling when enabled, and a single final FP32 RNE. Rounded cases independently reconstruct every incoming subtotal/scale multiset and replay the actually observed retirement order using RNE FP32 addition (OFF) or true FP32 FMA (ON). Replay also checks initialization and final SRAM output. Rounded-to-exact differences are diagnostic, not failures. This small validation does not establish inference quality or broaden special-value guarantees.','','| Mode | W | G | Cycles (test harness) | Reference mismatches | Matches to exact math / 15 |','|---|---:|---:|---:|---:|---:|']
 for r in results:lines.append(f'| {r["mode"]} | {r["W"]} | {r["G"]} | {r["cycles"]} | {r["bit_mismatches"]} | {r["exact_math_bit_matches"]} |')
 lines+=['','## PPA reuse and limitations','','New routing is unnecessary because the release guard does not change any supported RTL. The archived full-core registered-context rounded designs are audited separately below. Exact modes retain their existing synthesis/historical PPA scope; this release does not promote older bare-core hold failures into a 50-MHz closure claim.','', '| Mode | Archived core match | Evidence scope |','|---|---|---|']
 for r in ppa:lines.append(f'| {r["mode"]} | {r["result"]} | {r["scope"]} |')
 for r in ppa:
  if 'archived_measurements'in r:
   q=r['archived_measurements'];lines+=['',f'{r["mode"]}: archived setup slack {q["worst_setup_slack_ns"]} ns, hold slack {q["worst_hold_slack_ns"]} ns at 50 MHz; setup-derived estimate {q["estimated_fmax_mhz"]} MHz. Vectorless dynamic/total power {q["dynamic_w"]}/{q["total_w"]} W. These are reused measurements, not new implementation runs.']
 lines+=['','## Reproduction','','Run from this isolated checkout:','','```bash','bash verification/V1_RELEASE_VALIDATION/run.sh','python verification/V1_RELEASE_VALIDATION/finalize.py','```','','The scripts default to `/var/tmp/lumixed-v1-release-20261203`; set `LUMIXED_RELEASE_ROOT` for a relocated prepared workspace. Use the recorded conda Python and classpath/tool hashes. `run.sh` uses that Python automatically. The documented command was executed on this host. The private Chipyard source copy is read-only during generation; all output is under the private cache. Compact original logs, replay summaries, vectors, traces, commands and hashes are included; compiled simulators/jars and larger generated RTL remain local.','','`software/QWEN_VERIFY/run_qwen_verify.py` still references obsolete `Linear-sw.c` (for example lines 285/536). It and old staged Chipyard/pre-refactor QWEN runners remain historical evidence. They are not the release-validation command. Existing research branches and archives are unchanged. The production arithmetic contract and its published retirement-order/overflow/rounding limitations are preserved.','','No V1 tag is created. No research branch is merged.']
 (E/'README.md').write_text('\n'.join(lines)+'\n');print(json.dumps(validation,indent=2))
if __name__=='__main__':main()
