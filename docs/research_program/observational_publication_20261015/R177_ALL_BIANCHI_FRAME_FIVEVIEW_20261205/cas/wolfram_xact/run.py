from pathlib import Path
import hashlib, json, os, platform, subprocess, time
from datetime import datetime, timezone
base = Path("/tmp/htt_r177_cas_wolfram")
os.chdir(base)
threads = {key:"1" for key in ("OMP_NUM_THREADS","OPENBLAS_NUM_THREADS","MKL_NUM_THREADS","BLIS_NUM_THREADS","VECLIB_MAXIMUM_THREADS","NUMEXPR_NUM_THREADS","GOTO_NUM_THREADS","OMP_THREAD_LIMIT")}
cmd = ["taskset","-c","0-7","timeout","--kill-after=3s","895s","/usr/bin/wolframscript","-file",str(base/"verify.wls")]
started = datetime.now(timezone.utc).isoformat()
tic=time.monotonic()
with open("engine.stdout","wb") as out, open("engine.stderr","wb") as err:
    run=subprocess.run(cmd,cwd=base,env={**os.environ,**threads},stdout=out,stderr=err)
hashfile=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
record={"started_utc":started,"ended_utc":datetime.now(timezone.utc).isoformat(),"wall_seconds":time.monotonic()-tic,"exit_code":run.returncode,"command":cmd,"env_requested":threads,"system":platform.platform(),"hostname":platform.node(),"hashes":{p:hashfile(p) for p in ["verify.wls","engine.stdout","engine.stderr","run.py"]}}
Path("execution.json").write_text(json.dumps(record,indent=2)+"\n")
print(json.dumps(record))
