# Compact metrics supplement. Authoritative resource values remain in reports.
proc final_metrics {out core_name} {
    set core [get_cells -quiet $core_name]
    if {[llength $core] != 1 || [get_property IS_BLACKBOX $core]} {error "Missing/unresolved accelerator hierarchy"}
    set blackboxes [get_cells -quiet -hier -filter {IS_BLACKBOX == 1}]
    if {[llength $blackboxes]} {error "Unresolved black boxes in final design"}
    set n [llength [get_cells -quiet -hier -filter "IS_PRIMITIVE && NAME =~ ${core_name}/*"]]
    if {$n < 32} {error "Unexpectedly small accelerator hierarchy ($n primitives)"}
    report_utilization -file [file join $out utilization_post_route.rpt]
    report_utilization -hierarchical -file [file join $out utilization_hierarchical_post_route.rpt]
    report_utilization -cells $core -file [file join $out utilization_core_post_route.rpt]
    report_timing_summary -report_unconstrained -max_paths 10 -file [file join $out timing_post_route.rpt]
    report_power -file [file join $out power_post_route_vectorless.rpt]
    report_power -hier all -file [file join $out power_hierarchy_post_route.rpt]
    report_clocks -file [file join $out clocks.rpt]
    report_clock_utilization -file [file join $out clock_utilization.rpt]
    check_timing -verbose -file [file join $out check_timing_post_route.rpt]
    report_drc -file [file join $out drc_post_route.rpt]
    report_route_status -file [file join $out route_status.rpt]
    write_xdc -force [file join $out final_constraints.xdc]
    set core_registers [get_cells -quiet -hier -filter "IS_SEQUENTIAL && NAME =~ ${core_name}/*"]
    foreach {label delay} {core_internal_setup max core_internal_hold min} {
        if {[llength $core_registers]} {report_timing -from $core_registers -to $core_registers -delay_type $delay -max_paths 10 -file [file join $out ${label}.rpt]}
    }
    set f [open [file join $out metrics.tsv] w]
    puts $f "key\tvalue"
    puts $f "vivado_version\t[version -short]"
    puts $f "part\t[get_property PART [current_design]]"
    puts $f "max_threads\t[get_param general.maxThreads]"
    puts $f "core_primitive_cells\t$n"
    puts $f "blackboxes\t[llength $blackboxes]"
    set fully [report_route_status -boolean_check ROUTED_FULLY]
    set route_errors [report_route_status -boolean_check ERRORS_IN_ROUTES]
    puts $f "route_complete\t[expr {$fully && !$route_errors}]"
    foreach {key delay} {wns_ns max whs_ns min} {
        set paths [get_timing_paths -quiet -delay_type $delay -max_paths 1]
        if {[llength $paths]} {puts $f "$key\t[get_property SLACK [lindex $paths 0]]"}
    }
    set paths [get_timing_paths -quiet -from [all_registers] -to [all_registers] -delay_type max -max_paths 1]
    if {[llength $paths]} {
        set p [lindex $paths 0]
        set w [get_property SLACK $p]
        set requirement [get_property REQUIREMENT $p]
        set sc [get_property STARTPOINT_CLOCK $p];set ec [get_property ENDPOINT_CLOCK $p]
        if {$sc ne "" && $sc eq $ec && abs($requirement-20.0)<0.001 && 20.0-$w>0} {
            puts $f "setup_derived_estimate_mhz\t[expr {1000.0/(20.0-$w)}]"
        }
    }
    close $f
    if {!$fully || $route_errors} {error "Routing incomplete or erroneous"}
}
