package releasevalidation
import org.chipsalliance.cde.config.Config
object Parameters {
 def config(round: Boolean, scale: Boolean) = new Config((site,here,up)=>{
 case LUMIXED_PACKAGE.LUMIXEDParamsKey => LUMIXED_PACKAGE.LUMIXED_Config.LUMIXED_Config.copy(
 Rin=4,Cin=3072,Cout=3072,FP_ACTIVATIONS=true,FP_BITS=32,INT_BITS=16,MIN_INT_BITS=8,WBitWidth=8,minWeightBits=2,OutBitWidth=32,
 banks_per_row=8,table_capacity_factor=4,parallel_rows=4,GROUP_SCALE_YS=4,Dma_Ids=8,DMA_Bytes=8,W_BUFFS=2,
 ROUNDED_ACCUMULATION=round,GROUP_SCALE_ALIGNED=false,GROUP_SCALE_DEFERRED=scale,DEBUG=true,
 SKIP_ZERO_WEIGHTS=false,FLEXIBLE_BANK_GROUPING=false,WEIGHT_DMA_BURSTS=false,EARLY_WEIGHT_BUFFER_RELEASE=false)
 })
}
class OffExact extends Config(Parameters.config(false,false) ++ new chipyard.LUMIXEDRocketConfig)
class OffRounded extends Config(Parameters.config(true,false) ++ new chipyard.LUMIXEDRocketConfig)
class OnExact extends Config(Parameters.config(false,true) ++ new chipyard.LUMIXEDRocketConfig)
class OnRounded extends Config(Parameters.config(true,true) ++ new chipyard.LUMIXEDRocketConfig)
object EmitSignExtractor extends App {
 _root_.circt.stage.ChiselStage.emitSystemVerilogFile(new LUMIXED_PACKAGE.ChunkSignExtender(args(0).toInt,args(1).toInt),Array("--target-dir",args(2)),Array("--disable-all-randomization"))
}
