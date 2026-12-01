package roundedaccuracy
import org.chipsalliance.cde.config.Config
class ID16B8RF4YS4Scaled extends Config(new Config((site,here,up) => { case LUMIXED_PACKAGE.LUMIXEDParamsKey => up(LUMIXED_PACKAGE.LUMIXEDParamsKey).copy(Dma_Ids=16) }) ++ new roundedaccuracy.RoundedB8RF4YS4ID8Scaled)
class ID16B8RF4YS4Unscaled extends Config(new Config((site,here,up) => { case LUMIXED_PACKAGE.LUMIXEDParamsKey => up(LUMIXED_PACKAGE.LUMIXEDParamsKey).copy(Dma_Ids=16) }) ++ new roundedaccuracy.RoundedB8RF4YS4ID8Unscaled)
class ID16B8RF8YS2Scaled extends Config(new Config((site,here,up) => { case LUMIXED_PACKAGE.LUMIXEDParamsKey => up(LUMIXED_PACKAGE.LUMIXEDParamsKey).copy(Dma_Ids=16) }) ++ new roundedaccuracy.RoundedB8RF8YS2ID8Scaled)
class ID16B8RF8YS2Unscaled extends Config(new Config((site,here,up) => { case LUMIXED_PACKAGE.LUMIXEDParamsKey => up(LUMIXED_PACKAGE.LUMIXEDParamsKey).copy(Dma_Ids=16) }) ++ new roundedaccuracy.RoundedB8RF8YS2ID8Unscaled)
object ParameterAudit extends App {
 def audit(label:String,a:Config,b:Config):Unit={
  val x=a.toInstance.apply(LUMIXED_PACKAGE.LUMIXEDParamsKey)
  val y=b.toInstance.apply(LUMIXED_PACKAGE.LUMIXEDParamsKey)
  require(x.Dma_Ids==8 && y.Dma_Ids==16 && x.copy(Dma_Ids=16)==y,"Uncontrolled parameter difference")
  for((id,p)<-Seq((8,x),(16,y)))println(label+"\t"+id+"\t"+p.productElementNames.zip(p.productIterator).map{case(k,v)=>k+"="+v}.mkString(";"))
 }
audit("8/4/4/Scaled",new roundedaccuracy.RoundedB8RF4YS4ID8Scaled,new ID16B8RF4YS4Scaled)
audit("8/4/4/Unscaled",new roundedaccuracy.RoundedB8RF4YS4ID8Unscaled,new ID16B8RF4YS4Unscaled)
audit("8/8/2/Scaled",new roundedaccuracy.RoundedB8RF8YS2ID8Scaled,new ID16B8RF8YS2Scaled)
audit("8/8/2/Unscaled",new roundedaccuracy.RoundedB8RF8YS2ID8Unscaled,new ID16B8RF8YS2Unscaled)
}
