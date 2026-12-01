#!/usr/bin/env python3
"""Prepare ID16 standalone RTL and matched registered contexts. Never runs Vivado."""
from pathlib import Path
import json,tarfile,shutil,re,difflib,os
import common as c
ROOT=c.ROOT;REPO=ROOT.parents[1]
def main():
 results=[]
 for b,rf,ys in [(8,4,4),(8,8,2)]:
  for mode in ['unscaled','scaled']:
   label=f'B{b}_RF{rf}_YS{ys}_ID16_{mode}'
   suite='Rounded_Scaled_ID8_Sweep' if mode=='scaled' else 'Rounded_Pipelined_ID8_Sweep'
   suffix='ON_ROUNDED_FMA' if mode=='scaled' else 'OFF_ROUNDED_PIPELINED'
   archive=REPO/'Hardware_Estimation'/suite/'reports.tar.gz'
   member=f'B{b}_RF{rf}_YS{ys}_ID8_{suffix}/RegisteredContext.scala'
   with tarfile.open(archive) as a:
    original=a.extractfile(member).read().decode()
    text=original
    replacements=[
     ('"auto_tl_out_a_bits_source" -> Output(UInt(3.W))','"auto_tl_out_a_bits_source" -> Output(UInt(4.W))'),
     ('"auto_tl_out_d_bits_source" -> Input(UInt(3.W))','"auto_tl_out_d_bits_source" -> Input(UInt(4.W))'),
     ('val source=UInt(3.W)','val source=UInt(4.W)'),
     ('val dSource=Reg(UInt(3.W))','val dSource=Reg(UInt(4.W))'),
     ('val inflight=RegInit(0.U(8.W))','val inflight=RegInit(0.U(16.W))'),
     ('1.U(8.W)<<u("auto_tl_out_a_bits_source")','1.U(16.W)<<u("auto_tl_out_a_bits_source")'),
     ('1.U(8.W)<<dSource','1.U(16.W)<<dSource')]
    for old,new in replacements:
     assert text.count(old)==1,(label,old)
     text=text.replace(old,new)
    # Preserve the ID8 context's request FIFO depth and backing memory.
    assert 'Reg(Vec(8,new Request))' in text
    folder=ROOT/'ppa'/label;folder.mkdir(parents=True,exist_ok=True)
    scala=folder/'RegisteredContext.scala';scala.write_text(text)
    (folder/'source_id_width_changes.diff').write_text(''.join(difflib.unified_diff(original.splitlines(True),text.splitlines(True),fromfile='archived ID8 context',tofile='prepared ID16 context')))
    flow=folder/'flow';flow.mkdir(exist_ok=True)
    for name in ['core_synthesis.tcl','vivado_ppa_ooc.tcl','ooc_clock_integration.tcl','retention.tcl']:
     (flow/name).write_bytes(a.extractfile('provenance/flow/'+name).read())
    for name in ['console.command.json','synth_console.command.json']:
     key=f'B{b}_RF{rf}_YS{ys}_ID8_{suffix}/implementation/{name}'
     try:(folder/f'baseline_{name}').write_bytes(a.extractfile(key).read())
     except KeyError:pass
   local=ROOT/'raw/ppa'/label;core=local/'core';wrapper=local/'wrapper'
   core.mkdir(parents=True,exist_ok=True);wrapper.mkdir(exist_ok=True)
   gen=next((ROOT/f'build/B{b}_RF{rf}_YS{ys}_{mode}/sim/generated-src').glob('*/gen-collateral'))
   files=list(gen.glob('*.sv'))+list(gen.glob('*.v'));modules={}
   for f in files:
    for name in re.findall(r'(?m)^module\s+(\w+)',f.read_text()):modules[name]=f
   pending=['LUMIXEDExample'];used=set()
   while pending:
    f=modules[pending.pop()]
    if f in used:continue
    used.add(f);pending+=list(set(re.findall(r'\b[A-Za-z_]\w*\b',f.read_text())).intersection(modules)-{n for n,p in modules.items() if p in used})
   for f in used:shutil.copy2(f,core/f.name)
   classes=ROOT/'cache/ppa_classes'/label
   jar=ROOT/'cache/configuration/generator.jar'
   c.compile_scala([scala],classes,jar)
   c.run(['java','-cp',f'{classes}:{jar}','EmitContext',wrapper],ROOT,local/'elaboration.log')
   rtl=sorted(core.glob('*'))+sorted(wrapper.glob('*.sv'))+sorted(wrapper.glob('*.v'))
   names={}
   for f in rtl:
    for name in re.findall(r'(?m)^module\s+(\w+)',f.read_text()):
     assert name not in names,(label,name);names[name]=f
   assert 'RegisteredContext' in names and 'LUMIXEDExample' in names
   core_text=names['LUMIXEDExample'].read_text()
   assert re.search(r'output\s+\[3:0\]\s+auto_tl_out_a_bits_source',core_text)
   assert re.search(r'input\s+\[3:0\]\s+auto_tl_out_d_bits_source',core_text)
   (local/'sources.txt').write_text(''.join(str(f)+'\n' for f in rtl));(local/'incdirs.txt').write_text(str(core)+'\n'+str(wrapper)+'\n')
   c.run(['verilator','--lint-only','--assert','-Wno-fatal','--top-module','RegisteredContext',*rtl],ROOT,local/'lint.log')
   c.save(folder/'rtl_manifest.json',dict(configuration=label,part='xcu250-figd2104-2-e',clock_period_ns=20,
    source_archive_sha256=c.sha(archive),original_wrapper_member=member,adapted_wrapper_sha256=c.sha(scala),
    source_id_bits=4,inflight_tracking_bits=16,unchanged_context_request_fifo_depth=8,
    Vivado_executed=False,standalone_top='LUMIXEDExample',context_top='RegisteredContext',modules=len(names),
    files=[dict(path=str(f.relative_to(ROOT)),bytes=f.stat().st_size,sha256=c.sha(f)) for f in rtl]))
   results.append(dict(configuration=label,part='xcu250-figd2104-2-e',clock_period_ns=20,modules=len(names),lint_pass=True,Vivado_executed=False))
   print('VIVADO INPUTS PREPARED',label,len(names),'modules; no Vivado executed',flush=True)
 c.save(ROOT/'ppa/readiness.json',results)
 (ROOT/'ppa/README.md').write_text("""# Prepared ID16 Vivado inputs

No Vivado command was executed. Four actual Rocket-elaborated accelerator cores and matching registered contexts are preserved under raw/ppa in the separate local evidence archive. Public rtl_manifest.json files retain every source hash.

Run prepare_vivado.py after the four Rocket builds to reproduce those inputs. The archived ID8 context is adapted only for four-bit source IDs and 16-bit in-flight tracking; its eight-entry request FIFO, registered memory service and backing SRAM are preserved. Source diffs are included. The production accelerator is unmodified.

Use xcu250-figd2104-2-e, a 20-ns clock, identical synthesis/implementation settings and the archived flow templates. baseline_*command.json records the original ID8 CLI argument order; remap paths to a NEW ID16 output directory. First synthesize LUMIXEDExample from raw/ppa/<case>/core; then elaborate/link RegisteredContext with the exported core netlist using the same archived registered-context procedure. The full sources.txt also supports a separately identified integrated experiment, but that is not interchangeable with the archived OOC/link baseline.

Do not reuse ID8 utilization, timing or power numbers as ID16 measurements. Compare LUT/FF/DSP/BRAM/URAM, retained hierarchy, setup/hold slack, critical-path endpoints and logic/routing delay under the same device, clock and resource boundary. ID16 changes DMA storage/source-width hardware and may affect timing. Cycle reductions alone do not establish FPGA throughput or energy improvement.
""")
if __name__=='__main__':main()
