
#include <cstdio>
#include <cstdlib>
#include <cstdint>
#include <cstring>
#include <cmath>
#include <cfenv>
#include <vector>
#include <limits>
#include <xmmintrin.h>
template<class T> std::vector<T> load(const char*p){FILE*f=fopen(p,"rb");if(!f)exit(3);fseek(f,0,SEEK_END);long n=ftell(f);rewind(f);std::vector<T>v(n/sizeof(T));if(fread(v.data(),sizeof(T),v.size(),f)!=v.size())exit(4);fclose(f);return v;}
float half(uint16_t h){int e=(h>>10)&31,m=h&1023;float v=e?std::ldexp(float(1024+m),e-25):std::ldexp(float(m),-24);return h&32768?-v:v;}
int main(int ac,char**av){
 if(ac!=10)return 2;
 static_assert(std::numeric_limits<float>::is_iec559,"FP32");
 fesetround(FE_TONEAREST);_mm_setcsr(_mm_getcsr()&~((1u<<15)|(1u<<6)));
 auto x=load<float>(av[1]);auto w=load<uint8_t>(av[2]);
 int R=atoi(av[4]),K=atoi(av[5]),N=atoi(av[6]),B=atoi(av[7]),G=atoi(av[8]);
 auto s=G?load<uint16_t>(av[3]):std::vector<uint16_t>();
 std::vector<float>o(3*R*N);
 for(int y=0;y<R;y++)for(int n=0;n<N;n++){
  float a=0,b=0,c=0,sub=0;
  for(int k=0;k<K;k++){
   int i=n*K+k,v=(w[i/(8/B)]>>((i%(8/B))*B))&((1<<B)-1);
   if(v&(1<<(B-1)))v-=1<<B;
   float scale=G?half(s[(k/G)*N+n]):1;
   volatile float dw=float(v)*scale;
   volatile float prod=x[y*K+k]*dw;
   a=a+prod;b=::fmaf(x[y*K+k],dw,b);
   sub=::fmaf(x[y*K+k],float(v),sub);
   if(!G||k%G==G-1||k==K-1){c=::fmaf(sub,scale,c);sub=0;}
  }
  int i=y*N+n;o[i]=a;o[R*N+i]=b;o[2*R*N+i]=c;
 }
 FILE*f=fopen(av[9],"wb");if(!f)return 5;fwrite(o.data(),4,o.size(),f);fclose(f);
}
