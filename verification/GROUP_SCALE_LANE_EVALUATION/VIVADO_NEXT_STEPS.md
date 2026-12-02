# Subsequent hardware evaluation — not executed

Vivado is unavailable and was neither installed nor launched.

Compare GROUP_SCALE_YS=1,2,4 with identical B8/RF4/YS4/ID8, FP32 input/output, rounded accumulation and deferred scaling. Use the audited configurations and archived actual standalone RTL under raw/rtl. Keep all other options, dimensions and source/dependency versions fixed.

Reuse the exact registered context and OOC/link/retention procedure from Hardware_Estimation/Rounded_Scaled_ID8_Sweep/reports.tar.gz for B8_RF4_YS4_ID8_ON_ROUNDED_FMA. The source-ID width remains three bits and the context needs no ID-width adaptation. Use xcu250-figd2104-2-e, a 20-ns target clock and the same constraints, synthesis options and resource boundary. Use new output/job directories and preserve all previous results.

Report LUT, FF, DSP, BRAM/URAM, retained hierarchy, critical-path endpoints, WNS/hold, logic/routing delay and comparable power estimates. Include both core and wrapper/context overhead. A reduction in FMA instance count does not establish proportional mapped resource or power reduction; shared multiplexers/control and possible frequency loss must be measured. Cycle-only results do not establish energy or FPGA throughput.
