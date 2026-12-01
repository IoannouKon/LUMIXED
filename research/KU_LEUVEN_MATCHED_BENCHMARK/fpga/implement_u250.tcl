# Run on a machine with Vivado and the U250 part installed.
# vivado -mode batch -source implement_u250.tcl -tclargs <bundle> <reports>
if {$argc != 2} {
    error "Expected prepared RTL directory and an empty report directory"
}
set src [file normalize [lindex $argv 0]]
set out [file normalize [lindex $argv 1]]
if {[file exists $out]} {error "Report directory already exists: $out"}
file mkdir $out
set part xcu250-figd2104-2-e
set_param general.maxThreads 4
foreach file [lsort [glob -nocomplain -directory $src *.v *.sv]] {
    if {[file extension $file] eq ".sv"} {
        read_verilog -sv $file
    } else {
        read_verilog $file
    }
}
read_xdc [file join $src timing.xdc]
synth_design -top RegisteredBoundary -part $part -mode out_of_context
set cores [get_cells -quiet core]
if {[llength $cores] != 1} {error "Expected an observable core instance after synthesis"}
report_utilization -hierarchical -file [file join $out synth_utilization.rpt]
write_checkpoint [file join $out synth.dcp]
opt_design
place_design
phys_opt_design
route_design
report_utilization -hierarchical -file [file join $out route_utilization.rpt]
report_clock_utilization -file [file join $out clock_utilization.rpt]
report_timing_summary -report_unconstrained -file [file join $out timing.rpt]
check_timing -verbose -file [file join $out check_timing.rpt]
report_route_status -file [file join $out route_status.rpt]
report_power -file [file join $out power_vectorless.rpt]
report_drc -file [file join $out drc.rpt]
write_checkpoint [file join $out route.dcp]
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
