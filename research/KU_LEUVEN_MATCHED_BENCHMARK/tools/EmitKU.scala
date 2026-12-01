package ternarylut

import chisel3._
import chisel3.util._
import _root_.circt.stage.ChiselStage
import fp_unit.FP32
import java.nio.file.{Files, Paths}
import ternarylut.matmul.{MatMulTop, MatMulTopFP}

/** Benchmark feeder interface. All arithmetic and scheduling are upstream RTL. */
final class KUBenchmark(k: Int, n: Int, tables: Int, keys: Int, fp: Boolean)
    extends Module with RequireAsyncReset {
  require(k > 0 && n > 0 && tables >= 1 && tables <= 4 && keys >= 1 && keys <= 4)
  val io = IO(new Bundle {
    val start = Input(Bool())
    val activations = Input(Vec(4, UInt(64.W)))
    val keys = Input(UInt(64.W))
    val done = Output(Bool())
    val actIndex = Output(UInt(32.W))
    val keyGroup = Output(UInt(32.W))
    val keyColumn = Output(UInt(32.W))
    val enable = Output(UInt(32.W))
    val readColumn = Input(UInt(log2Ceil(n).max(1).W))
    val result = Output(UInt(32.W))
  })
  if (fp) {
    // Combinational adder stages avoid relying on the upstream ramp-down feeder.
    val core = Module(new MatMulTopFP((k + 1) / 2, n, 2, FP32, tables, keys, 0))
    core.io.start := io.start
    core.io.ramp_down_act_finished := false.B
    core.io.ramp_down_key_finished := false.B
    core.io.all_outputs_received := false.B
    for (i <- 0 until tables; j <- 0 until 2)
      core.io.input_activations(i)(j) := io.activations(i)(32 * j + 31, 32 * j)
    for (i <- 0 until tables; j <- 0 until keys) {
      val bit = 4 * (i * keys + j)
      core.io.input_key(i)(j) := io.keys(bit + 3, bit)
    }
    io.done := core.io.done
    io.actIndex := core.io.act_cnt
    io.keyGroup := core.io.key_N_cnt
    io.keyColumn := core.io.key_M_cnt
    io.enable := core.io.input_enable_test.asUInt
    io.result := core.io.out(io.readColumn)
  } else {
    val core = Module(new MatMulTop((k + 1) / 2, n, 2, 8, tables, keys))
    core.io.start := io.start
    for (i <- 0 until tables; j <- 0 until 2)
      core.io.input_activations(i)(j) := io.activations(i)(32 * j + 7, 32 * j).asSInt
    for (i <- 0 until tables; j <- 0 until keys) {
      val bit = 4 * (i * keys + j)
      core.io.input_key(i)(j) := io.keys(bit + 3, bit)
    }
    io.done := core.io.done
    io.actIndex := core.io.act_cnt
    io.keyGroup := core.io.key_N_cnt
    io.keyColumn := core.io.key_M_cnt
    io.enable := core.io.input_enable_test.asUInt
    io.result := core.io.out(io.readColumn).asUInt
  }
}

object EmitKU extends App {
  require(args.length >= 2, "output-directory format:K:N:L:J ...")
  for (spec <- args.drop(1)) {
    val Array(format, k, n, tables, keys) = spec.split(":")
    require(Set("int", "fp32")(format))
    val directory = Paths.get(args(0), spec.replace(':', '-'))
    ChiselStage.emitSystemVerilogFile(
      new KUBenchmark(k.toInt, n.toInt, tables.toInt, keys.toInt, format == "fp32"),
      Array("--target-dir", directory.toString)
    )
    if (format == "fp32") {
      val output = directory.resolve("KUBenchmark.sv")
      val emitted = Files.readString(output)
      val first = emitted.indexOf("""// ----- 8< ----- FILE "./fpnew_pkg_snax.sv" ----- 8< -----""")
      val fileList = emitted.indexOf("""// ----- 8< ----- FILE "firrtl_black_box_resource_files.f" ----- 8< -----""")
      require(first >= 0 && fileList > first)
      Files.writeString(output, emitted.substring(first, fileList) + emitted.take(first))
    }
  }
}
