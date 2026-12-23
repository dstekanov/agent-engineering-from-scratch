import os, sys, json, subprocess
from pathlib import Path
work=Path(sys.argv[1]).resolve()
src=work/'src'
out=work/'boundary'
out.mkdir()
overlay=work/'overlay.json'
test=Path(__file__).resolve().parents[1]/'harness/boundary_test.go'
overlay.write_text(json.dumps({'Replace':{str(src/'internal/xray/boundary_test.go'):str(test)}}))
subprocess.run(['go','test','-overlay',str(overlay),'-v','./internal/xray','-run','^Test002BBoundary$','-count=10'],cwd=src,env=dict(os.environ,TRACE_DIR=str(out)),check=True)
