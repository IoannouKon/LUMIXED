// Simulation-only, passive observer. Never part of the synthesis core closure.
module Traffic(input clock,reset,cmd_valid,cmd_ready,input [6:0] funct,input [63:0] rs1,
 input av,ar,input [2:0] opcode,input [3:0] size,input [31:0] address,source,input [7:0] mask,
 input dv,dr,input [2:0] dop,input [31:0] dsource);
 string path; integer fd; bit active=0; longint unsigned wb,we;
 longint unsigned get_requests=0,get_bytes=0,weight_requests=0,weight_bytes=0,read_d_bytes=0;
 longint unsigned put_beats=0,put_mask_bytes=0,a_stalls=0,d_stalls=0,weight_wait_cycles=0;
 integer pending=0; integer beats[256];bit weight_src[256];
 initial begin
  fd=0;wb=0;we=0;
  if($value$plusargs("TRAFFIC_LOG=%s",path))fd=$fopen(path,"w");
  if($value$plusargs("WEIGHT_START=%h",wb))begin end
  if($value$plusargs("WEIGHT_END=%h",we))begin end
  for(integer i=0;i<256;i++)begin beats[i]=0;weight_src[i]=0;end
 end
 always @(posedge clock) if(!reset) begin
  if(cmd_valid && cmd_ready && funct==126 && rs1==1)active=1;
  if(active)begin
   if(av && !ar)a_stalls++;
   if(dv && !dr)d_stalls++;
   if(pending>0 && !(dv&&dr&&dop==1&&weight_src[dsource]))weight_wait_cycles++;
   if(av&&ar)begin
    if(opcode==4)begin
     get_requests++;get_bytes+=(64'd1<<size);beats[source]=(1<<size)/8;if(beats[source]==0)beats[source]=1;
     weight_src[source]=(address>=wb && address<we);
     if(weight_src[source])begin weight_requests++;weight_bytes+=(64'd1<<size);pending++;end
    end else if(opcode==0 || opcode==1)begin put_beats++;put_mask_bytes+=$countones(mask);end
   end
   if(dv&&dr&&dop==1)begin
    read_d_bytes+=8;beats[dsource]--;
    if(beats[dsource]==0 && weight_src[dsource])begin pending--;weight_src[dsource]=0;end
   end
   if(cmd_valid&&cmd_ready&&funct==126&&rs1==4)begin
    active=0;
    if(fd)begin
     $fwrite(fd,"get_requests=%0d get_bytes=%0d weight_requests=%0d weight_bytes=%0d read_d_bytes=%0d put_beats=%0d put_mask_bytes=%0d a_stalls=%0d d_stalls=%0d weight_outstanding_no_response_cycles=%0d\n",get_requests,get_bytes,weight_requests,weight_bytes,read_d_bytes,put_beats,put_mask_bytes,a_stalls,d_stalls,weight_wait_cycles);
     $fclose(fd);fd=0;
    end
   end
  end
 end
endmodule
bind Gemmini Traffic traffic(.clock(clock),.reset(reset),.cmd_valid(io_cmd_valid),.cmd_ready(io_cmd_ready),.funct(io_cmd_bits_inst_funct),.rs1(io_cmd_bits_rs1),
 .av(auto_spad_id_out_a_valid),.ar(auto_spad_id_out_a_ready),.opcode(auto_spad_id_out_a_bits_opcode),.size(auto_spad_id_out_a_bits_size),.address(auto_spad_id_out_a_bits_address),.source(auto_spad_id_out_a_bits_source),.mask(auto_spad_id_out_a_bits_mask),
 .dv(auto_spad_id_out_d_valid),.dr(auto_spad_id_out_d_ready),.dop(auto_spad_id_out_d_bits_opcode),.dsource(auto_spad_id_out_d_bits_source));
