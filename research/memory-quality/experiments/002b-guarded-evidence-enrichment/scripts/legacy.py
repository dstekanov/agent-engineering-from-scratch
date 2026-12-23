"""Adapt only the historical source pin and repetition schedule in memory."""
import sys
from pathlib import Path
import subprocess
import os

here = Path(__file__).resolve().parents[1]
runner = here.parent / "002-evidence-preservation/harness/run.py"
work = Path(sys.argv[1]).resolve()
for arm, src, sha in [
    ("A","base","cd5df3b178e24072ab28e3f93d65213ed31087e4"),
    ("B","src","5a5057e05a40fc668aa3f39f95b26dc6b66476fd"),
    ("D","base","cd5df3b178e24072ab28e3f93d65213ed31087e4")]:
    code = runner.read_text().replace("e4ebc41c3038546d8960fd8a810e82f60b12aaae", sha)
    code = code.replace('labels["repetitions_per_arm"] + 1','11 if arm in ("E07","E08-correct") else 4')
    args = ["--source",work/src,"--bin",work/(src+"-bin"),"--assets",os.environ["KUBEBUILDER_ASSETS"],
            "--output",work/arm,"--runtime",work/("rt"+arm),"--workers","5"]
    if arm == "D":
        args += ["--arm","E07","--cluster-control"]
    result = subprocess.run([sys.executable,"-c",f"__file__={str(runner)!r}\n"+code,*args])
    print(arm, result.returncode, flush=True)
