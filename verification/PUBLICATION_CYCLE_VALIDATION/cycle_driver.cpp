#include "VAccuracy.h"
#include "verilated.h"
#include "VAccuracy___024root.h"
#include "model_signals.h"
#include <cstdint>
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <deque>
#include <vector>
#include <fstream>
#include <stdexcept>
struct Region{uint32_t base;std::vector<uint8_t> data;};
static std::vector<uint8_t> load(const char *p){std::ifstream f(p,std::ios::binary);if(!f)throw std::runtime_error("Missing input");return {std::istreambuf_iterator<char>(f),{}};}
int main(int argc,char **argv){
 if(argc!=12)return 2;
 // R,K,N,W,B,RF,YS,G,input,weights,scales-or-dash
 unsigned R=std::atoi(argv[1]),K=std::atoi(argv[2]),N=std::atoi(argv[3]),W=std::atoi(argv[4]);
 unsigned B=std::atoi(argv[5]),RF=std::atoi(argv[6]),YS=std::atoi(argv[7]),G=std::atoi(argv[8]);
 VerilatedContext context;context.randReset(0);context.commandArgs(argc,argv);
 VAccuracy dut(&context);
 FILE *wave=nullptr; if(const char *p=std::getenv("CYCLE_VCD"))wave=std::fopen(p,"wb");
 if(wave)std::fprintf(wave,"$timescale 1ns $end\n$scope module controller $end\n$var wire 3 ! state $end\n$var wire 1 %c pending $end\n$var wire 1 # selection_valid $end\n$var wire 16 $ k_window $end\n$upscope $end\n$enddefinitions $end\n",34);
 const uint32_t X=0x00100000,WT=0x01000000,S=0x02000000,O=0x03000008;
 std::vector<Region> memory={{X,load(argv[9])},{WT,load(argv[10])},{S,G?load(argv[11]):std::vector<uint8_t>(8)},{O-8,std::vector<uint8_t>(R*N*4+16)}};
 for(auto &m:memory)while(m.data.size()%8)m.data.push_back(0);
 for(size_t i=0;i<memory[3].data.size();i+=4){uint32_t guard=0x0badc0de;std::memcpy(memory[3].data.data()+i,&guard,4);}
 auto region=[&](uint32_t a)->Region&{for(auto &m:memory)if(a>=m.base&&uint64_t(a)+8<=uint64_t(m.base)+m.data.size())return m;throw std::runtime_error("DMA address outside input/output regions");};
 struct Response{uint64_t due;unsigned source;uint64_t data;};
 std::deque<Response> pending;uint64_t cycle=0;unsigned stores=0;
 dut.io_resp_ready=1;dut.auto_tl_out_a_ready=1;
 auto tick=[&](){
  if(cycle>100000000)throw std::runtime_error("Controller timeout");
  dut.clock=0;dut.auto_tl_out_a_ready=1;dut.auto_tl_out_d_valid=!pending.empty()&&pending.front().due<=cycle;
  if(dut.auto_tl_out_d_valid){dut.auto_tl_out_d_bits_source=pending.front().source;dut.auto_tl_out_d_bits_data=pending.front().data;}
  dut.eval();
  bool a=dut.auto_tl_out_a_valid&&dut.auto_tl_out_a_ready;
  bool response=dut.auto_tl_out_d_valid;
  unsigned op=dut.auto_tl_out_a_bits_opcode,id=dut.auto_tl_out_a_bits_source,mask=dut.auto_tl_out_a_bits_mask;
  uint32_t addr=dut.auto_tl_out_a_bits_address;uint64_t data=dut.auto_tl_out_a_bits_data;
  bool ready=dut.io_cmd_ready;
  if(wave)sample_wave(wave,cycle,dut);
  dut.clock=1;context.timeInc(5);dut.eval();
  if(response)pending.pop_front();
  if(a){
   auto &m=region(addr);auto p=m.data.data()+addr-m.base;uint64_t returned=0;
   if(op==4)std::memcpy(&returned,p,8);
   else if(op==0||op==1){
    if(m.base!=O-8)throw std::runtime_error("Unexpected non-output DMA write");
    for(unsigned i=0;i<8;i++)if(mask&(1u<<i))p[i]=(data>>(i*8))&255;
    ++stores;
   }else throw std::runtime_error("Unsupported TileLink opcode");
   pending.push_back({cycle+6,id,returned});
  }
  dut.clock=0;context.timeInc(5);dut.eval();++cycle;
  if(context.gotFinish())throw std::runtime_error("RTL stopped/asserted");
  return ready;
 };
 try{
  dut.reset=1;for(int i=0;i<6;i++)tick();dut.reset=0;for(int i=0;i<3;i++)tick();
  auto command=[&](unsigned funct,uint64_t a,uint64_t b){
   dut.io_cmd_valid=1;dut.io_cmd_bits_inst_funct=funct;dut.io_cmd_bits_rs1=a;dut.io_cmd_bits_rs2=b;
   dut.io_cmd_bits_inst_opcode=0x0b;dut.io_cmd_bits_inst_xs1=1;dut.io_cmd_bits_inst_xs2=1;dut.io_cmd_bits_inst_xd=0;
   std::fprintf(stderr,"ROCC funct=%u rs1=%016llx rs2=%016llx\n",funct,(unsigned long long)a,(unsigned long long)b);
   while(!tick()){}dut.io_cmd_valid=0;
  };
  unsigned slice=B*RF*(1u<<(8-W)),weightSlice=slice/(8/W),windows=(K+slice-1)/slice;
  command(0,X,WT);command(1,O,N);command(2,uint64_t(K)|(uint64_t(R)<<32),uint64_t(YS)|(uint64_t((R+YS-1)/YS)<<32));
  command(3,uint64_t(slice)|(uint64_t(weightSlice)<<16)|(uint64_t(windows)<<32)|(uint64_t(32)<<48)|(uint64_t(W)<<54),G);
  command(4,G?S:0,0);command(5,0,0);
  // io_cmd_ready acknowledges enqueue into the RoCC command queue, not completion.
  for(int i=0;i<20;i++)tick();
  while(dut.io_busy || !pending.empty())tick();
  for(int i=0;i<3;i++)tick();
  if(!pending.empty())throw std::runtime_error("DMA responses not drained");
  uint32_t before[2],after[2];auto &o=memory[3].data;
  std::memcpy(before,o.data(),8);std::memcpy(after,o.data()+8+R*N*4,8);
  bool guards=before[0]==0x0badc0de&&before[1]==0x0badc0de&&after[0]==0x0badc0de&&after[1]==0x0badc0de;
  std::printf("DIRECT_TL ordered_latency=6 cycles=%llu stores=%u\n",(unsigned long long)cycle,stores);
  auto *root=dut.rootp;
  std::printf("BENCH_CYCLES load_x=%llu generate_brams=%llu load_w=%llu select_accumulate=%llu store_o=%llu load_w_and_select=%llu total=%llu\n",
   (unsigned long long)root->LUMIXEDExample__DOT__PC_loadX,
   (unsigned long long)root->LUMIXEDExample__DOT__PC_Generate,
   (unsigned long long)root->LUMIXEDExample__DOT__PC_loadW,
   (unsigned long long)root->LUMIXEDExample__DOT__PC_Select,
   (unsigned long long)root->LUMIXEDExample__DOT__PC_storeO,
   (unsigned long long)root->LUMIXEDExample__DOT__PC_loadW_and_Select,
   (unsigned long long)(root->LUMIXEDExample__DOT__PC_loadX+root->LUMIXEDExample__DOT__PC_Generate+root->LUMIXEDExample__DOT__PC_loadW_and_Select+root->LUMIXEDExample__DOT__PC_storeO));
  std::printf("BENCH_GUARDS %s\n",guards?"PASS":"FAIL");
  std::printf("BENCH_BINARY %u\n",R*N*4);std::fwrite(o.data()+8,1,R*N*4,stdout);
  std::printf("\nBENCH_END\n");dut.final();return guards?0:5;
 }catch(const std::exception &e){std::fprintf(stderr,"DRIVER_ERROR %s\n",e.what());return 1;}
}
