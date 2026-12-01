from pathlib import Path
import os,json,re,subprocess
import common as c
ROOT=c.ROOT;OLD=Path(os.environ['ACCURACY_ROOT'])
source=OLD/'runs/main/B8_RF4_YS4_ID8_unscaled_W8_Q'
exe=ROOT/'build/exact/sim/simulator-chipyard.harness-PublicationExact'
folder=ROOT/'raw/rocket_full_shape_control/exact_W8_Q';folder.mkdir(parents=True,exist_ok=True)
elf=source/'test.riscv'
cmd=list(map(str,[exe,'+permissive','+max-cycles=1000000000',f'+loadmem={elf}','+permissive-off',elf]))
c.run(cmd,folder,folder/'simulation.log')
raw=(folder/'simulation.log').read_bytes();assert b'BENCH_GUARDS PASS' in raw
marker=re.search(rb'BENCH_BINARY (\d+)\n',raw);payload=raw[marker.end():marker.end()+32768];assert payload==(source/'expected.bin').read_bytes()
exact={k.decode():int(v) for k,v in re.findall(rb'(\w+)=(\d+)',re.search(rb'BENCH_CYCLES ([^\n]+)',raw)[1])}
old=OLD/'runs/soc_crosscheck/B8_RF4_YS4_ID8_unscaled_W8_Q'
prior=(old/'verilator.raw.log').read_bytes()
rounded={k.decode():int(v) for k,v in re.findall(rb'(\w+)=(\d+)',re.search(rb'BENCH_CYCLES ([^\n]+)',prior)[1])}
assert c.sha(elf)==c.sha(old/'test.riscv')
result=dict(shape=[4,1024,2048],configuration=[8,4,4,8],scaling='OFF',W=8,k_windows=32,exact=exact,rounded=rounded,delta={k:rounded[k]-v for k,v in exact.items()},elf_sha256=c.sha(elf),rounded_reused=True,same_source_generator_dependencies_and_elf=True)
c.save(ROOT/'rocket_full_shape_control.json',result);print('FULL SHAPE MATCHED CONTROL',result,flush=True)
