import base64, concurrent.futures, os, subprocess, sys, time, json
from pathlib import Path

root = Path(__file__).resolve().parents[1]
work = Path(sys.argv[1]).resolve()
batch = work / sys.argv[2]
batch.mkdir()
def execute(task):
    case, index, *args = task
    run = '-'.join(map(str, task))
    d = batch / run
    d.mkdir()
    (d/'config').symlink_to(work/'src/config')
    (d/'fixture.json').symlink_to(root.parent/'002-evidence-preservation/datasets/fixture.json')
    env = dict(PATH=os.environ['PATH'], HOME=str(d), TMPDIR='/tmp', GOGC='100',
               KUBEBUILDER_ASSETS=os.environ['KUBEBUILDER_ASSETS'], XRAY_BIN=str(work/'src-bin/xray'))
    start=time.time()
    status='bootstrap'
    with (d/'dev.log').open('x') as log:
        dev=subprocess.Popen([work/'src-bin/devenv'],cwd=d,env=env,stdout=log,stderr=log)
        try:
            for _ in range(400):
                if 'MCP token secret ready' in (d/'dev.log').read_text(): break
                if dev.poll() is not None: raise RuntimeError()
                time.sleep(.1)
            else: raise TimeoutError()
            token=subprocess.check_output(['kubectl','--kubeconfig','.devenv/kubeconfig','-n','xray','get','secret','xray-mcp-token','-o','jsonpath={.data.token}'],cwd=d,env=env)
            env['MCP_TEST']=base64.b64decode(token).decode()
            with (d/'client.log').open('x') as out:
                status=subprocess.call([work/os.environ.get('DRIVER','driver'),case,run,*map(str,args)],cwd=d,env=env,stdout=out,stderr=out)
        except Exception as exc:
            status=type(exc).__name__
        finally:
            dev.terminate()
            dev.wait()
            print(run,status,round(time.time()-start,2),flush=True)
            (d/'run.json').write_text(json.dumps(dict(run=run,start=start,end=time.time(),exit=status)))
jobs=[]
for case in sys.argv[4:]:
    if case=='S17':
        jobs += [(case,1,n,m,1000) for n in (1,10,100,1000) for m in ('legacy','guard','retry')]
    else:
        jobs += [(case,i+1) for i in range(10 if case in ('S02','S04','S13') else 3)]
with concurrent.futures.ThreadPoolExecutor(int(sys.argv[3])) as pool:
    list(pool.map(execute,jobs))
