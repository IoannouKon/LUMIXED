#include <stdint.h>
#include <stddef.h>
#include <stdarg.h>
extern volatile uint64_t tohost,fromhost;
static volatile uint64_t request[8] __attribute__((aligned(64)));
long _write(int fd,const void *buffer,size_t bytes) {
 request[0]=64;request[1]=fd;request[2]=(uintptr_t)buffer;request[3]=bytes;
 asm volatile("fence":::"memory");tohost=(uintptr_t)request;
 while(!fromhost){} fromhost=0;asm volatile("fence":::"memory");return request[0];
}
static void str(const char*s){size_t n=0;while(s[n])n++;_write(1,s,n);}
int printf(const char *fmt,...) {
 va_list ap;va_start(ap,fmt);const char*start=fmt;
 while(*fmt){if(*fmt!='%'){fmt++;continue;}if(fmt>start)_write(1,start,fmt-start);fmt++;int islong=0;if(*fmt=='l'){islong=1;fmt++;}
 if(*fmt=='s')str(va_arg(ap,const char*));
 else if(*fmt=='u'||*fmt=='d'){unsigned long v=islong?va_arg(ap,unsigned long):(unsigned long)va_arg(ap,unsigned);char b[32];size_t n=0;do{b[n++]=(char)('0'+v%10);v/=10;}while(v);char c[32];for(size_t i=0;i<n;i++)c[i]=b[n-1-i];_write(1,c,n);}
 else _write(1,fmt,1);
 if(*fmt)fmt++;start=fmt;
 }if(fmt>start)_write(1,start,fmt-start);va_end(ap);return 0;
}
void __assert_func(const char*f,int line,const char*fn,const char*msg){str("GEMMINI_ASSERT_FAIL ");str(msg);tohost=3;for(;;){}}
void*memset(void*p,int v,size_t n){unsigned char*q=p;while(n--)*q++=v;return p;}
void*memcpy(void*d,const void*s,size_t n){unsigned char*p=d;const unsigned char*q=s;while(n--)*p++=*q++;return d;}
