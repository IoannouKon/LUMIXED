module RegisteredBoundary(
  input logic  clock,
  input logic  reset,
  input logic  io_start,
  input logic [63:0] io_activations_0,
  input logic [63:0] io_activations_1,
  input logic [63:0] io_activations_2,
  input logic [63:0] io_activations_3,
  input logic [63:0] io_keys,
  output logic  io_done,
  output logic [31:0] io_actIndex,
  output logic [31:0] io_keyGroup,
  output logic [31:0] io_keyColumn,
  output logic [31:0] io_enable,
  input logic [4:0] io_readColumn,
  output logic [31:0] io_result
);
  logic  core_reset;
  logic  core_io_start;
  logic [63:0] core_io_activations_0;
  logic [63:0] core_io_activations_1;
  logic [63:0] core_io_activations_2;
  logic [63:0] core_io_activations_3;
  logic [63:0] core_io_keys;
  logic  core_io_done;
  logic [31:0] core_io_actIndex;
  logic [31:0] core_io_keyGroup;
  logic [31:0] core_io_keyColumn;
  logic [31:0] core_io_enable;
  logic [4:0] core_io_readColumn;
  logic [31:0] core_io_result;
  always_ff @(posedge clock) begin
    core_reset <= reset;
    core_io_start <= io_start;
    core_io_activations_0 <= io_activations_0;
    core_io_activations_1 <= io_activations_1;
    core_io_activations_2 <= io_activations_2;
    core_io_activations_3 <= io_activations_3;
    core_io_keys <= io_keys;
    io_done <= core_io_done;
    io_actIndex <= core_io_actIndex;
    io_keyGroup <= core_io_keyGroup;
    io_keyColumn <= core_io_keyColumn;
    io_enable <= core_io_enable;
    core_io_readColumn <= io_readColumn;
    io_result <= core_io_result;
  end
  (* keep_hierarchy = "yes" *) KUBenchmark core (
    .clock(clock),
    .reset(core_reset),
    .io_start(core_io_start),
    .io_activations_0(core_io_activations_0),
    .io_activations_1(core_io_activations_1),
    .io_activations_2(core_io_activations_2),
    .io_activations_3(core_io_activations_3),
    .io_keys(core_io_keys),
    .io_done(core_io_done),
    .io_actIndex(core_io_actIndex),
    .io_keyGroup(core_io_keyGroup),
    .io_keyColumn(core_io_keyColumn),
    .io_enable(core_io_enable),
    .io_readColumn(core_io_readColumn),
    .io_result(core_io_result)
  );
endmodule
