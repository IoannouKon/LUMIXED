# Prepared ID16 Vivado inputs

No Vivado command was executed. Four actual Rocket-elaborated accelerator cores and matching registered contexts are preserved under raw/ppa in the separate local evidence archive. Public rtl_manifest.json files retain every source hash.

Run prepare_vivado.py after the four Rocket builds to reproduce those inputs. The archived ID8 context is adapted only for four-bit source IDs and 16-bit in-flight tracking; its eight-entry request FIFO, registered memory service and backing SRAM are preserved. Source diffs are included. The production accelerator is unmodified.

Use xcu250-figd2104-2-e, a 20-ns clock, identical synthesis/implementation settings and the archived flow templates. baseline_*command.json records the original ID8 CLI argument order; remap paths to a NEW ID16 output directory. First synthesize LUMIXEDExample from raw/ppa/<case>/core; then elaborate/link RegisteredContext with the exported core netlist using the same archived registered-context procedure. The full sources.txt also supports a separately identified integrated experiment, but that is not interchangeable with the archived OOC/link baseline.

Do not reuse ID8 utilization, timing or power numbers as ID16 measurements. Compare LUT/FF/DSP/BRAM/URAM, retained hierarchy, setup/hold slack, critical-path endpoints and logic/routing delay under the same device, clock and resource boundary. ID16 changes DMA storage/source-width hardware and may affect timing. Cycle reductions alone do not establish FPGA throughput or energy improvement.
