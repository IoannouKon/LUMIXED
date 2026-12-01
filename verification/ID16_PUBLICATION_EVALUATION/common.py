"""Private elaboration/verification helpers; no writes to baseline job directories."""
from pathlib import Path
import hashlib,json,os,subprocess,zipfile,shutil
ROOT=Path(__file__).resolve().parent
CY=Path(os.environ["CHIPYARD_ROOT"])
LMX=ROOT.parents[1]
TOOLS=CY/".conda-env"
BASE_JAR=CY/".classpath_cache/chipyard.jar"
TAPEOUT=CY/".classpath_cache/tapeout.jar"
FIRTOOL=Path(os.environ.get("LUMIXED_FIRTOOL",str(CY/"generators/LUMIXED/verification/MIXED_WIDTH_V1/cache/firtool-1.75.0/bin/firtool")))
def sha(p):
 h=hashlib.sha256()
 with Path(p).open("rb") as f:
  for block in iter(lambda:f.read(1024*1024),b""):h.update(block)
 return h.hexdigest()
def save(p,value):
 p=Path(p);p.parent.mkdir(parents=True,exist_ok=True)
 p.write_text(json.dumps(value,indent=2)+"\n")
def environment():
 env=os.environ.copy()
 temp=ROOT/"cache/tmp";temp.mkdir(parents=True,exist_ok=True)
 env.update(PATH=f"{FIRTOOL.parent}:{TOOLS}/bin:{TOOLS}/riscv-tools/bin:"+env.get("PATH",""),
  RISCV=str(TOOLS/"riscv-tools"),LD_LIBRARY_PATH=f"{TOOLS}/lib:{TOOLS}/riscv-tools/lib",
  PYTHONDONTWRITEBYTECODE="1",MAKEFLAGS="-j1",
  JAVA_TOOL_OPTIONS=f"-Xmx768m -Xss8M -XX:ActiveProcessorCount=2 -Djava.io.tmpdir={temp}",
  XDG_RUNTIME_DIR=str(temp))
 env.pop("USE_CHISEL7",None)
 return env
def run(cmd,cwd,log,timeout=None):
 log=Path(log);log.parent.mkdir(parents=True,exist_ok=True)
 save(log.with_suffix(".command.json"),list(map(str,cmd)))
 with log.open("wb") as out:
  p=subprocess.run(list(map(str,cmd)),cwd=cwd,env=environment(),stdout=out,stderr=subprocess.STDOUT,timeout=timeout)
 if p.returncode:raise RuntimeError(f"Exit {p.returncode}: {log}\n"+log.read_text(errors="replace")[-4000:])
def compiler_jars():
 return [next((CY.parent/"cache/coursier").glob(f"**/{n}/2.13.16/{n}-2.13.16.jar")) for n in ("scala-compiler","scala-library","scala-reflect")]
def compile_scala(sources,output,classpath=BASE_JAR):
 output=Path(output);output.mkdir(parents=True,exist_ok=True)
 plugin=next((CY.parent/"cache/coursier").glob("**/chisel-plugin_2.13.16/6.7.0/*.jar"))
 run(["java","-cp",":".join(map(str,compiler_jars())),"scala.tools.nsc.Main",
  "-classpath",classpath,f"-Xplugin:{plugin}","-d",output,*sources],
  ROOT,output.parent/"scala.log")
def overlay_jar(classes,target):
 replacements={str(p.relative_to(classes)):p for p in classes.rglob("*.class")}
 with zipfile.ZipFile(BASE_JAR) as original,zipfile.ZipFile(target,"w",compression=zipfile.ZIP_DEFLATED) as archive:
  for entry in original.infolist():
   if entry.filename.startswith("LUMIXED_PACKAGE/") or entry.filename in replacements:continue
   archive.writestr(entry,original.read(entry))
  for name,p in replacements.items():archive.write(p,name)
