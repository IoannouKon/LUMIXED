#!/usr/bin/env python3
"""Postprocess saved evidence only: no RTL/Verilator reruns."""
import csv,json,struct,gzip,collections,subprocess,math
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent.parent))
import common as c
import arithmetic as a
from reference import fp_fixed,fixed_to_fp32_bits
from metrics import np,metrics
D=c.ROOT/"stress_root_cause"
def savecsv(name,rows):
 if not rows:return
 keys=list(dict.fromkeys(k for r in rows for k in r))
 with (D/name).open("w") as f:
  w=csv.DictWriter(f,fieldnames=keys);w.writeheader();w.writerows(rows)
def hx(v):return f"{int(v):08x}"
def value(v):return float(struct.unpack("<f",struct.pack("<I",int(v)))[0])
def kind(v):return "nan" if a.nan(v) else "inf" if a.inf(v) else "zero" if a.zero(v) else "finite"
def bitsfile(p):return np.fromfile(p,dtype="<u4")
def unpack_weights(folder,m,bits):
 b=np.fromfile(folder/"weights.bin",dtype=np.uint8);out=np.empty(m["K"]*m["N"],dtype=np.int64)
 for i in range(8//bits):
  v=((b>>(i*bits))&((1<<bits)-1)).astype(np.int64);out[i::8//bits]=np.where(v&(1<<(bits-1)),v-(1<<bits),v)
 return out.reshape(m["N"],m["K"])
def classify(delta,scale,previous,scaled):
 if a.nan(delta) or (scaled and a.nan(scale)) or a.nan(previous):return "NaN_propagation"
 if scaled and ((a.inf(delta) and a.zero(scale)) or (a.zero(delta) and a.inf(scale))):return "invalid_zero_times_infinity"
 if scaled:
  ps=(delta^scale)&0x80000000
  if (a.inf(delta) or a.inf(scale)) and a.inf(previous) and ((ps^previous)&0x80000000):return "invalid_opposite_infinities_FMA"
 else:
  if a.inf(delta) and a.inf(previous) and ((delta^previous)&0x80000000):return "invalid_opposite_infinities_ADD"
 return "other"
def main():
 exe=D/"conventional"
 cmd=["g++","-O2","-std=c++17","-ffp-contract=off","-fno-fast-math",str(D/"conventional.cpp"),"-o",str(exe)]
 subprocess.run(cmd,check=True,capture_output=True);c.save(D/"compile.command.json",cmd)
 cases=[];nanrows=[];traces=[];conventional=[];ranges=[];overflow_inventory=[];stats=collections.Counter()
 for path in sorted((c.ROOT/"runs").glob("*/*/result.json")):
  row=json.loads(path.read_text())
  if row["suite"] not in ["stress","realistic","stress_root_cause"]:continue
  f=path.parent;m=row["metadata"];bits=row["precision"];scaled=row["mode"]=="scaled"
  actual=bitsfile(f/"output.bin");ref=bitsfile(f/"expected.bin")
  ident=f.name;dest=D/ident;dest.mkdir(exist_ok=True)
  x=bitsfile(f/"input.bin");xf=x.view("<f4")
  scales=np.fromfile(f/"scales.bin",dtype="<f2").astype(np.float64) if scaled else np.array([1.])
  ranges.append(dict(case=ident,suite=row["suite"],pattern=row["case"],precision=bits,G=m["G"],activation_min=float(xf.min()),activation_max=float(xf.max()),activation_max_abs=float(np.abs(xf).max()),scale_min=float(scales.min()),scale_max=float(scales.max()),scale_max_abs=float(np.abs(scales).max()),activation_nonfinite=int((~np.isfinite(xf)).sum()),scale_nonfinite=int((~np.isfinite(scales)).sum())))
  out=dest/"conventional_outputs.bin"
  command=[str(exe),str(f/"input.bin"),str(f/"weights.bin"),str(f/"scales.bin"),str(m["R"]),str(m["K"]),str(m["N"]),str(bits),str(m["G"]),str(out)]
  subprocess.run(command,check=True);c.save(dest/"command.json",command)
  for method,vals in zip(["serial_separate_mul_add","serial_fma_dequant_weight","group_dot_fma_then_scale_fma"],bitsfile(out).reshape(3,-1)):
   vals.tofile(dest/(method+".bin"))
   met,_=metrics(dest/(method+".bin"),f/"expected.bin")
   conventional.append(dict(case=ident,suite=row["suite"],pattern=row["case"],precision=bits,G=m["G"],method=method,**met))
  met,_=metrics(f/"output.bin",f/"expected.bin")
  cases.append(dict(case=ident,suite=row["suite"],pattern=row["case"],precision=bits,G=m["G"],**met))
  if not (np.isnan(actual.view("<f4")).any() or ("cancellation" in row["case"])):continue
  with gzip.open(f/"retirement.bin.gz","rb") as stream:rec=np.frombuffer(stream.read(),dtype="<u4").reshape(-1,7)
  state={};first_nan={};first_inf={};op_counts=collections.Counter();seen_deltas=collections.Counter()
  for index,(y,col,first,delta,scale,written,cycle) in enumerate(rec.tolist()):
   key=(y,col);prev=0 if first else state.get(key,0)
   expected=0 if scaled and first else a.fma(delta,scale,prev) if scaled else a.add(delta,prev)
   assert expected==written or a.nan(expected) and a.nan(written),(ident,index)
   cls="scaled_initialization" if scaled and first else classify(delta,scale,prev,scaled)
   if a.nan(written):op_counts[cls]+=1
   if a.inf(delta):seen_deltas["inf_delta"]+=1
   if a.inf(written) and key not in first_inf:
    src="subtotal_RNE_overflow" if a.inf(delta) else "finite_operands_accumulator_overflow"
    first_inf[key]=dict(update_index=index,cycle=cycle,source=src,delta_bits=hx(delta),scale_bits=hx(scale),previous_bits=hx(prev),written_bits=hx(written))
   if a.nan(written) and key not in first_nan:
    first_nan[key]=dict(case=ident,precision=bits,G=m["G"],row=y,column=col,first_nan_update=index,cycle=cycle,operation="fma(delta,scale,previous)" if scaled else "add(delta,previous)",root_cause=cls,delta_bits=hx(delta),scale_bits=hx(scale),previous_bits=hx(prev),actual_bits=hx(written),reference_bits=hx(ref[y*m["N"]+col]),reference_finite=bool(np.isfinite(ref.view("<f4")[y*m["N"]+col])),**{"first_inf_"+k:v for k,v in first_inf.get(key,{}).items()})
   traces.append(dict(case=ident,update_index=index,cycle=cycle,row=y,column=col,first=first,delta_bits=hx(delta),scale_bits=hx(scale),previous_bits=hx(prev),actual_bits=hx(written),independent_bits=hx(expected),classification=cls))
   state[key]=written
  final_nan={(i//m["N"],i%m["N"]) for i in np.flatnonzero(np.isnan(actual.view("<f4")))}
  assert final_nan==set(first_nan)
  nanrows.extend(first_nan.values());stats.update({"final_NaNs":len(first_nan),**{"first_"+k:v for k,v in collections.Counter(v["root_cause"] for v in first_nan.values()).items()},**{"updates_"+k:v for k,v in op_counts.items()}})
  # Independently inventory every exact subtotal that rounds to Inf.
  w=unpack_weights(f,m,bits);xx=[[fp_fixed(int(v),32) for v in rr] for rr in x.reshape(m["R"],m["K"])]
  capacity=row["RF"]*(1<<(8-bits));window=row["B"]*capacity;chunks=[]
  for begin in range(0,m["K"],window):
   size=min(window,m["K"]-begin);span=min(capacity,(size+row["B"]-1)//row["B"])
   if not scaled:
    for pos in range(span):chunks.append([begin+bank*span+pos for bank in range(row["B"]) if bank*span+pos<size])
   else:
    for bank in range(row["B"]):
     start=begin+bank*span;end=min(begin+size,start+span)
     while start<end:
      stop=min(end,(start//m["G"]+1)*m["G"]);chunks.append(list(range(start,stop)));start=stop
  inv=collections.Counter();mags=[]
  for indices in chunks:
   for y in range(m["R"]):
    for col in range(m["N"]):
     exact=sum(xx[y][j]*int(w[col,j]) for j in indices);dv=fixed_to_fp32_bits(exact,149)
     if a.inf(dv):
      inv["positive" if exact>0 else "negative"]+=1;mags.append(abs(exact))
  overflow_inventory.append(dict(case=ident,precision=bits,G=m["G"],exact_subtotal_overflows=sum(inv.values()),positive=inv["positive"],negative=inv["negative"],observed_inf_deltas=seen_deltas["inf_delta"],minimum_abs_exact_subtotal_float=min(mags)/(1<<149) if mags else 0,maximum_abs_exact_subtotal_float=max(mags)/(1<<149) if mags else 0))
  assert sum(inv.values())==seen_deltas["inf_delta"]
 savecsv("first_nan_per_output.csv",nanrows);savecsv("arithmetic_traces.csv",traces);savecsv("conventional_comparison.csv",conventional);savecsv("case_metrics.csv",cases);savecsv("input_ranges.csv",ranges);savecsv("subtotal_overflows.csv",overflow_inventory)
 assert len(nanrows)==280 and all(v["reference_finite"] for v in nanrows)
 c.save(D/"statistics.json",dict(stats=stats,cases=len(cases),conventional_cases=len(conventional),nan_output_examples=nanrows[:3],all_NaN_references_finite=all(v["reference_finite"] for v in nanrows),evidence="Saved inputs, final output binaries and retirement traces only; no RTL execution"))
 print(json.dumps(dict(stats=stats,cases=len(cases),conventional_cases=len(conventional)),indent=2))
if __name__=="__main__":main()
