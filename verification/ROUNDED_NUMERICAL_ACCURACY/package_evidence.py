#!/usr/bin/env python3
"""Lossless content-addressed .tar.gz evidence, <=45 MiB per archive.
Never modifies raw evidence. Only --extract materializes payloads.
"""
import argparse,csv,gzip,hashlib,io,json,os,tarfile,shutil
from pathlib import Path
import common as c
A=c.ROOT/"archives"
CHUNK=16*1024*1024
BUDGET=42*1024*1024
LIMIT=45*1024*1024
RAW=["runs","datasets","interrupted_pilot","interrupted_soc","harness_setup_failures"]
def digest(data):return hashlib.sha256(data).hexdigest()
def select():
 files=[];excluded=[]
 for name in RAW:
  files += [p for p in (c.ROOT/name).rglob("*") if p.is_file()]
 # Keep root-cause scripts/tables/manifests visible. Archive nested raw payloads/commands.
 for p in (c.ROOT/"stress_root_cause").rglob("*"):
  if p.is_file() and p.parent!=c.ROOT/"stress_root_cause":files.append(p)
 exe=c.ROOT/"stress_root_cause/conventional"
 if exe.exists():excluded.append(dict(path=str(exe.relative_to(c.ROOT)),bytes=exe.stat().st_size,sha256=c.sha(exe),reason="compiled host executable; source and compile command retained"))
 # Preserve actual direct Verilator source closure, observers, generation configuration/logs.
 build_files=set()
 for path in (c.ROOT/"build").glob("classpath*/*"):
  if path.is_file() and path.suffix in [".scala",".json",".log"]:build_files.add(path)
 for cfg in (c.ROOT/"build").glob("B*"):
  for path in list(cfg.glob("*"))+list((cfg/"direct").glob("*")):
   if path.is_file() and path.suffix in [".sv",".json",".log"]:build_files.add(path)
  cmd=cfg/"direct/build.command.json"
  if cmd.exists():
   for arg in json.loads(cmd.read_text()):
    pp=Path(arg)
    if pp.is_absolute() and pp.exists() and pp.is_file() and pp.suffix in [".sv",".v"]:build_files.add(pp)
 files+=list(build_files)
 kept=[]
 for path in sorted(set(files)):
  rel=str(path.relative_to(c.ROOT))
  if "__pycache__" in path.parts or path.suffix in [".pyc",".riscv",".o",".a",".so",".gch",".jar"]:
   excluded.append(dict(path=rel,bytes=path.stat().st_size,sha256=c.sha(path),reason="compiled binary/cache; source/configuration/command and historical digest retained"));continue
  if path.name=="conventional_outputs.bin":
   excluded.append(dict(path=rel,bytes=path.stat().st_size,sha256=c.sha(path),reason="redundant concatenation; reconstruct from serial_separate_mul_add.bin + serial_fma_dequant_weight.bin + group_dot_fma_then_scale_fma.bin"));continue
  kept.append(path)
 return kept,excluded,sorted(build_files)
def create():
 A.mkdir(exist_ok=True)
 assert not list(A.glob("evidence-*.tar.gz")),"Archive already exists; no overwrite"
 paths,excluded,build_files=select()
 objects={};entries=[];archives=[];arc=None;gz=None;raw=None;size=0;arcpath=None
 def close():
  nonlocal arc,gz,raw
  if arc is not None:
   arc.close();gz.close();raw.close()
   actual=arcpath.stat().st_size
   assert actual<LIMIT,(arcpath,actual)
   archives.append(dict(path=str(arcpath.relative_to(c.ROOT)),bytes=actual,sha256=c.sha(arcpath)))
   print("SEALED",arcpath.name,actual,flush=True)
   arc=gz=raw=None
 for path in paths:
  logical=hashlib.sha256();parts=[]
  with path.open("rb") as stream:
   while data:=stream.read(CHUNK):
    logical.update(data);sha=digest(data)
    if sha not in objects:
     if arc is None or size+len(data)>BUDGET:
      close();arcpath=A/f"evidence-{len(archives)+1:03d}.tar.gz";raw=arcpath.open("wb");gz=gzip.GzipFile(filename="",mode="wb",compresslevel=6,fileobj=raw,mtime=0);arc=tarfile.open(mode="w",fileobj=gz);size=0
     member=f"objects/{sha}";info=tarfile.TarInfo(member);info.size=len(data);info.mtime=0;info.mode=0o644
     arc.addfile(info,io.BytesIO(data));size+=len(data)
     objects[sha]=dict(sha256=sha,bytes=len(data),archive=str(arcpath.relative_to(c.ROOT)),member=member)
    parts.append(sha)
  entries.append(dict(path=str(path.relative_to(c.ROOT)),bytes=path.stat().st_size,sha256=logical.hexdigest(),mode=path.stat().st_mode&0o777,parts=parts))
 close()
 c.save(A/"evidence_index.json",dict(format="sha256-chunked-tar-gzip-v1",chunk_bytes=CHUNK,files=entries,objects=list(objects.values()),archives=archives,
  excluded=excluded,maximum_archive_bytes=LIMIT,logical_bytes=sum(x["bytes"] for x in entries),unique_object_bytes=sum(x["bytes"] for x in objects.values()),
  archive_bytes=sum(x["bytes"] for x in archives),github_limits=dict(warning_bytes=50*1024*1024,blocked_above_bytes=100*1024*1024,source="https://docs.github.com/en/repositories/working-with-files/managing-large-files/about-large-files-on-github",checked="2026-11-30")))
 (A/"SHA256SUMS").write_text("".join(f"{r['sha256']}  {Path(r['path']).name}\n" for r in archives))
 with (A/"excluded_files.csv").open("w") as f:
  w=csv.DictWriter(f,fieldnames=["path","bytes","sha256","reason"]);w.writeheader();w.writerows(excluded)
 with (c.ROOT/"archive_audit/elaboration_evidence.csv").open("w") as f:
  w=csv.DictWriter(f,fieldnames=["path","bytes","sha256"]);w.writeheader();w.writerows(dict(path=str(x.relative_to(c.ROOT)),bytes=x.stat().st_size,sha256=c.sha(x)) for x in build_files)
 print("INDEX",len(entries),"files",len(objects),"objects",sum(x["bytes"] for x in archives),"archive bytes",flush=True)
def verify_extract(destination=None):
 idx=json.loads((A/"evidence_index.json").read_text());objects={x["sha256"]:x for x in idx["objects"]};seen=set()
 dest=Path(destination).resolve() if destination else None
 if dest:
  dest.mkdir(parents=True,exist_ok=True);temp=dest/".evidence_objects";temp.mkdir(exist_ok=True)
 for r in idx["archives"]:
  path=c.ROOT/r["path"];assert path.stat().st_size==r["bytes"] and c.sha(path)==r["sha256"]
  with tarfile.open(path,"r:gz") as tar:
   for member in tar:
    sha=Path(member.name).name;expected=objects[sha]
    assert member.isfile() and member.name==expected["member"] and r["path"]==expected["archive"] and member.size==expected["bytes"] and sha not in seen
    source=tar.extractfile(member);h=hashlib.sha256()
    out=(temp/sha).open("wb") if dest else None
    try:
     for data in iter(lambda:source.read(1024*1024),b""):
      h.update(data)
      if out:out.write(data)
    finally:
     if out:out.close()
    assert h.hexdigest()==sha;seen.add(sha)
  print("VERIFIED",path.name,flush=True)
 assert seen==set(objects)
 if dest:
  identical={}
  for item in idx["files"]:
   rel=Path(item["path"]);assert not rel.is_absolute() and ".." not in rel.parts
   target=dest/rel;target.parent.mkdir(parents=True,exist_ok=True)
   if target.exists():
    assert target.stat().st_size==item["bytes"] and c.sha(target)==item["sha256"],f"Refusing to overwrite {target}";continue
   if item["sha256"] in identical:
    os.link(identical[item["sha256"]],target)
   else:
    with target.open("wb") as out:
     for sha in item["parts"]:
      with (temp/sha).open("rb") as inp:shutil.copyfileobj(inp,out)
    assert target.stat().st_size==item["bytes"] and c.sha(target)==item["sha256"],target
    target.chmod(item["mode"]);identical[item["sha256"]]=target
  for sha in objects:(temp/sha).unlink()
  temp.rmdir()
 c.save(c.ROOT/"archive_audit/archive_verification.json",dict(archives_verified=len(idx["archives"]),objects_verified=len(seen),logical_files_reconstructed=len(idx["files"]) if dest else 0,all_logical_file_hashes_verified=bool(dest),destination=str(dest) if dest else None,archive_bytes=idx["archive_bytes"]))
if __name__=="__main__":
 parser=argparse.ArgumentParser();parser.add_argument("--create",action="store_true");parser.add_argument("--verify",action="store_true");parser.add_argument("--extract",type=Path)
 args=parser.parse_args()
 if args.create:create()
 elif args.verify or args.extract:verify_extract(args.extract)
 else:parser.error("choose --create, --verify or --extract DEST")
