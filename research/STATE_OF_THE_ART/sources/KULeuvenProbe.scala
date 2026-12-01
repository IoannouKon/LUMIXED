package ternarylut

import java.nio.file.{Files, Paths}

import circt.stage.ChiselStage
import fp_unit.FP32
import ternarylut.matmul.{MatMulTop, MatMulTopFP}

/** Emission fixture for the pinned KU Leuven generator. No production RTL edits. */
object KULeuvenProbe extends App {
  require(args.length == 1, "Usage: KULeuvenProbe int | fp32")
  args.head match {
    case "int" =>
      ChiselStage.emitSystemVerilogFile(
        new MatMulTop(8, 8, groupSize = 2, bitWidth = 8, nbLUTS = 2, nbKeys = 4),
        Array("--target-dir", "generated/probe-int")
      )
    case "fp32" =>
      ChiselStage.emitSystemVerilogFile(
        new MatMulTopFP(8, 8, groupSize = 2, fpType = FP32, nbLUTS = 2, nbKeys = 4, nbRegisters = 1),
        Array("--target-dir", "generated/probe-fp32")
      )
      // CIRCT 1.62 places the FP package after modules that reference it.
      // Put the embedded resources first and omit the trailing file list.
      val output = Paths.get("generated/probe-fp32/MatMulTopFP.sv")
      val emitted = Files.readString(output)
      val fileList = emitted.indexOf("""// ----- 8< ----- FILE "firrtl_black_box_resource_files.f" ----- 8< -----""")
      if (fileList >= 0) {
        val firstResource = emitted.indexOf("""// ----- 8< ----- FILE "./fpnew_pkg_snax.sv" ----- 8< -----""")
        require(firstResource >= 0 && firstResource < fileList, "Expected the embedded FP package")
        val resources = emitted.substring(firstResource, fileList)
        require(resources.contains("module fp_add"), "Expected the embedded FP adder")
        Files.writeString(output, resources + emitted.take(firstResource))
      }
    case format => throw new IllegalArgumentException(s"Unsupported probe format: $format")
  }
}
