#!/usr/bin/env python3
import random,struct,json
from pathlib import Path
import common as c
from arithmetic import add,fma,nan
from run import host_replay
from metrics import metrics,np
def main():
 rng=random.Random(912341)
 edge=[0,0x80000000,1,0x80000001,0x7fffff,0x800000,0x3f800000,0xbf800000,0x7f7fffff,0xff7fffff,0x7f800000,0xff800000,0x7fc00000]
 records=[];expected=[]
 for i in range(12000):
  a,b,d=[rng.choice(edge) if i%3==0 else rng.getrandbits(32) for _ in range(3)]
  op=i%2;records.append((op,a,b,d));expected.append(fma(a,b,d) if op else add(a,d))
 folder=c.ROOT/"cache/selftest";folder.mkdir(parents=True,exist_ok=True)
 (folder/"ops.bin").write_bytes(b"".join(struct.pack("<4I",*r) for r in records))
 c.run([host_replay(),"--ops",folder/"ops.bin",folder/"results.bin"],folder,folder/"test.log")
 actual=struct.unpack("<"+"I"*len(records),(folder/"results.bin").read_bytes())
 bad=[i for i,(a,b) in enumerate(zip(actual,expected)) if a!=b and not(nan(a) and nan(b))]
 assert not bad,[(i,hex(actual[i]),hex(expected[i]),records[i]) for i in bad[:5]]
 # Analytical metric checks: signed zeros, one ULP difference and exact zero references.
 np.array([0x80000000,0x3f800001,0x40000000],dtype="<u4").tofile(folder/"actual.bin")
 np.array([0,0x3f800000,0x40000000],dtype="<u4").tofile(folder/"reference.bin")
 result,_=metrics(folder/"actual.bin",folder/"reference.bin")
 assert result["bit_exact_matches"]==1 and result["ulp_max"]==1 and result["zero_reference_count"]==1
 np.array([0x7fc00000,0],dtype="<u4").tofile(folder/"actual.bin")
 np.array([0,0],dtype="<u4").tofile(folder/"reference.bin")
 z,_=metrics(folder/"actual.bin",folder/"reference.bin")
 assert z["zero_reference_count"]==2 and z["near_zero_unexpected_nonfinite"]==1
 c.save(c.ROOT/"selftest_results.json",dict(ieee_operator_cases=len(records),finite_or_class_mismatches=len(bad),metrics_tests="PASS",rounding="FE_TONEAREST",FTZ=False,DAZ=False,reference="Independent arbitrary-precision Python vs host IEEE float add/fmaf; NaN payload differences excluded"))
 print("SELFTEST PASS: 12000 independent FP32 add/FMA cases and metric edge cases",flush=True)
if __name__=="__main__":main()
