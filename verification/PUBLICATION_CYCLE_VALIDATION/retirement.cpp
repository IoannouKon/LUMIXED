#include <cstdio>
#include <cstdlib>
#include <cstdint>
extern "C" void rounded_accuracy_retire(unsigned row, unsigned column, unsigned first,
 unsigned delta, unsigned scale, unsigned actual, unsigned cycle) {
 static FILE *f = nullptr;
 if (!f) {
   const char *p = std::getenv("LUMIXED_TRACE_PATH");
   if (!p) { std::fprintf(stderr,"Missing LUMIXED_TRACE_PATH\\n"); std::abort(); }
   f=std::fopen(p,"wb"); if(!f) std::abort();
   static char buffer[1<<20]; std::setvbuf(f,buffer,_IOFBF,sizeof(buffer));
 }
 uint32_t record[7]={row,column,first,delta,scale,actual,cycle};
 if(std::fwrite(record,sizeof(record),1,f)!=1) std::abort();
}
