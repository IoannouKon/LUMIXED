#include "VFPIntMac.h"
#include <cstdio>
#include <cstdint>
int main(int argc,char **argv){
 VFPIntMac dut; unsigned x,w,p,e;unsigned long tested=0,fail=0;
 FILE *f=fopen(argv[1],"r");if(!f)return 2;
 while(fscanf(f,"%x %x %x %x",&x,&w,&p,&e)==4){
  dut.io_activation=x;dut.io_weight=w;dut.io_partial=p;dut.eval();
  unsigned got=dut.io_result;bool nan=((e&0x7fffffff)>0x7f800000);
  bool ok=nan?((got&0x7fffffff)>0x7f800000):(got==e);
  if(!ok){if(fail<16)printf("FAIL x=%08x w=%02x p=%08x expected=%08x got=%08x\n",x,w,p,e,got);fail++;}tested++;
 }fclose(f);printf("MAC_UNIT tested=%lu failed=%lu\n",tested,fail);return fail?1:0;
}
