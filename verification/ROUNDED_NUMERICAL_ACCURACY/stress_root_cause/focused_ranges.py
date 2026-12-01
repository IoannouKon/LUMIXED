#!/usr/bin/env python3
"""Six focused rescaled-cancellation tests, reusing existing simulators."""
import sys,struct
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent.parent))
import common as c,run,direct_run
from data import exact_dataset
from verify_partials import verify
D=c.ROOT/"stress_root_cause"
# Preserve the original campaign CSV; all new evidence has its own suite.
run.table=lambda:None
def bits(v):return struct.unpack("<I",struct.pack("<f",v))[0]
def main():
 config=(8,4,4,8)
 for mode in ["unscaled","scaled"]:
  sim=c.ROOT/f"build/B8_RF4_YS4_{mode}/direct/obj/VAccuracy"
  assert sim.exists(),sim
  for precision in [8,4,2]:
   g=(64 if precision==2 else 32) if mode=="scaled" else 0
   factors=[1,-1,0.5,2]
   x=[bits(factor*(1 if j%96<32 else 2.**-24 if j%96<64 else -1)) for factor in factors for j in range(384)]
   w=[0 if col==0 else 1 if col%2 else -1 for col in range(8) for j in range(384)]
   scale={8:0x1400,4:0x2400,2:0xb000}[precision] # 2^-10, 2^-6, -2^-3.
   sc=[scale]*((384//g)*8) if g else []
   ds,meta=exact_dataset(D/f"datasets/unit_cancel_W{precision}_G{g}",x,w,sc,4,384,8,precision,g,"adversarial_cancellation_within_captured_scalar_ranges")
   result=direct_run.execute(config,mode,precision,"unit_cancellation",ds,meta,"stress_root_cause",sim)
   assert result["result"]=="COMPLETE",result
   folder=c.ROOT/"runs/stress_root_cause"/f"B8_RF4_YS4_ID8_{mode}_W{precision}_unit_cancellation"
   assert verify(folder)["delta_scale_multiset_match"]
 print("SIX FOCUSED CASES COMPLETE")
if __name__=="__main__":main()
