package ternarylut

import chisel3._
import chisel3.util._
import _root_.circt.stage.ChiselStage
import ternarylut.matmul.MatMulTop
import ternarylut.lutgen.LUTGenUtil

/** Benchmark-only packing adapter. All arithmetic and scheduling are pinned upstream. */
final class KUSweep(k: Int, n: Int, mu: Int, l: Int, j: Int)
  extends Module with RequireAsyncReset {
  require(Set(2, 4)(mu) && l >= 1 && l <= 4 && j >= 1 && j <= 4)
  require(k > 0 && n > 0 && n % j == 0)
  val kb = LUTGenUtil.keyBitsWidth(mu)
  require(mu * 8 <= 32 && j * kb <= 32)
  val io = IO(new Bundle {
    val start = Input(Bool())
    val activations = Input(Vec(4, UInt(32.W)))
    val keys = Input(Vec(4, UInt(32.W)))
    val done = Output(Bool())
    val actIndex = Output(UInt(32.W))
    val keyGroup = Output(UInt(32.W))
    val keyColumn = Output(UInt(32.W))
    val enable = Output(UInt(32.W))
    val readColumn = Input(UInt(log2Ceil(n).max(1).W))
    val result = Output(UInt(32.W))
  })
  val core = Module(new MatMulTop((k + mu - 1) / mu, n, mu, 8, l, j))
  core.io.start := io.start
  for (i <- 0 until l; a <- 0 until mu)
    core.io.input_activations(i)(a) := io.activations(i)(8*a+7, 8*a).asSInt
  for (i <- 0 until l; a <- 0 until j)
    core.io.input_key(i)(a) := io.keys(i)(kb*a+kb-1, kb*a)
  io.done := core.io.done
  io.actIndex := core.io.act_cnt
  io.keyGroup := core.io.key_N_cnt
  io.keyColumn := core.io.key_M_cnt
  io.enable := core.io.input_enable_test.asUInt
  io.result := core.io.out(io.readColumn).asUInt
}

object EmitKUSweep extends App {
  require(args.length >= 2, "out K:N:mu:L:J ...")
  for (spec <- args.drop(1)) {
    val Array(k,n,mu,l,j) = spec.split(":").map(_.toInt)
    ChiselStage.emitSystemVerilogFile(new KUSweep(k,n,mu,l,j),
      Array("--target-dir", java.nio.file.Paths.get(args(0), spec.replace(':','-')).toString))
  }
}
