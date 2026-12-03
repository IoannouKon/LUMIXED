#include <cstdio>
#include <cstdlib>
#include <cstdint>
#include <cstring>
#include <cmath>
#include <cfenv>
#include <limits>
#include <vector>
#include <xmmintrin.h>
static float from(uint32_t x){float f;std::memcpy(&f,&x,4);return f;}
static uint32_t bits(float f){uint32_t x;std::memcpy(&x,&f,4);return x;}
static bool isnanbits(uint32_t x){return (x&0x7fffffff)>0x7f800000;}
static uint32_t evaluate(uint32_t a,uint32_t b,uint32_t c,bool fused){
 if(fused)return bits(::fmaf(from(a),from(b),from(c)));
 volatile float x=from(a)+from(c);return bits(x);
}
int main(int argc,char **argv){
 static_assert(sizeof(float)==4 && std::numeric_limits<float>::is_iec559,"IEEE binary32 required");
 if(std::fesetround(FE_TONEAREST))return 10;
 unsigned csr=_mm_getcsr();csr &= ~((1u<<15)|(1u<<6));_mm_setcsr(csr); // FTZ/DAZ off.
 if(argc==4 && !std::strcmp(argv[1],"--ops")){
  FILE *f=std::fopen(argv[2],"rb"),*out=std::fopen(argv[3],"wb");if(!f||!out)return 11;
  uint32_t r[4];while(std::fread(r,sizeof(r),1,f)==1){uint32_t v=evaluate(r[1],r[2],r[3],r[0]);std::fwrite(&v,4,1,out);}
  std::fclose(f);std::fclose(out);return 0;
 }
 if(argc!=6)return 2;
 FILE *f=std::fopen(argv[1],"rb"),*out=std::fopen(argv[2],"wb");if(!f||!out)return 3;
 unsigned rows=std::atoi(argv[3]),cols=std::atoi(argv[4]);bool fused=std::atoi(argv[5]);
 std::vector<uint32_t> state(rows*cols,0);std::vector<unsigned> counts(rows*cols,0);
 uint32_t rec[7];unsigned long long steps=0,bad=0,nan_payload=0,uninitialized=0;
 while(std::fread(rec,sizeof(rec),1,f)==1){
  if(rec[0]>=rows||rec[1]>=cols)return 4;
  unsigned idx=rec[0]*cols+rec[1];if(!counts[idx]&&!rec[2])++uninitialized;
  uint32_t previous=rec[2]?0:state[idx];
  uint32_t expected=(fused&&rec[2])?0:evaluate(rec[3],rec[4],previous,fused);
  if(expected!=rec[5]){
   if(isnanbits(expected)&&isnanbits(rec[5]))++nan_payload;
   else {++bad;if(bad<=10)std::fprintf(stderr,"STEP_MISMATCH row=%u col=%u cycle=%u delta=%08x scale=%08x previous=%08x expected=%08x actual=%08x\n",
     rec[0],rec[1],rec[6],rec[3],rec[4],previous,expected,rec[5]);}
  }
  state[idx]=expected;++counts[idx];++steps;
 }
 if(!std::feof(f))return 5;std::fclose(f);
 unsigned missing=0;for(auto c:counts)missing+=!c;
 std::fwrite(state.data(),4,state.size(),out);std::fclose(out);
 std::printf("{\"retirement_steps\":%llu,\"arithmetic_bit_mismatches\":%llu,\"nan_payload_differences\":%llu,\"uninitialized_output_updates\":%llu,\"missing_output_states\":%u}\n",steps,bad,nan_payload,uninitialized,missing);
 return bad||uninitialized||missing?6:0;
}
