"""Run the saved costume's own geometry checks, keeping reports next to the performance."""
from datetime import datetime
from pathlib import Path
import json, os, sys, subprocess

local = Path(__file__).resolve().parent
base = local.parent.parent / "summer" / "couture"
motion = local / next((v for v in sys.argv if v in ("Q.npz","Q2.npz","Q3.npz","Q4.npz")), "Q.npz")
use_blender = "--" in sys.argv
sys.dont_write_bytecode = True

def note(msg):
    with (local / "HANDOFF.md").open("a",encoding="utf8") as f:
        print(datetime.now().astimezone().isoformat(timespec="seconds"), msg, file=f)

def check(name):
    script=base/(name+".py")
    code=script.read_text(encoding="utf-8-sig")
    if name == "contacts":
        old, new = "(here/('contacts-'", "(reports/('contacts-'"
        sys.argv=[str(script),str(motion)]
    else:
        old, new = "out=root/(", "out=reports/("
        sys.argv=[str(script),"--",str(motion),"1"]
    assert code.count(old)==1,script
    exec(compile(code.replace(old,new),str(script),"exec"),dict(__name__="__main__",__file__=str(script),reports=local))
    out=local/(("verification" if name=="verify" else name)+"-"+motion.stem+".json")
    data = json.loads(out.read_text("utf-8"))
    assert Path(data.get("source",data.get("motion")))==motion
    if name=="verify":
        probes=[p for actor in "BG" for p in data[actor]["full_vertex_probes"].values()]
        assert len(probes)==21 and sum(p["seams"] for p in probes)==310
        assert not any(p["missing"] for p in probes)
        status="21 姿、310 接缝通过，最大顶点偏差 %.8f cm"%max(p["max_abs_cm"] for p in probes)
    elif name=="clearance":
        assert data["n_frames"]==1633 and not data["intersections"], data
        status="可见 1633 帧裙壳与腿部相交为 0"
    else:
        checks=[s for r in "BG" for x in data[r]["contacts"].values() for s in x["paper_edge_cm"]]
        assert len(checks)==34 and max(s[-1] for s in checks)<.00003
        status="34 组手面检查，抓持区相对旧模最大变化 %.8f cm"%max(s[-1] for s in checks)
    note(f"{out} 通过。{status}。")
    print(status,flush=True)

log = "blender-check.log" if use_blender else "contacts-check.log"
log = motion.stem+"-"+log if motion.stem in ("Q2","Q3","Q4") else log
note(f"PID {os.getpid()} 本机 CPU，勿停。{subprocess.list2cmdline(sys.argv if use_blender else [sys.executable]+sys.argv)}，日志 {local/log}。")
if use_blender:
    check("verify")
    check("clearance")
else:
    check("contacts")
note(f"PID {os.getpid()} 检查通过，即将退出。")
