#!/usr/bin/env python3
"""Frozen publication configuration: change GROUP_SCALE_YS only."""
from pathlib import Path
import os,json,shutil,csv,zipfile,sys,subprocess
ROOT=Path(__file__).resolve().parent;REPO=ROOT.parents[1]
BASE=Path(os.environ['ID8_ROOT']);OLD=Path(os.environ['ACCURACY_ROOT'])
if not (ROOT/'common.py').exists():shutil.copy2(BASE/'common.py',ROOT/'common.py')
sys.path.insert(0,str(ROOT));import common as c
(ROOT/'.gitignore').write_text('build/\ncache/\nraw/\n__pycache__/\n')
(ROOT/'.gitattributes').write_text('* -text\n')
frozen=next((OLD/'build').glob('classpath*/generator.jar'))
deps=json.loads((BASE/'DEPENDENCIES.json').read_text())
assert subprocess.check_output(['git','rev-parse','HEAD'],cwd=BASE.parents[1],text=True).strip()=='37476491457ee409fb7570ccdb93e7064c2d088b'
assert c.sha(frozen)==deps['frozen_generator_jar_sha256'] and c.sha(c.TAPEOUT)==deps['tapeout_jar_sha256']
source=json.loads((BASE/'source_comparison.json').read_text())['current']
assert all(c.sha(REPO/'src/main/scala'/k)==v for k,v in source.items())
tools={}
for key,exe in [('verilator',c.TOOLS/'bin/verilator'),('firtool',c.FIRTOOL),('host_cxx',c.TOOLS/'bin/x86_64-conda-linux-gnu-c++')]:
 version=subprocess.check_output([str(exe),'--version'],text=True,stderr=subprocess.STDOUT).splitlines()[0]
 digest=c.sha(exe.resolve());assert version==deps['tools'][key]['version'] and digest==deps['tools'][key]['executable_sha256']
 tools[key]=dict(version=version,sha256=digest)
assert {p.name:c.sha(p) for p in c.compiler_jars()}==deps['scala_jars']
text='''package roundedaccuracy
import org.chipsalliance.cde.config.Config
class GroupLane1 extends Config(new Config((site,here,up) => {case LUMIXED_PACKAGE.LUMIXEDParamsKey => up(LUMIXED_PACKAGE.LUMIXEDParamsKey).copy(GROUP_SCALE_YS=1)}) ++ new RoundedB8RF4YS4ID8Scaled)
class GroupLane2 extends Config(new Config((site,here,up) => {case LUMIXED_PACKAGE.LUMIXEDParamsKey => up(LUMIXED_PACKAGE.LUMIXEDParamsKey).copy(GROUP_SCALE_YS=2)}) ++ new RoundedB8RF4YS4ID8Scaled)
object GroupLaneAudit extends App {
 val base=(new RoundedB8RF4YS4ID8Scaled).toInstance.apply(LUMIXED_PACKAGE.LUMIXEDParamsKey)
 val variants=Seq((1,(new GroupLane1).toInstance.apply(LUMIXED_PACKAGE.LUMIXEDParamsKey)),(2,(new GroupLane2).toInstance.apply(LUMIXED_PACKAGE.LUMIXEDParamsKey)),(4,base))
 for((n,p)<-variants){
  require(base.copy(GROUP_SCALE_YS=n)==p,"Uncontrolled parameter difference")
  println(n+"\\t"+p.productElementNames.zip(p.productIterator).map{case(k,v)=>k+"="+v}.mkString(";"))
 }
}
'''
cfg=ROOT/'configurations';cfg.mkdir(exist_ok=True);scala=cfg/'GroupLaneConfigs.scala';scala.write_text(text)
jar=ROOT/'cache/configuration/generator.jar';done=ROOT/'configuration_manifest.json'
valid=done.exists() and jar.exists() and json.loads(done.read_text()).get('scala_sha256')==c.sha(scala) and json.loads(done.read_text()).get('generator_sha256')==c.sha(jar)
if not valid:
 classes=ROOT/'cache/configuration'/('classes_'+c.sha(scala)[:12]);c.compile_scala([scala],classes,frozen)
 shutil.copy2(frozen,jar)
 with zipfile.ZipFile(jar,'a',compression=zipfile.ZIP_DEFLATED) as z:
  for f in classes.rglob('*.class'):z.write(f,str(f.relative_to(classes)))
 c.run(['java','-cp',jar,'roundedaccuracy.GroupLaneAudit'],ROOT,ROOT/'cache/parameter_audit.log')
 params=[]
 for line in (ROOT/'cache/parameter_audit.log').read_text().splitlines():
  if '\t' not in line:continue
  lanes,body=line.split('\t');values={}
  for token in body.split(';'):
   k,v=token.split('=');values[k]=(v=='true') if v in ['true','false'] else int(v)
  params.append(dict(GROUP_SCALE_YS=int(lanes),parameters=values))
 assert len(params)==3
 c.save(done,dict(only_parameter_change='GROUP_SCALE_YS',configurations=params,scala_sha256=c.sha(scala),generator_sha256=c.sha(jar),frozen_generator_sha256=c.sha(frozen)))
baseline=ROOT/'baselines';baseline.mkdir(exist_ok=True)
with (BASE/'rounded_publication_cycles.csv').open() as f:
 rows=[r for r in csv.DictReader(f) if (r['B'],r['RF'],r['YS'],r['scaling'])==('8','4','4','ON')]
assert len(rows)==15
with (baseline/'lane4_projection_cycles.csv').open('w') as f:
 w=csv.DictWriter(f,fieldnames=list(rows[0]),lineterminator='\n');w.writeheader();w.writerows(rows)
c.save(ROOT/'source_provenance.json',dict(frozen_publication_commit='37476491457ee409fb7570ccdb93e7064c2d088b',production_source_hashes=source,frozen_generator_sha256=c.sha(frozen),tapeout_sha256=c.sha(c.TAPEOUT),tools=tools,baseline_csv_sha256=c.sha(BASE/'rounded_publication_cycles.csv'),original_replay_sha256=c.sha(OLD/'cache/replay')))
print('Configuration/dependency audit PASS: only GROUP_SCALE_YS changes',flush=True)
