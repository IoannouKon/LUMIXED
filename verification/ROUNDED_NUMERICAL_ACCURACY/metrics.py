import sys,math,json,struct,collections
from pathlib import Path
# Reuse already installed scientific Python packages without changing the environment.
scientific=Path(__file__).resolve().parent.parent/"YOSYS_MULTIPLIER_DSE/cache/plotting"
if scientific.exists():sys.path.insert(0,str(scientific))
import numpy as np
PERCENTILES=[50,90,95,99,99.9,100]
def metrics(actual_path,reference_path):
 u=np.fromfile(actual_path,dtype="<u4");v=np.fromfile(reference_path,dtype="<u4")
 assert u.size==v.size and u.size
 a=u.view("<f4").astype(np.float64);b=v.view("<f4").astype(np.float64)
 finite=np.isfinite(a)&np.isfinite(b);af=a[finite];bf=b[finite];err=np.abs(af-bf)
 result=dict(elements=int(u.size),bit_exact_matches=int((u==v).sum()),bit_exact_percent=float(100*np.mean(u==v)),
   finite_pairs=int(finite.sum()),actual_nan=int(np.isnan(a).sum()),actual_inf=int(np.isinf(a).sum()),
   reference_nan=int(np.isnan(b).sum()),reference_inf=int(np.isinf(b).sum()),
   unexpected_nan=int((np.isnan(a)&np.isfinite(b)).sum()),unexpected_inf=int((np.isinf(a)&np.isfinite(b)).sum()))
 if not len(err):return result,[]
 rmse=float(np.sqrt(np.mean(err*err)));refnorm=float(np.linalg.norm(bf));actnorm=float(np.linalg.norm(af))
 reference_finite=np.isfinite(b)
 reference_values=b[reference_finite]
 rms=float(np.linalg.norm(reference_values))/math.sqrt(max(1,len(reference_values)))
 tau=max(float(np.finfo(np.float32).tiny),1e-6*rms)
 normal=np.abs(bf)>tau;near=~normal;relative=err[normal]/np.abs(bf[normal])
 # Zero-collapsing monotonically ordered finite IEEE representation.
 uu=u[finite].astype(np.int64);vv=v[finite].astype(np.int64)
 keyu=np.where(uu>>31,0x80000000-(uu&0x7fffffff),0x80000000+uu)
 keyv=np.where(vv>>31,0x80000000-(vv&0x7fffffff),0x80000000+vv)
 ulp=np.abs(keyu-keyv)
 result.update(mean_abs=float(np.mean(err)),max_abs=float(np.max(err)),rmse=rmse,
   nrmse_range=rmse/float(np.ptp(bf)) if np.ptp(bf) else None,
   relative_l2=float(np.linalg.norm(af-bf))/refnorm if refnorm else None,
   cosine_similarity=min(1.0,max(-1.0,float(np.dot(af,bf))/(refnorm*actnorm))) if refnorm and actnorm else None,
   near_zero_threshold=tau,zero_reference_count=int((reference_finite&(b==0)).sum()),
   near_zero_reference_count=int((reference_finite&(np.abs(b)<=tau)).sum()),
   finite_near_zero_pairs=int(near.sum()),
   near_zero_unexpected_nonfinite=int((reference_finite&(np.abs(b)<=tau)&~np.isfinite(a)).sum()),
   relative_error_samples=int(normal.sum()),near_zero_max_abs=float(np.max(err[near])) if near.any() else None,
   near_zero_mean_abs=float(np.mean(err[near])) if near.any() else None,
   ulp_mean=float(np.mean(ulp)),ulp_median=float(np.median(ulp)),ulp_p95=float(np.percentile(ulp,95)),
   ulp_p99=float(np.percentile(ulp,99)),ulp_max=int(np.max(ulp)))
 for p in PERCENTILES:
  result["relative_p"+str(p).replace(".","_")]=float(np.percentile(relative,p)) if len(relative) else None
  result["abs_p"+str(p).replace(".","_")]=float(np.percentile(err,p))
 indices=np.flatnonzero(finite)
 selected=set(indices[np.argsort(err)[-10:]].tolist())|set(indices[np.argsort(ulp)[-10:]].tolist())
 outliers=[]
 for i in sorted(selected):
  absolute=float(abs(a[i]-b[i]))
  outliers.append(dict(index=int(i),actual_bits=f"{int(u[i]):08x}",reference_bits=f"{int(v[i]):08x}",
   actual=float(a[i]),reference=float(b[i]),absolute_error=absolute,ulp_error=int(ulp[np.searchsorted(indices,i)]),relative_error=absolute/abs(float(b[i])) if abs(float(b[i]))>tau else None))
 return result,outliers
