package publicationcycles
object ControlParameterAudit extends App {
 def audit(mode:String,a:org.chipsalliance.cde.config.Config,b:org.chipsalliance.cde.config.Config):Unit={
  val x=a.toInstance.apply(LUMIXED_PACKAGE.LUMIXEDParamsKey)
  val y=b.toInstance.apply(LUMIXED_PACKAGE.LUMIXEDParamsKey)
  require(x.copy(ROUNDED_ACCUMULATION=true)==y,"An uncontrolled parameter differs")
  require(!x.ROUNDED_ACCUMULATION && y.ROUNDED_ACCUMULATION)
  println(mode+"\tEXACT\t"+x.productElementNames.zip(x.productIterator).map{case(k,v)=>k+"="+v}.mkString(";"))
  println(mode+"\tROUNDED\t"+y.productElementNames.zip(y.productIterator).map{case(k,v)=>k+"="+v}.mkString(";"))
 }
 audit("OFF",new PublicationExact,new roundedaccuracy.RoundedB8RF4YS4ID8Unscaled)
 audit("ON",new PublicationExactScaled,new roundedaccuracy.RoundedB8RF4YS4ID8Scaled)
}
