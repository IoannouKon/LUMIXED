from pathlib import Path
import os,json,shutil,csv,zipfile,sys
repo=Path(__file__).resolve().parents[2]
ROOT=repo/'verification/ID16_PUBLICATION_EVALUATION';ROOT.mkdir(parents=True,exist_ok=True)
BASE=Path(os.environ['ID8_ROOT'])
OLD=Path(os.environ['ACCURACY_ROOT'])
for name in ['common.py','retirement.cpp']:
 shutil.copy2(BASE/name,ROOT/name)
if (ROOT/'dma_observation.cpp').exists():
 (ROOT/'retirement.cpp').write_bytes((OLD/'retirement.cpp').read_bytes()+b'\n'+(ROOT/'dma_observation.cpp').read_bytes())
(ROOT/'.gitignore').write_text('build/\ncache/\nraw/\n__pycache__/\n')
(ROOT/'.gitattributes').write_text('* -text\n')
sys.path.insert(0,str(ROOT));import common as c
frozen=next((OLD/'build').glob('classpath*/generator.jar'))
source=json.loads((BASE/'source_comparison.json').read_text())['current']
assert all(c.sha(repo/'src/main/scala'/name)==digest for name,digest in source.items())
c.save(ROOT/'source_provenance.json',dict(frozen_publication_commit='37476491457ee409fb7570ccdb93e7064c2d088b',production_source_hashes=source,frozen_generator_sha256=c.sha(frozen),baseline_dependencies=json.loads((BASE/'DEPENDENCIES.json').read_text()),only_hardware_parameter_change='Dma_Ids: 8 -> 16'))
configs=ROOT/'configurations';configs.mkdir(exist_ok=True)
text='package roundedaccuracy\nimport org.chipsalliance.cde.config.Config\n'
audit=''
for b,rf,ys in [(8,4,4),(8,8,2)]:
 for mode in ['Scaled','Unscaled']:
  old=f'roundedaccuracy.RoundedB{b}RF{rf}YS{ys}ID8{mode}';new=f'ID16B{b}RF{rf}YS{ys}{mode}'
  text+=f'class {new} extends Config(new Config((site,here,up) => {{ case LUMIXED_PACKAGE.LUMIXEDParamsKey => up(LUMIXED_PACKAGE.LUMIXEDParamsKey).copy(Dma_Ids=16) }}) ++ new {old})\n'
  audit+=f'audit("{b}/{rf}/{ys}/{mode}",new {old},new {new})\n'
text+='''object ParameterAudit extends App {
 def audit(label:String,a:Config,b:Config):Unit={
  val x=a.toInstance.apply(LUMIXED_PACKAGE.LUMIXEDParamsKey)
  val y=b.toInstance.apply(LUMIXED_PACKAGE.LUMIXEDParamsKey)
  require(x.Dma_Ids==8 && y.Dma_Ids==16 && x.copy(Dma_Ids=16)==y,"Uncontrolled parameter difference")
  for((id,p)<-Seq((8,x),(16,y)))println(label+"\\t"+id+"\\t"+p.productElementNames.zip(p.productIterator).map{case(k,v)=>k+"="+v}.mkString(";"))
 }
'''+audit+'}\n'
scala=configs/'ID16Configs.scala';scala.write_text(text)
classes=ROOT/'cache/configuration'/('classes_'+c.sha(scala)[:12]);c.compile_scala([scala],classes,frozen)
jar=ROOT/'cache/configuration/generator.jar';shutil.copy2(frozen,jar)
with zipfile.ZipFile(jar,'a',compression=zipfile.ZIP_DEFLATED) as z:
 for f in classes.rglob('*.class'):z.write(f,str(f.relative_to(classes)))
c.run(['java','-cp',jar,'roundedaccuracy.ParameterAudit'],ROOT,ROOT/'cache/parameter_audit.log')
params=[]
for line in (ROOT/'cache/parameter_audit.log').read_text().splitlines():
 if '\t' not in line:continue
 label,ids,body=line.split('\t');values={}
 for token in body.split(';'):
  k,v=token.split('=');values[k]=(v=='true') if v in ['true','false'] else int(v)
 params.append(dict(configuration=label,DMA_ID=int(ids),parameters=values))
assert len(params)==8
c.save(ROOT/'configuration_manifest.json',dict(only_parameter_change='Dma_Ids',configurations=params,base_generator_sha256=c.sha(frozen),id16_generator_sha256=c.sha(jar),scala_source_sha256=c.sha(scala)))
for name in ['rounded_publication_cycles.csv','weighted_projection_cycles.csv']:
 folder=ROOT/'baselines';folder.mkdir(exist_ok=True)
 with (BASE/name).open() as f:rows=[r for r in csv.DictReader(f) if (int(r['B']),int(r['RF']),int(r['YS'])) in [(8,4,4),(8,8,2)]]
 with (folder/name).open('w') as f:w=csv.DictWriter(f,fieldnames=list(rows[0]),lineterminator='\n');w.writeheader();w.writerows(rows)
print('ID16 SOURCE AND PARAMETER AUDIT PASS: only Dma_Ids changes',flush=True)
