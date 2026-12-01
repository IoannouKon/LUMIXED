# Exact integer IEEE FP32 RNE reference, independent of RTL/HardFloat.
import struct
from reference import fp_fixed,fixed_to_fp32_bits
QNAN=0x7fc00000
def finite(x):return (x&0x7f800000)!=0x7f800000
def nan(x):return (x&0x7fffffff)>0x7f800000
def inf(x):return (x&0x7fffffff)==0x7f800000
def zero(x):return (x&0x7fffffff)==0
def add(a,b):
 if nan(a) or nan(b):return QNAN
 if inf(a) or inf(b):
  if inf(a) and inf(b) and ((a^b)>>31):return QNAN
  return a if inf(a) else b
 value=fp_fixed(a,32)+fp_fixed(b,32)
 if value==0:return 0x80000000 if zero(a) and zero(b) and (a&b&0x80000000) else 0
 return fixed_to_fp32_bits(value,149)
def fma(a,b,c):
 if nan(a) or nan(b) or nan(c):return QNAN
 sign=(a^b)&0x80000000
 if (inf(a) and zero(b)) or (zero(a) and inf(b)):return QNAN
 if inf(a) or inf(b):
  if inf(c) and ((c^sign)&0x80000000):return QNAN
  return sign|0x7f800000
 if inf(c):return c
 product=fp_fixed(a,32)*fp_fixed(b,32)
 value=product+(fp_fixed(c,32)<<149)
 if value==0:
  return 0x80000000 if product==0 and zero(c) and sign and (c&0x80000000) else 0
 return fixed_to_fp32_bits(value,298)
