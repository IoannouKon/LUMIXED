from common import *
from data import pack,unpack
import numpy as np
out=[]
for b in [2,4,8]:
 for n in [1,2,3,4,7,8,15,16,31,32,33,65]:
  w=np.array([i%(1<<b)-(1<<(b-1)) for i in range(257*n)],dtype=np.int8).reshape(257,n)
  raw=pack(w,b);assert len(raw)==257*((n*b+7)//8)
  assert np.array_equal(unpack(raw,257,n,b),w)
  # Independent scalar decoder; does not share the NumPy unpacker's indexing.
  stride=(n*b+7)//8
  assert all(((raw[k*stride+j*b//8]>>(j*b%8))&((1<<b)-1))==int(w[k,j])% (1<<b) for k in range(257) for j in range(n))
  out.append(dict(bits=b,K=257,N=n,bytes=len(raw),padding_bits=8*len(raw)-257*n*b,result='PASS'))
save(E/'packing_validation.json',out);print('PACKING_PASS',len(out))
