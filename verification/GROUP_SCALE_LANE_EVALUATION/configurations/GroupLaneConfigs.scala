package roundedaccuracy
import org.chipsalliance.cde.config.Config
class GroupLane1 extends Config(new Config((site,here,up) => {case LUMIXED_PACKAGE.LUMIXEDParamsKey => up(LUMIXED_PACKAGE.LUMIXEDParamsKey).copy(GROUP_SCALE_YS=1)}) ++ new RoundedB8RF4YS4ID8Scaled)
class GroupLane2 extends Config(new Config((site,here,up) => {case LUMIXED_PACKAGE.LUMIXEDParamsKey => up(LUMIXED_PACKAGE.LUMIXEDParamsKey).copy(GROUP_SCALE_YS=2)}) ++ new RoundedB8RF4YS4ID8Scaled)
object GroupLaneAudit extends App {
 val base=(new RoundedB8RF4YS4ID8Scaled).toInstance.apply(LUMIXED_PACKAGE.LUMIXEDParamsKey)
 val variants=Seq((1,(new GroupLane1).toInstance.apply(LUMIXED_PACKAGE.LUMIXEDParamsKey)),(2,(new GroupLane2).toInstance.apply(LUMIXED_PACKAGE.LUMIXEDParamsKey)),(4,base))
 for((n,p)<-variants){
  require(base.copy(GROUP_SCALE_YS=n)==p,"Uncontrolled parameter difference")
  println(n+"\t"+p.productElementNames.zip(p.productIterator).map{case(k,v)=>k+"="+v}.mkString(";"))
 }
}
