package chipyard
import org.chipsalliance.cde.config.Config
import freechips.rocketchip.diplomacy.LazyModule
object PublicationGemminiParameters {
  val p4_8 = gemmini.GemminiFPConfigs.editedBaseline4FP32Config.copy(max_in_flight_mem_reqs = 8)
  require(p4_8.GEMMINI_EDITED && p4_8.dataflow == gemmini.Dataflow.WS)
  require(!p4_8.acc_read_small_width && !p4_8.has_dw_convs)
  require(p4_8.mvin_scale_args.isEmpty && p4_8.mvin_scale_acc_args.isEmpty && p4_8.acc_scale_args.isEmpty)
  require(p4_8.dma_buswidth == 64 && p4_8.dma_maxbytes == 64 && p4_8.max_in_flight_mem_reqs == 8)
  val p4_16 = gemmini.GemminiFPConfigs.editedBaseline4FP32Config.copy(max_in_flight_mem_reqs = 16)
  require(p4_16.GEMMINI_EDITED && p4_16.dataflow == gemmini.Dataflow.WS)
  require(!p4_16.acc_read_small_width && !p4_16.has_dw_convs)
  require(p4_16.mvin_scale_args.isEmpty && p4_16.mvin_scale_acc_args.isEmpty && p4_16.acc_scale_args.isEmpty)
  require(p4_16.dma_buswidth == 64 && p4_16.dma_maxbytes == 64 && p4_16.max_in_flight_mem_reqs == 16)
  val p8_8 = gemmini.GemminiFPConfigs.editedBaseline8FP32Config.copy(max_in_flight_mem_reqs = 8)
  require(p8_8.GEMMINI_EDITED && p8_8.dataflow == gemmini.Dataflow.WS)
  require(!p8_8.acc_read_small_width && !p8_8.has_dw_convs)
  require(p8_8.mvin_scale_args.isEmpty && p8_8.mvin_scale_acc_args.isEmpty && p8_8.acc_scale_args.isEmpty)
  require(p8_8.dma_buswidth == 64 && p8_8.dma_maxbytes == 64 && p8_8.max_in_flight_mem_reqs == 8)
  val p8_16 = gemmini.GemminiFPConfigs.editedBaseline8FP32Config.copy(max_in_flight_mem_reqs = 16)
  require(p8_16.GEMMINI_EDITED && p8_16.dataflow == gemmini.Dataflow.WS)
  require(!p8_16.acc_read_small_width && !p8_16.has_dw_convs)
  require(p8_16.mvin_scale_args.isEmpty && p8_16.mvin_scale_acc_args.isEmpty && p8_16.acc_scale_args.isEmpty)
  require(p8_16.dma_buswidth == 64 && p8_16.dma_maxbytes == 64 && p8_16.max_in_flight_mem_reqs == 16)
}
class PublicationGemmini4ID8 extends Config((site, here, up) => {
case freechips.rocketchip.tile.BuildRoCC => up(freechips.rocketchip.tile.BuildRoCC) ++ Seq((p: org.chipsalliance.cde.config.Parameters) => {
  implicit val q = p
  implicit val v = implicitly[freechips.rocketchip.diplomacy.ValName]
  LazyModule(new gemmini.Gemmini(PublicationGemminiParameters.p4_8))
})
})
class PublicationGemmini4ID8RocketConfig extends Config(new PublicationGemmini4ID8 ++ new chipyard.RocketConfig)
class PublicationGemmini4ID16 extends Config((site, here, up) => {
case freechips.rocketchip.tile.BuildRoCC => up(freechips.rocketchip.tile.BuildRoCC) ++ Seq((p: org.chipsalliance.cde.config.Parameters) => {
  implicit val q = p
  implicit val v = implicitly[freechips.rocketchip.diplomacy.ValName]
  LazyModule(new gemmini.Gemmini(PublicationGemminiParameters.p4_16))
})
})
class PublicationGemmini4ID16RocketConfig extends Config(new PublicationGemmini4ID16 ++ new chipyard.RocketConfig)
class PublicationGemmini8ID8 extends Config((site, here, up) => {
case freechips.rocketchip.tile.BuildRoCC => up(freechips.rocketchip.tile.BuildRoCC) ++ Seq((p: org.chipsalliance.cde.config.Parameters) => {
  implicit val q = p
  implicit val v = implicitly[freechips.rocketchip.diplomacy.ValName]
  LazyModule(new gemmini.Gemmini(PublicationGemminiParameters.p8_8))
})
})
class PublicationGemmini8ID8RocketConfig extends Config(new PublicationGemmini8ID8 ++ new chipyard.RocketConfig)
class PublicationGemmini8ID16 extends Config((site, here, up) => {
case freechips.rocketchip.tile.BuildRoCC => up(freechips.rocketchip.tile.BuildRoCC) ++ Seq((p: org.chipsalliance.cde.config.Parameters) => {
  implicit val q = p
  implicit val v = implicitly[freechips.rocketchip.diplomacy.ValName]
  LazyModule(new gemmini.Gemmini(PublicationGemminiParameters.p8_16))
})
})
class PublicationGemmini8ID16RocketConfig extends Config(new PublicationGemmini8ID16 ++ new chipyard.RocketConfig)

object LowPrecisionParameters {
 val G44_W4_ID8=gemmini.GemminiFPConfigs.editedBaseline4FP32Config.copy(weightBits=4,max_in_flight_mem_reqs=8,headerFileName="G44_W4_ID8.h")
 require(G44_W4_ID8.GEMMINI_EDITED && G44_W4_ID8.weightBits==4 && G44_W4_ID8.dma_buswidth==64 && G44_W4_ID8.dma_maxbytes==64)
 require(!G44_W4_ID8.acc_read_small_width && !G44_W4_ID8.has_dw_convs && G44_W4_ID8.mvin_scale_args.isEmpty && G44_W4_ID8.acc_scale_args.isEmpty)
 val G44_W4_ID16=gemmini.GemminiFPConfigs.editedBaseline4FP32Config.copy(weightBits=4,max_in_flight_mem_reqs=16,headerFileName="G44_W4_ID16.h")
 require(G44_W4_ID16.GEMMINI_EDITED && G44_W4_ID16.weightBits==4 && G44_W4_ID16.dma_buswidth==64 && G44_W4_ID16.dma_maxbytes==64)
 require(!G44_W4_ID16.acc_read_small_width && !G44_W4_ID16.has_dw_convs && G44_W4_ID16.mvin_scale_args.isEmpty && G44_W4_ID16.acc_scale_args.isEmpty)
 val G44_W2_ID8=gemmini.GemminiFPConfigs.editedBaseline4FP32Config.copy(weightBits=2,max_in_flight_mem_reqs=8,headerFileName="G44_W2_ID8.h")
 require(G44_W2_ID8.GEMMINI_EDITED && G44_W2_ID8.weightBits==2 && G44_W2_ID8.dma_buswidth==64 && G44_W2_ID8.dma_maxbytes==64)
 require(!G44_W2_ID8.acc_read_small_width && !G44_W2_ID8.has_dw_convs && G44_W2_ID8.mvin_scale_args.isEmpty && G44_W2_ID8.acc_scale_args.isEmpty)
 val G44_W2_ID16=gemmini.GemminiFPConfigs.editedBaseline4FP32Config.copy(weightBits=2,max_in_flight_mem_reqs=16,headerFileName="G44_W2_ID16.h")
 require(G44_W2_ID16.GEMMINI_EDITED && G44_W2_ID16.weightBits==2 && G44_W2_ID16.dma_buswidth==64 && G44_W2_ID16.dma_maxbytes==64)
 require(!G44_W2_ID16.acc_read_small_width && !G44_W2_ID16.has_dw_convs && G44_W2_ID16.mvin_scale_args.isEmpty && G44_W2_ID16.acc_scale_args.isEmpty)
 val G88_W4_ID8=gemmini.GemminiFPConfigs.editedBaseline8FP32Config.copy(weightBits=4,max_in_flight_mem_reqs=8,headerFileName="G88_W4_ID8.h")
 require(G88_W4_ID8.GEMMINI_EDITED && G88_W4_ID8.weightBits==4 && G88_W4_ID8.dma_buswidth==64 && G88_W4_ID8.dma_maxbytes==64)
 require(!G88_W4_ID8.acc_read_small_width && !G88_W4_ID8.has_dw_convs && G88_W4_ID8.mvin_scale_args.isEmpty && G88_W4_ID8.acc_scale_args.isEmpty)
 val G88_W4_ID16=gemmini.GemminiFPConfigs.editedBaseline8FP32Config.copy(weightBits=4,max_in_flight_mem_reqs=16,headerFileName="G88_W4_ID16.h")
 require(G88_W4_ID16.GEMMINI_EDITED && G88_W4_ID16.weightBits==4 && G88_W4_ID16.dma_buswidth==64 && G88_W4_ID16.dma_maxbytes==64)
 require(!G88_W4_ID16.acc_read_small_width && !G88_W4_ID16.has_dw_convs && G88_W4_ID16.mvin_scale_args.isEmpty && G88_W4_ID16.acc_scale_args.isEmpty)
 val G88_W2_ID8=gemmini.GemminiFPConfigs.editedBaseline8FP32Config.copy(weightBits=2,max_in_flight_mem_reqs=8,headerFileName="G88_W2_ID8.h")
 require(G88_W2_ID8.GEMMINI_EDITED && G88_W2_ID8.weightBits==2 && G88_W2_ID8.dma_buswidth==64 && G88_W2_ID8.dma_maxbytes==64)
 require(!G88_W2_ID8.acc_read_small_width && !G88_W2_ID8.has_dw_convs && G88_W2_ID8.mvin_scale_args.isEmpty && G88_W2_ID8.acc_scale_args.isEmpty)
 val G88_W2_ID16=gemmini.GemminiFPConfigs.editedBaseline8FP32Config.copy(weightBits=2,max_in_flight_mem_reqs=16,headerFileName="G88_W2_ID16.h")
 require(G88_W2_ID16.GEMMINI_EDITED && G88_W2_ID16.weightBits==2 && G88_W2_ID16.dma_buswidth==64 && G88_W2_ID16.dma_maxbytes==64)
 require(!G88_W2_ID16.acc_read_small_width && !G88_W2_ID16.has_dw_convs && G88_W2_ID16.mvin_scale_args.isEmpty && G88_W2_ID16.acc_scale_args.isEmpty)
}
class G44_W4_ID8 extends Config((site,here,up)=>{
case freechips.rocketchip.tile.BuildRoCC => Seq((p:org.chipsalliance.cde.config.Parameters)=>{ implicit val q=p; implicit val v=implicitly[freechips.rocketchip.diplomacy.ValName]; LazyModule(new gemmini.Gemmini(LowPrecisionParameters.G44_W4_ID8)) })
})
class G44W4ID8RocketConfig extends Config(new G44_W4_ID8 ++ new chipyard.RocketConfig)
class G44_W4_ID16 extends Config((site,here,up)=>{
case freechips.rocketchip.tile.BuildRoCC => Seq((p:org.chipsalliance.cde.config.Parameters)=>{ implicit val q=p; implicit val v=implicitly[freechips.rocketchip.diplomacy.ValName]; LazyModule(new gemmini.Gemmini(LowPrecisionParameters.G44_W4_ID16)) })
})
class G44W4ID16RocketConfig extends Config(new G44_W4_ID16 ++ new chipyard.RocketConfig)
class G44_W2_ID8 extends Config((site,here,up)=>{
case freechips.rocketchip.tile.BuildRoCC => Seq((p:org.chipsalliance.cde.config.Parameters)=>{ implicit val q=p; implicit val v=implicitly[freechips.rocketchip.diplomacy.ValName]; LazyModule(new gemmini.Gemmini(LowPrecisionParameters.G44_W2_ID8)) })
})
class G44W2ID8RocketConfig extends Config(new G44_W2_ID8 ++ new chipyard.RocketConfig)
class G44_W2_ID16 extends Config((site,here,up)=>{
case freechips.rocketchip.tile.BuildRoCC => Seq((p:org.chipsalliance.cde.config.Parameters)=>{ implicit val q=p; implicit val v=implicitly[freechips.rocketchip.diplomacy.ValName]; LazyModule(new gemmini.Gemmini(LowPrecisionParameters.G44_W2_ID16)) })
})
class G44W2ID16RocketConfig extends Config(new G44_W2_ID16 ++ new chipyard.RocketConfig)
class G88_W4_ID8 extends Config((site,here,up)=>{
case freechips.rocketchip.tile.BuildRoCC => Seq((p:org.chipsalliance.cde.config.Parameters)=>{ implicit val q=p; implicit val v=implicitly[freechips.rocketchip.diplomacy.ValName]; LazyModule(new gemmini.Gemmini(LowPrecisionParameters.G88_W4_ID8)) })
})
class G88W4ID8RocketConfig extends Config(new G88_W4_ID8 ++ new chipyard.RocketConfig)
class G88_W4_ID16 extends Config((site,here,up)=>{
case freechips.rocketchip.tile.BuildRoCC => Seq((p:org.chipsalliance.cde.config.Parameters)=>{ implicit val q=p; implicit val v=implicitly[freechips.rocketchip.diplomacy.ValName]; LazyModule(new gemmini.Gemmini(LowPrecisionParameters.G88_W4_ID16)) })
})
class G88W4ID16RocketConfig extends Config(new G88_W4_ID16 ++ new chipyard.RocketConfig)
class G88_W2_ID8 extends Config((site,here,up)=>{
case freechips.rocketchip.tile.BuildRoCC => Seq((p:org.chipsalliance.cde.config.Parameters)=>{ implicit val q=p; implicit val v=implicitly[freechips.rocketchip.diplomacy.ValName]; LazyModule(new gemmini.Gemmini(LowPrecisionParameters.G88_W2_ID8)) })
})
class G88W2ID8RocketConfig extends Config(new G88_W2_ID8 ++ new chipyard.RocketConfig)
class G88_W2_ID16 extends Config((site,here,up)=>{
case freechips.rocketchip.tile.BuildRoCC => Seq((p:org.chipsalliance.cde.config.Parameters)=>{ implicit val q=p; implicit val v=implicitly[freechips.rocketchip.diplomacy.ValName]; LazyModule(new gemmini.Gemmini(LowPrecisionParameters.G88_W2_ID16)) })
})
class G88W2ID16RocketConfig extends Config(new G88_W2_ID16 ++ new chipyard.RocketConfig)
