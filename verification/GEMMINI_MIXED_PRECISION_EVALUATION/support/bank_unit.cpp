#include "VBankProbe.h"
#include <cstdio>
#include <cstdint>
#include <cstdlib>
static VBankProbe d;
static void edge(){d.clock=0;d.eval();d.clock=1;d.eval();}
static void write(bool packed,const uint32_t *a,unsigned mask=65535){d.we=1;d.pw=packed;d.wa=0;d.rv=0;d.wm=mask;for(int i=0;i<4;i++)d.wd[i]=a[i];edge();d.we=0;}
static void read(const uint32_t*a){d.rv=1;d.ra=0;d.rr=0;d.clock=0;d.eval();if(!d.ar){puts("NO_READY");exit(2);}edge();d.rv=0;for(int t=0;t<4;t++){d.clock=0;d.eval();if(!d.ov){puts("NO_VALID");exit(3);}for(int i=0;i<4;i++)if(d.rd[i]!=a[i]){printf("BAD %d got=%x expected=%x\n",i,d.rd[i],a[i]);exit(4);}if(t==3)d.rr=1;edge();}d.rr=0;}
int main(){d.reset=1;d.we=0;d.rv=0;d.rr=0;edge();edge();d.reset=0;uint32_t a[4];for(int w=-(1<<(WBITS-1));w<(1<<(WBITS-1));w++){for(int i=0;i<4;i++)a[i]=(uint32_t)w;write(true,a);read(a);for(int i=0;i<4;i++)a[i]=0x3f800001+i;write(false,a);read(a);}for(int i=0;i<4;i++)a[i]=1;write(true,a);uint32_t b[4]={0xffffffff,0xfffffffe,1,1};write(true,b,255);read(b);puts("BANK_PASS");return 0;}
