#!/usr/bin/env python3
import json,csv
import common as c
def main():
 rows=[]
 for sp in sorted((c.ROOT/"runs/soc_crosscheck").glob("*/result.json")):
  v=json.loads(sp.read_text())
  matches=[]
  for mp in (c.ROOT/"runs/main").glob("*/result.json"):
   m=json.loads(mp.read_text())
   if all(v[k]==m[k] for k in ["B","RF","YS","DMA_ID","mode","precision","case"]):
    if all(v["metadata"].get(k)==m["metadata"].get(k) for k in ["input_sha256","weights_sha256","scales_sha256"]):matches.append(mp)
  assert len(matches)==1,(sp,len(matches))
  mp=matches[0]
  rows.append(dict(B=v["B"],RF=v["RF"],YS=v["YS"],precision=v["precision"],mode=v["mode"],case=v["case"],
   soc_sha256=c.sha(sp.parent/"output.bin"),direct_sha256=c.sha(mp.parent/"output.bin"),
   identical_bytes=(sp.parent/"output.bin").read_bytes()==(mp.parent/"output.bin").read_bytes()))
 with (c.ROOT/"full_soc_comparison.csv").open("w") as f:
  w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)
 print(json.dumps(dict(cases=len(rows),identical=sum(x["identical_bytes"] for x in rows),rows=rows),indent=2))
if __name__=="__main__":main()
