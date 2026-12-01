package roundedaccuracy
import org.chipsalliance.cde.config.Config
class RoundedB8RF4YS4ID8Scaled extends Config(
 new Config((site,here,up) => {
  case LUMIXED_PACKAGE.LUMIXEDParamsKey => LUMIXED_PACKAGE.LUMIXED_Config.LUMIXED_Config.copy(
   Rin=4,Cin=3072,Cout=3072,banks_per_row=8,table_capacity_factor=4,parallel_rows=4,GROUP_SCALE_YS=4,
   FP_ACTIVATIONS=true,FP_BITS=32,INT_BITS=16,MIN_INT_BITS=8,WBitWidth=8,minWeightBits=2,OutBitWidth=32,
   DMA_Bytes=8,Dma_Ids=8,W_BUFFS=2,ROUNDED_ACCUMULATION=true,
   GROUP_SCALE_ALIGNED=false,GROUP_SCALE_DEFERRED=true,DEBUG=true,
   SKIP_ZERO_WEIGHTS=false,FLEXIBLE_BANK_GROUPING=false,WEIGHT_DMA_BURSTS=false,EARLY_WEIGHT_BUFFER_RELEASE=false)
 }) ++ new chipyard.LUMIXEDRocketConfig)
class RoundedB8RF4YS4ID8Unscaled extends Config(
 new Config((site,here,up) => {
  case LUMIXED_PACKAGE.LUMIXEDParamsKey => LUMIXED_PACKAGE.LUMIXED_Config.LUMIXED_Config.copy(
   Rin=4,Cin=3072,Cout=3072,banks_per_row=8,table_capacity_factor=4,parallel_rows=4,GROUP_SCALE_YS=4,
   FP_ACTIVATIONS=true,FP_BITS=32,INT_BITS=16,MIN_INT_BITS=8,WBitWidth=8,minWeightBits=2,OutBitWidth=32,
   DMA_Bytes=8,Dma_Ids=8,W_BUFFS=2,ROUNDED_ACCUMULATION=true,
   GROUP_SCALE_ALIGNED=false,GROUP_SCALE_DEFERRED=false,DEBUG=true,
   SKIP_ZERO_WEIGHTS=false,FLEXIBLE_BANK_GROUPING=false,WEIGHT_DMA_BURSTS=false,EARLY_WEIGHT_BUFFER_RELEASE=false)
 }) ++ new chipyard.LUMIXEDRocketConfig)
class RoundedB8RF8YS2ID8Scaled extends Config(
 new Config((site,here,up) => {
  case LUMIXED_PACKAGE.LUMIXEDParamsKey => LUMIXED_PACKAGE.LUMIXED_Config.LUMIXED_Config.copy(
   Rin=4,Cin=3072,Cout=3072,banks_per_row=8,table_capacity_factor=8,parallel_rows=2,GROUP_SCALE_YS=2,
   FP_ACTIVATIONS=true,FP_BITS=32,INT_BITS=16,MIN_INT_BITS=8,WBitWidth=8,minWeightBits=2,OutBitWidth=32,
   DMA_Bytes=8,Dma_Ids=8,W_BUFFS=2,ROUNDED_ACCUMULATION=true,
   GROUP_SCALE_ALIGNED=false,GROUP_SCALE_DEFERRED=true,DEBUG=true,
   SKIP_ZERO_WEIGHTS=false,FLEXIBLE_BANK_GROUPING=false,WEIGHT_DMA_BURSTS=false,EARLY_WEIGHT_BUFFER_RELEASE=false)
 }) ++ new chipyard.LUMIXEDRocketConfig)
class RoundedB8RF8YS2ID8Unscaled extends Config(
 new Config((site,here,up) => {
  case LUMIXED_PACKAGE.LUMIXEDParamsKey => LUMIXED_PACKAGE.LUMIXED_Config.LUMIXED_Config.copy(
   Rin=4,Cin=3072,Cout=3072,banks_per_row=8,table_capacity_factor=8,parallel_rows=2,GROUP_SCALE_YS=2,
   FP_ACTIVATIONS=true,FP_BITS=32,INT_BITS=16,MIN_INT_BITS=8,WBitWidth=8,minWeightBits=2,OutBitWidth=32,
   DMA_Bytes=8,Dma_Ids=8,W_BUFFS=2,ROUNDED_ACCUMULATION=true,
   GROUP_SCALE_ALIGNED=false,GROUP_SCALE_DEFERRED=false,DEBUG=true,
   SKIP_ZERO_WEIGHTS=false,FLEXIBLE_BANK_GROUPING=false,WEIGHT_DMA_BURSTS=false,EARLY_WEIGHT_BUFFER_RELEASE=false)
 }) ++ new chipyard.LUMIXEDRocketConfig)
class RoundedB4RF4YS4ID8Scaled extends Config(
 new Config((site,here,up) => {
  case LUMIXED_PACKAGE.LUMIXEDParamsKey => LUMIXED_PACKAGE.LUMIXED_Config.LUMIXED_Config.copy(
   Rin=4,Cin=3072,Cout=3072,banks_per_row=4,table_capacity_factor=4,parallel_rows=4,GROUP_SCALE_YS=4,
   FP_ACTIVATIONS=true,FP_BITS=32,INT_BITS=16,MIN_INT_BITS=8,WBitWidth=8,minWeightBits=2,OutBitWidth=32,
   DMA_Bytes=8,Dma_Ids=8,W_BUFFS=2,ROUNDED_ACCUMULATION=true,
   GROUP_SCALE_ALIGNED=false,GROUP_SCALE_DEFERRED=true,DEBUG=true,
   SKIP_ZERO_WEIGHTS=false,FLEXIBLE_BANK_GROUPING=false,WEIGHT_DMA_BURSTS=false,EARLY_WEIGHT_BUFFER_RELEASE=false)
 }) ++ new chipyard.LUMIXEDRocketConfig)
class RoundedB4RF4YS4ID8Unscaled extends Config(
 new Config((site,here,up) => {
  case LUMIXED_PACKAGE.LUMIXEDParamsKey => LUMIXED_PACKAGE.LUMIXED_Config.LUMIXED_Config.copy(
   Rin=4,Cin=3072,Cout=3072,banks_per_row=4,table_capacity_factor=4,parallel_rows=4,GROUP_SCALE_YS=4,
   FP_ACTIVATIONS=true,FP_BITS=32,INT_BITS=16,MIN_INT_BITS=8,WBitWidth=8,minWeightBits=2,OutBitWidth=32,
   DMA_Bytes=8,Dma_Ids=8,W_BUFFS=2,ROUNDED_ACCUMULATION=true,
   GROUP_SCALE_ALIGNED=false,GROUP_SCALE_DEFERRED=false,DEBUG=true,
   SKIP_ZERO_WEIGHTS=false,FLEXIBLE_BANK_GROUPING=false,WEIGHT_DMA_BURSTS=false,EARLY_WEIGHT_BUFFER_RELEASE=false)
 }) ++ new chipyard.LUMIXEDRocketConfig)
class RoundedB16RF4YS2ID8Scaled extends Config(
 new Config((site,here,up) => {
  case LUMIXED_PACKAGE.LUMIXEDParamsKey => LUMIXED_PACKAGE.LUMIXED_Config.LUMIXED_Config.copy(
   Rin=4,Cin=3072,Cout=3072,banks_per_row=16,table_capacity_factor=4,parallel_rows=2,GROUP_SCALE_YS=2,
   FP_ACTIVATIONS=true,FP_BITS=32,INT_BITS=16,MIN_INT_BITS=8,WBitWidth=8,minWeightBits=2,OutBitWidth=32,
   DMA_Bytes=8,Dma_Ids=8,W_BUFFS=2,ROUNDED_ACCUMULATION=true,
   GROUP_SCALE_ALIGNED=false,GROUP_SCALE_DEFERRED=true,DEBUG=true,
   SKIP_ZERO_WEIGHTS=false,FLEXIBLE_BANK_GROUPING=false,WEIGHT_DMA_BURSTS=false,EARLY_WEIGHT_BUFFER_RELEASE=false)
 }) ++ new chipyard.LUMIXEDRocketConfig)
class RoundedB16RF4YS2ID8Unscaled extends Config(
 new Config((site,here,up) => {
  case LUMIXED_PACKAGE.LUMIXEDParamsKey => LUMIXED_PACKAGE.LUMIXED_Config.LUMIXED_Config.copy(
   Rin=4,Cin=3072,Cout=3072,banks_per_row=16,table_capacity_factor=4,parallel_rows=2,GROUP_SCALE_YS=2,
   FP_ACTIVATIONS=true,FP_BITS=32,INT_BITS=16,MIN_INT_BITS=8,WBitWidth=8,minWeightBits=2,OutBitWidth=32,
   DMA_Bytes=8,Dma_Ids=8,W_BUFFS=2,ROUNDED_ACCUMULATION=true,
   GROUP_SCALE_ALIGNED=false,GROUP_SCALE_DEFERRED=false,DEBUG=true,
   SKIP_ZERO_WEIGHTS=false,FLEXIBLE_BANK_GROUPING=false,WEIGHT_DMA_BURSTS=false,EARLY_WEIGHT_BUFFER_RELEASE=false)
 }) ++ new chipyard.LUMIXEDRocketConfig)
