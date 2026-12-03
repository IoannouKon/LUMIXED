#include <cstdio>
#include <cstdlib>
#include <cstdint>
static FILE*trace=nullptr;
extern "C" void release_trace_begin(const char*p){if(trace)std::fclose(trace);trace=std::fopen(p,"wb");if(!trace)std::abort();}
extern "C" void release_trace_end(){if(trace){std::fclose(trace);trace=nullptr;}}
extern "C" void rounded_accuracy_retire(unsigned row,unsigned col,unsigned first,unsigned delta,unsigned scale,unsigned actual,unsigned cycle){
 if(!trace){std::fprintf(stderr,"Unexpected retirement outside active job\n");std::abort();}uint32_t rec[7]={row,col,first,delta,scale,actual,cycle};if(std::fwrite(rec,sizeof(rec),1,trace)!=1)std::abort();
}
