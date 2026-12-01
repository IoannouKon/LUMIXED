module RegisteredBoundary(
  input logic  clock,
  input logic  reset,
  input logic  auto_tl_out_a_ready,
  output logic  auto_tl_out_a_valid,
  output logic [2:0] auto_tl_out_a_bits_opcode,
  output logic [2:0] auto_tl_out_a_bits_source,
  output logic [31:0] auto_tl_out_a_bits_address,
  output logic [7:0] auto_tl_out_a_bits_mask,
  output logic [63:0] auto_tl_out_a_bits_data,
  input logic  auto_tl_out_d_valid,
  input logic [2:0] auto_tl_out_d_bits_source,
  input logic [63:0] auto_tl_out_d_bits_data,
  output logic  io_cmd_ready,
  input logic  io_cmd_valid,
  input logic [6:0] io_cmd_bits_inst_funct,
  input logic [4:0] io_cmd_bits_inst_rs2,
  input logic [4:0] io_cmd_bits_inst_rs1,
  input logic  io_cmd_bits_inst_xd,
  input logic  io_cmd_bits_inst_xs1,
  input logic  io_cmd_bits_inst_xs2,
  input logic [4:0] io_cmd_bits_inst_rd,
  input logic [6:0] io_cmd_bits_inst_opcode,
  input logic [63:0] io_cmd_bits_rs1,
  input logic [63:0] io_cmd_bits_rs2,
  input logic  io_cmd_bits_status_debug,
  input logic  io_cmd_bits_status_cease,
  input logic  io_cmd_bits_status_wfi,
  input logic [31:0] io_cmd_bits_status_isa,
  input logic [1:0] io_cmd_bits_status_dprv,
  input logic  io_cmd_bits_status_dv,
  input logic [1:0] io_cmd_bits_status_prv,
  input logic  io_cmd_bits_status_v,
  input logic  io_cmd_bits_status_sd,
  input logic [22:0] io_cmd_bits_status_zero2,
  input logic  io_cmd_bits_status_mpv,
  input logic  io_cmd_bits_status_gva,
  input logic  io_cmd_bits_status_mbe,
  input logic  io_cmd_bits_status_sbe,
  input logic [1:0] io_cmd_bits_status_sxl,
  input logic [1:0] io_cmd_bits_status_uxl,
  input logic  io_cmd_bits_status_sd_rv32,
  input logic [7:0] io_cmd_bits_status_zero1,
  input logic  io_cmd_bits_status_tsr,
  input logic  io_cmd_bits_status_tw,
  input logic  io_cmd_bits_status_tvm,
  input logic  io_cmd_bits_status_mxr,
  input logic  io_cmd_bits_status_sum,
  input logic  io_cmd_bits_status_mprv,
  input logic [1:0] io_cmd_bits_status_xs,
  input logic [1:0] io_cmd_bits_status_fs,
  input logic [1:0] io_cmd_bits_status_mpp,
  input logic [1:0] io_cmd_bits_status_vs,
  input logic  io_cmd_bits_status_spp,
  input logic  io_cmd_bits_status_mpie,
  input logic  io_cmd_bits_status_ube,
  input logic  io_cmd_bits_status_spie,
  input logic  io_cmd_bits_status_upie,
  input logic  io_cmd_bits_status_mie,
  input logic  io_cmd_bits_status_hie,
  input logic  io_cmd_bits_status_sie,
  input logic  io_cmd_bits_status_uie,
  input logic  io_resp_ready,
  output logic  io_resp_valid,
  output logic [4:0] io_resp_bits_rd,
  output logic [63:0] io_resp_bits_data,
  output logic  io_busy
);
  logic  core_reset;
  logic  core_auto_tl_out_a_ready;
  logic  core_auto_tl_out_a_valid;
  logic [2:0] core_auto_tl_out_a_bits_opcode;
  logic [2:0] core_auto_tl_out_a_bits_source;
  logic [31:0] core_auto_tl_out_a_bits_address;
  logic [7:0] core_auto_tl_out_a_bits_mask;
  logic [63:0] core_auto_tl_out_a_bits_data;
  logic  core_auto_tl_out_d_valid;
  logic [2:0] core_auto_tl_out_d_bits_source;
  logic [63:0] core_auto_tl_out_d_bits_data;
  logic  core_io_cmd_ready;
  logic  core_io_cmd_valid;
  logic [6:0] core_io_cmd_bits_inst_funct;
  logic [4:0] core_io_cmd_bits_inst_rs2;
  logic [4:0] core_io_cmd_bits_inst_rs1;
  logic  core_io_cmd_bits_inst_xd;
  logic  core_io_cmd_bits_inst_xs1;
  logic  core_io_cmd_bits_inst_xs2;
  logic [4:0] core_io_cmd_bits_inst_rd;
  logic [6:0] core_io_cmd_bits_inst_opcode;
  logic [63:0] core_io_cmd_bits_rs1;
  logic [63:0] core_io_cmd_bits_rs2;
  logic  core_io_cmd_bits_status_debug;
  logic  core_io_cmd_bits_status_cease;
  logic  core_io_cmd_bits_status_wfi;
  logic [31:0] core_io_cmd_bits_status_isa;
  logic [1:0] core_io_cmd_bits_status_dprv;
  logic  core_io_cmd_bits_status_dv;
  logic [1:0] core_io_cmd_bits_status_prv;
  logic  core_io_cmd_bits_status_v;
  logic  core_io_cmd_bits_status_sd;
  logic [22:0] core_io_cmd_bits_status_zero2;
  logic  core_io_cmd_bits_status_mpv;
  logic  core_io_cmd_bits_status_gva;
  logic  core_io_cmd_bits_status_mbe;
  logic  core_io_cmd_bits_status_sbe;
  logic [1:0] core_io_cmd_bits_status_sxl;
  logic [1:0] core_io_cmd_bits_status_uxl;
  logic  core_io_cmd_bits_status_sd_rv32;
  logic [7:0] core_io_cmd_bits_status_zero1;
  logic  core_io_cmd_bits_status_tsr;
  logic  core_io_cmd_bits_status_tw;
  logic  core_io_cmd_bits_status_tvm;
  logic  core_io_cmd_bits_status_mxr;
  logic  core_io_cmd_bits_status_sum;
  logic  core_io_cmd_bits_status_mprv;
  logic [1:0] core_io_cmd_bits_status_xs;
  logic [1:0] core_io_cmd_bits_status_fs;
  logic [1:0] core_io_cmd_bits_status_mpp;
  logic [1:0] core_io_cmd_bits_status_vs;
  logic  core_io_cmd_bits_status_spp;
  logic  core_io_cmd_bits_status_mpie;
  logic  core_io_cmd_bits_status_ube;
  logic  core_io_cmd_bits_status_spie;
  logic  core_io_cmd_bits_status_upie;
  logic  core_io_cmd_bits_status_mie;
  logic  core_io_cmd_bits_status_hie;
  logic  core_io_cmd_bits_status_sie;
  logic  core_io_cmd_bits_status_uie;
  logic  core_io_resp_ready;
  logic  core_io_resp_valid;
  logic [4:0] core_io_resp_bits_rd;
  logic [63:0] core_io_resp_bits_data;
  logic  core_io_busy;
  always_ff @(posedge clock) begin
    core_reset <= reset;
    core_auto_tl_out_a_ready <= auto_tl_out_a_ready;
    auto_tl_out_a_valid <= core_auto_tl_out_a_valid;
    auto_tl_out_a_bits_opcode <= core_auto_tl_out_a_bits_opcode;
    auto_tl_out_a_bits_source <= core_auto_tl_out_a_bits_source;
    auto_tl_out_a_bits_address <= core_auto_tl_out_a_bits_address;
    auto_tl_out_a_bits_mask <= core_auto_tl_out_a_bits_mask;
    auto_tl_out_a_bits_data <= core_auto_tl_out_a_bits_data;
    core_auto_tl_out_d_valid <= auto_tl_out_d_valid;
    core_auto_tl_out_d_bits_source <= auto_tl_out_d_bits_source;
    core_auto_tl_out_d_bits_data <= auto_tl_out_d_bits_data;
    io_cmd_ready <= core_io_cmd_ready;
    core_io_cmd_valid <= io_cmd_valid;
    core_io_cmd_bits_inst_funct <= io_cmd_bits_inst_funct;
    core_io_cmd_bits_inst_rs2 <= io_cmd_bits_inst_rs2;
    core_io_cmd_bits_inst_rs1 <= io_cmd_bits_inst_rs1;
    core_io_cmd_bits_inst_xd <= io_cmd_bits_inst_xd;
    core_io_cmd_bits_inst_xs1 <= io_cmd_bits_inst_xs1;
    core_io_cmd_bits_inst_xs2 <= io_cmd_bits_inst_xs2;
    core_io_cmd_bits_inst_rd <= io_cmd_bits_inst_rd;
    core_io_cmd_bits_inst_opcode <= io_cmd_bits_inst_opcode;
    core_io_cmd_bits_rs1 <= io_cmd_bits_rs1;
    core_io_cmd_bits_rs2 <= io_cmd_bits_rs2;
    core_io_cmd_bits_status_debug <= io_cmd_bits_status_debug;
    core_io_cmd_bits_status_cease <= io_cmd_bits_status_cease;
    core_io_cmd_bits_status_wfi <= io_cmd_bits_status_wfi;
    core_io_cmd_bits_status_isa <= io_cmd_bits_status_isa;
    core_io_cmd_bits_status_dprv <= io_cmd_bits_status_dprv;
    core_io_cmd_bits_status_dv <= io_cmd_bits_status_dv;
    core_io_cmd_bits_status_prv <= io_cmd_bits_status_prv;
    core_io_cmd_bits_status_v <= io_cmd_bits_status_v;
    core_io_cmd_bits_status_sd <= io_cmd_bits_status_sd;
    core_io_cmd_bits_status_zero2 <= io_cmd_bits_status_zero2;
    core_io_cmd_bits_status_mpv <= io_cmd_bits_status_mpv;
    core_io_cmd_bits_status_gva <= io_cmd_bits_status_gva;
    core_io_cmd_bits_status_mbe <= io_cmd_bits_status_mbe;
    core_io_cmd_bits_status_sbe <= io_cmd_bits_status_sbe;
    core_io_cmd_bits_status_sxl <= io_cmd_bits_status_sxl;
    core_io_cmd_bits_status_uxl <= io_cmd_bits_status_uxl;
    core_io_cmd_bits_status_sd_rv32 <= io_cmd_bits_status_sd_rv32;
    core_io_cmd_bits_status_zero1 <= io_cmd_bits_status_zero1;
    core_io_cmd_bits_status_tsr <= io_cmd_bits_status_tsr;
    core_io_cmd_bits_status_tw <= io_cmd_bits_status_tw;
    core_io_cmd_bits_status_tvm <= io_cmd_bits_status_tvm;
    core_io_cmd_bits_status_mxr <= io_cmd_bits_status_mxr;
    core_io_cmd_bits_status_sum <= io_cmd_bits_status_sum;
    core_io_cmd_bits_status_mprv <= io_cmd_bits_status_mprv;
    core_io_cmd_bits_status_xs <= io_cmd_bits_status_xs;
    core_io_cmd_bits_status_fs <= io_cmd_bits_status_fs;
    core_io_cmd_bits_status_mpp <= io_cmd_bits_status_mpp;
    core_io_cmd_bits_status_vs <= io_cmd_bits_status_vs;
    core_io_cmd_bits_status_spp <= io_cmd_bits_status_spp;
    core_io_cmd_bits_status_mpie <= io_cmd_bits_status_mpie;
    core_io_cmd_bits_status_ube <= io_cmd_bits_status_ube;
    core_io_cmd_bits_status_spie <= io_cmd_bits_status_spie;
    core_io_cmd_bits_status_upie <= io_cmd_bits_status_upie;
    core_io_cmd_bits_status_mie <= io_cmd_bits_status_mie;
    core_io_cmd_bits_status_hie <= io_cmd_bits_status_hie;
    core_io_cmd_bits_status_sie <= io_cmd_bits_status_sie;
    core_io_cmd_bits_status_uie <= io_cmd_bits_status_uie;
    core_io_resp_ready <= io_resp_ready;
    io_resp_valid <= core_io_resp_valid;
    io_resp_bits_rd <= core_io_resp_bits_rd;
    io_resp_bits_data <= core_io_resp_bits_data;
    io_busy <= core_io_busy;
  end
  (* keep_hierarchy = "yes" *) LUMIXEDExample core (
    .clock(clock),
    .reset(core_reset),
    .auto_tl_out_a_ready(core_auto_tl_out_a_ready),
    .auto_tl_out_a_valid(core_auto_tl_out_a_valid),
    .auto_tl_out_a_bits_opcode(core_auto_tl_out_a_bits_opcode),
    .auto_tl_out_a_bits_source(core_auto_tl_out_a_bits_source),
    .auto_tl_out_a_bits_address(core_auto_tl_out_a_bits_address),
    .auto_tl_out_a_bits_mask(core_auto_tl_out_a_bits_mask),
    .auto_tl_out_a_bits_data(core_auto_tl_out_a_bits_data),
    .auto_tl_out_d_valid(core_auto_tl_out_d_valid),
    .auto_tl_out_d_bits_source(core_auto_tl_out_d_bits_source),
    .auto_tl_out_d_bits_data(core_auto_tl_out_d_bits_data),
    .io_cmd_ready(core_io_cmd_ready),
    .io_cmd_valid(core_io_cmd_valid),
    .io_cmd_bits_inst_funct(core_io_cmd_bits_inst_funct),
    .io_cmd_bits_inst_rs2(core_io_cmd_bits_inst_rs2),
    .io_cmd_bits_inst_rs1(core_io_cmd_bits_inst_rs1),
    .io_cmd_bits_inst_xd(core_io_cmd_bits_inst_xd),
    .io_cmd_bits_inst_xs1(core_io_cmd_bits_inst_xs1),
    .io_cmd_bits_inst_xs2(core_io_cmd_bits_inst_xs2),
    .io_cmd_bits_inst_rd(core_io_cmd_bits_inst_rd),
    .io_cmd_bits_inst_opcode(core_io_cmd_bits_inst_opcode),
    .io_cmd_bits_rs1(core_io_cmd_bits_rs1),
    .io_cmd_bits_rs2(core_io_cmd_bits_rs2),
    .io_cmd_bits_status_debug(core_io_cmd_bits_status_debug),
    .io_cmd_bits_status_cease(core_io_cmd_bits_status_cease),
    .io_cmd_bits_status_wfi(core_io_cmd_bits_status_wfi),
    .io_cmd_bits_status_isa(core_io_cmd_bits_status_isa),
    .io_cmd_bits_status_dprv(core_io_cmd_bits_status_dprv),
    .io_cmd_bits_status_dv(core_io_cmd_bits_status_dv),
    .io_cmd_bits_status_prv(core_io_cmd_bits_status_prv),
    .io_cmd_bits_status_v(core_io_cmd_bits_status_v),
    .io_cmd_bits_status_sd(core_io_cmd_bits_status_sd),
    .io_cmd_bits_status_zero2(core_io_cmd_bits_status_zero2),
    .io_cmd_bits_status_mpv(core_io_cmd_bits_status_mpv),
    .io_cmd_bits_status_gva(core_io_cmd_bits_status_gva),
    .io_cmd_bits_status_mbe(core_io_cmd_bits_status_mbe),
    .io_cmd_bits_status_sbe(core_io_cmd_bits_status_sbe),
    .io_cmd_bits_status_sxl(core_io_cmd_bits_status_sxl),
    .io_cmd_bits_status_uxl(core_io_cmd_bits_status_uxl),
    .io_cmd_bits_status_sd_rv32(core_io_cmd_bits_status_sd_rv32),
    .io_cmd_bits_status_zero1(core_io_cmd_bits_status_zero1),
    .io_cmd_bits_status_tsr(core_io_cmd_bits_status_tsr),
    .io_cmd_bits_status_tw(core_io_cmd_bits_status_tw),
    .io_cmd_bits_status_tvm(core_io_cmd_bits_status_tvm),
    .io_cmd_bits_status_mxr(core_io_cmd_bits_status_mxr),
    .io_cmd_bits_status_sum(core_io_cmd_bits_status_sum),
    .io_cmd_bits_status_mprv(core_io_cmd_bits_status_mprv),
    .io_cmd_bits_status_xs(core_io_cmd_bits_status_xs),
    .io_cmd_bits_status_fs(core_io_cmd_bits_status_fs),
    .io_cmd_bits_status_mpp(core_io_cmd_bits_status_mpp),
    .io_cmd_bits_status_vs(core_io_cmd_bits_status_vs),
    .io_cmd_bits_status_spp(core_io_cmd_bits_status_spp),
    .io_cmd_bits_status_mpie(core_io_cmd_bits_status_mpie),
    .io_cmd_bits_status_ube(core_io_cmd_bits_status_ube),
    .io_cmd_bits_status_spie(core_io_cmd_bits_status_spie),
    .io_cmd_bits_status_upie(core_io_cmd_bits_status_upie),
    .io_cmd_bits_status_mie(core_io_cmd_bits_status_mie),
    .io_cmd_bits_status_hie(core_io_cmd_bits_status_hie),
    .io_cmd_bits_status_sie(core_io_cmd_bits_status_sie),
    .io_cmd_bits_status_uie(core_io_cmd_bits_status_uie),
    .io_resp_ready(core_io_resp_ready),
    .io_resp_valid(core_io_resp_valid),
    .io_resp_bits_rd(core_io_resp_bits_rd),
    .io_resp_bits_data(core_io_resp_bits_data),
    .io_busy(core_io_busy)
  );
endmodule
