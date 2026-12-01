from pathlib import Path
import os,json,subprocess
import common as c
ROOT=c.ROOT
one=ROOT/'cache/exact_generator/generator.jar'
two=ROOT/'cache/exact_scaled_scaled_generator/generator.jar'
assert one.exists() and two.exists()
source=ROOT/'configurations/ControlParameterAudit.scala'
source.write_text('''package publicationcycles
object ControlParameterAudit extends App {
 def audit(mode:String,a:org.chipsalliance.cde.config.Config,b:org.chipsalliance.cde.config.Config):Unit={
  val x=a.toInstance.apply(LUMIXED_PACKAGE.LUMIXEDParamsKey)
  val y=b.toInstance.apply(LUMIXED_PACKAGE.LUMIXEDParamsKey)
  require(x.copy(ROUNDED_ACCUMULATION=true)==y,"An uncontrolled parameter differs")
  require(!x.ROUNDED_ACCUMULATION && y.ROUNDED_ACCUMULATION)
  println(mode+"\\tEXACT\\t"+x.productElementNames.zip(x.productIterator).map{case(k,v)=>k+"="+v}.mkString(";"))
  println(mode+"\\tROUNDED\\t"+y.productElementNames.zip(y.productIterator).map{case(k,v)=>k+"="+v}.mkString(";"))
 }
 audit("OFF",new PublicationExact,new roundedaccuracy.RoundedB8RF4YS4ID8Unscaled)
 audit("ON",new PublicationExactScaled,new roundedaccuracy.RoundedB8RF4YS4ID8Scaled)
}
''')
out=ROOT/'cache/parameter_audit';classes=out/'classes'
c.compile_scala([source],classes,classpath=f'{one}:{two}')
cp=f'{classes}:{one}:{two}'
cmd=['java','-cp',cp,'publicationcycles.ControlParameterAudit']
c.run(cmd,out,out/'run.log')
rows=[]
for line in (out/'run.log').read_text().splitlines():
 if not(line.startswith('OFF\t') or line.startswith('ON\t')):continue
 mode,arithmetic,params=line.split('\t');values={}
 for token in params.split(';'):
  k,v=token.split('=');values[k]=(v=='true') if v in ['true','false'] else int(v)
 rows.append(dict(scaling=mode,arithmetic=arithmetic,parameters=values))
assert len(rows)==4
c.save(ROOT/'controlled_parameter_manifest.json',dict(only_parameter_difference='ROUNDED_ACCUMULATION',pairs=rows))
print('STRICT PARAMETER AUDIT PASS: only ROUNDED_ACCUMULATION differs in OFF and ON pairs',flush=True)
