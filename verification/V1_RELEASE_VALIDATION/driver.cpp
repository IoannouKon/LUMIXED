#include "VRelease.h"
#include "verilated.h"
#include <cstdint>
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <deque>
#include <vector>
#include <fstream>
#include <stdexcept>
#include <string>
extern "C" void release_trace_begin(const char*);
extern "C" void release_trace_end();
struct Region{uint32_t base;std::vector<uint8_t> data;};
static std::vector<uint8_t> load(const std::string&p){std::ifstream f(p,std::ios::binary);if(!f)throw std::runtime_error("Missing input "+p);return {std::istreambuf_iterator<char>(f),{}};}
int main(int argc,char**argv){
 if(argc!=3)return 2; // case directory, scaled flag
 VerilatedContext context;context.randReset(0);context.commandArgs(argc,argv);VRelease dut(&context);
 const uint32_t X=0x100000,WT=0x1000000,S=0x2000000,O=0x3000008;
 unsigned R=3,K=2081,N=5,YS=4;bool scaled=std::atoi(argv[2]);
 struct Response{uint64_t due;unsigned source;uint64_t data;};std::deque<Response>pending;std::vector<Region>memory;
 uint64_t cycle=0;unsigned stores=0,writeBytes=0,scaleGets=0;dut.io_resp_ready=1;dut.io_cmd_valid=0;dut.auto_tl_out_a_ready=0;dut.auto_tl_out_d_valid=0;
 auto region=[&](uint32_t a)->Region&{for(auto&m:memory)if(a>=m.base&&uint64_t(a)+8<=uint64_t(m.base)+m.data.size())return m;throw std::runtime_error("DMA outside bounded memory "+std::to_string(a));};
 auto tick=[&](){
  if(cycle>10000000)throw std::runtime_error("Controller timeout");
  dut.clock=0;dut.auto_tl_out_a_ready=(cycle%7!=2&&cycle%11!=3);dut.io_resp_ready=(cycle%5!=1);
  dut.auto_tl_out_d_valid=!pending.empty()&&pending.front().due<=cycle;
  if(dut.auto_tl_out_d_valid){dut.auto_tl_out_d_bits_source=pending.front().source;dut.auto_tl_out_d_bits_data=pending.front().data;}
  dut.eval();bool a=dut.auto_tl_out_a_valid&&dut.auto_tl_out_a_ready;bool response=dut.auto_tl_out_d_valid;
  unsigned op=dut.auto_tl_out_a_bits_opcode,id=dut.auto_tl_out_a_bits_source,mask=dut.auto_tl_out_a_bits_mask;
  uint32_t addr=dut.auto_tl_out_a_bits_address;uint64_t data=dut.auto_tl_out_a_bits_data;bool ready=dut.io_cmd_ready;
  dut.clock=1;context.timeInc(5);dut.eval();if(response)pending.pop_front();
  if(a){auto&m=region(addr);auto p=m.data.data()+addr-m.base;uint64_t returned=0;
   if(op==4){std::memcpy(&returned,p,8);if(m.base==S)scaleGets++;}
   else if(op==0||op==1){if(m.base!=O-8)throw std::runtime_error("Non-output DMA write");for(unsigned b=0;b<8;b++)if(mask&(1u<<b)){p[b]=(data>>(b*8))&255;writeBytes++;}stores++;}
   else throw std::runtime_error("Unexpected TileLink opcode");
   pending.push_back({cycle+6+(cycle%3),id,returned});}
  dut.clock=0;context.timeInc(5);dut.eval();cycle++;if(context.gotFinish())throw std::runtime_error("RTL assertion/finish");return ready;
 };
 try{
  dut.reset=1;for(int i=0;i<6;i++)tick();dut.reset=0;for(int i=0;i<3;i++)tick();
  unsigned index=0;
  for(unsigned W:{8u,4u,2u}){
   unsigned G=scaled?(W==8?32:W==4?64:128):0;
   std::string dir=std::string(argv[1])+"/W"+std::to_string(W);
   memory={{X,load(dir+"/input.bin")},{WT,load(dir+"/weights.bin")},{S,scaled?load(dir+"/scales.bin"):std::vector<uint8_t>(8)},{O-8,std::vector<uint8_t>(8+R*N*4+8)}};
   for(auto&m:memory)while(m.data.size()%8)m.data.push_back(0);
   auto&o=memory[3].data;for(size_t i=0;i+4<=o.size();i+=4){uint32_t v=0x0badc0de;std::memcpy(o.data()+i,&v,4);}
   release_trace_begin((dir+"/retirement.bin").c_str());uint64_t begin=cycle;stores=writeBytes=scaleGets=0;
   auto command=[&](unsigned funct,uint64_t a,uint64_t b){dut.io_cmd_valid=1;dut.io_cmd_bits_inst_funct=funct;dut.io_cmd_bits_rs1=a;dut.io_cmd_bits_rs2=b;dut.io_cmd_bits_inst_opcode=0x0b;dut.io_cmd_bits_inst_xs1=1;dut.io_cmd_bits_inst_xs2=1;dut.io_cmd_bits_inst_xd=0;while(!tick()){}dut.io_cmd_valid=0;};
   unsigned slice=8*4*(1u<<(8-W)),weightSlice=slice/(8/W),windows=(K+slice-1)/slice;
   command(0,X,WT);command(1,O,N);command(2,uint64_t(K)|(uint64_t(R)<<32),uint64_t(YS)|(uint64_t((R+YS-1)/YS)<<32));
   command(3,uint64_t(slice)|(uint64_t(weightSlice)<<16)|(uint64_t(windows)<<32)|(uint64_t(32)<<48)|(uint64_t(W)<<54),G);
   command(4,G?S:0,0);command(5,0,0);for(int i=0;i<20;i++)tick();while(dut.io_busy||!pending.empty())tick();for(int i=0;i<5;i++)tick();
   release_trace_end();if(!pending.empty())throw std::runtime_error("Undrained DMA responses");
   uint32_t guards[4];std::memcpy(guards,o.data(),8);std::memcpy(guards+2,o.data()+8+R*N*4,8);for(auto v:guards)if(v!=0x0badc0de)throw std::runtime_error("Output guard damaged");
   if(writeBytes!=R*N*4)throw std::runtime_error("Unexpected output DMA byte count");if(!scaled&&scaleGets)throw std::runtime_error("Scale DMA in OFF mode");if(scaled&&!scaleGets)throw std::runtime_error("Missing scale DMA");
   std::ofstream out(dir+"/output.bin",std::ios::binary);out.write((char*)o.data()+8,R*N*4);out.close();
   std::ofstream meta(dir+"/execution.json");meta<<"{\"result\":\"PASS\",\"job\":"<<index++<<",\"W\":"<<W<<",\"G\":"<<G<<",\"reset_count\":1,\"consecutive_without_reset\":true,\"guards\":\"PASS\",\"cycles\":"<<cycle-begin<<",\"stores\":"<<stores<<",\"write_bytes\":"<<writeBytes<<",\"scale_get_requests\":"<<scaleGets<<",\"backpressure\":true}";
   std::printf("W%u G%u COMPLETE cycles=%llu guards=PASS reset_count=1\n",W,G,(unsigned long long)(cycle-begin));std::fflush(stdout);
  }
  dut.final();return 0;
 }catch(const std::exception&e){release_trace_end();std::fprintf(stderr,"DRIVER_ERROR %s\n",e.what());return 1;}
}
