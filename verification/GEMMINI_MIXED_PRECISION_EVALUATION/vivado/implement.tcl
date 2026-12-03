# Run on a machine with Vivado and the U250 part installed.
# vivado -mode batch -source implement_u250.tcl -tclargs <bundle> <reports>
if {$argc != 2} {
    error "Expected prepared RTL directory and an empty report directory"
}
set src [file normalize [lindex $argv 0]]
set out [file normalize [lindex $argv 1]]
if {[file exists $out]} {error "Report directory already exists: $out"}
file mkdir $out
if {[version -short] ne "2023.2"} {error "Requires Vivado 2023.2"}
if {[llength [get_parts -quiet xcu250-figd2104-2-e]] != 1} {error "U250 unavailable"}
set part xcu250-figd2104-2-e
set start_time [clock seconds]
set_param general.maxThreads 2
foreach file [lsort [glob -nocomplain -directory $src *.v *.sv]] {
    if {[file extension $file] eq ".sv"} {
        read_verilog -sv $file
    } else {
        read_verilog $file
    }
}
read_xdc [file join $src timing.xdc]
synth_design -top RegisteredBoundary -part $part -mode out_of_context -flatten_hierarchy none
set cores [get_cells -quiet core]
if {[llength $cores] != 1} {error "Expected an observable core instance after synthesis"}
set boxes [get_cells -quiet -hier -filter {IS_BLACKBOX == 1}]
if {[llength $boxes]} {error "Unresolved black boxes after synthesis"}
set macs [get_cells -quiet -hier -filter {REF_NAME =~ FPIntMac*}]
if {[llength $macs] < 16} {error "Compute hierarchy unexpectedly pruned"}
report_utilization -cells $cores -file [file join $out synth_core_utilization.rpt]
report_utilization -hierarchical -file [file join $out synth_utilization.rpt]
set timing_file [open [file join $out phase_runtime.tsv] w]
puts $timing_file "phase\tseconds"
puts $timing_file "synthesis\t[expr {[clock seconds]-$start_time}]"
close $timing_file
write_checkpoint [file join $out synth.dcp]
source {/var/tmp/lumixed-gemmini-mixed-20261202/lumixed/verification/GEMMINI_MIXED_PRECISION_EVALUATION/vivado/ooc_clock_integration.tcl}
ppa_integrate_clock clock
opt_design
set phase_start [clock seconds]
place_design
set runtime_f [open [file join $out phase_runtime.tsv] a];puts $runtime_f "placement\t[expr {[clock seconds]-$phase_start}]";close $runtime_f
phys_opt_design
set phase_start [clock seconds]
route_design
set runtime_f [open [file join $out phase_runtime.tsv] a];puts $runtime_f "routing\t[expr {[clock seconds]-$phase_start}]";close $runtime_f
report_utilization -hierarchical -file [file join $out route_utilization.rpt]
report_clock_utilization -file [file join $out clock_utilization.rpt]
report_timing_summary -report_unconstrained -file [file join $out timing.rpt]
check_timing -verbose -file [file join $out check_timing.rpt]
report_route_status -file [file join $out route_status.rpt]
report_power -file [file join $out power_vectorless.rpt]
report_drc -file [file join $out drc.rpt]
write_checkpoint [file join $out route.dcp]
source {/var/tmp/lumixed-gemmini-mixed-20261202/lumixed/verification/GEMMINI_MIXED_PRECISION_EVALUATION/vivado/report_metrics.tcl}
final_metrics $out core
set setup [get_timing_paths -delay_type max -max_paths 1 -quiet]
set hold [get_timing_paths -delay_type min -max_paths 1 -quiet]
if {[llength $setup] != 1 || [llength $hold] != 1} {error "Missing setup or hold path"}
set wns [get_property SLACK $setup]
set whs [get_property SLACK $hold]
set status [open [file join $out status.tsv] w]
puts $status "setup_ns\thold_ns\tslack_status"
puts $status "$wns\t$whs\t[expr {$wns >= 0 && $whs >= 0 ? {PASS} : {FAIL}}]"
close $status
if {$wns < 0 || $whs < 0} {error "Timing failed: setup $wns ns, hold $whs ns"}
