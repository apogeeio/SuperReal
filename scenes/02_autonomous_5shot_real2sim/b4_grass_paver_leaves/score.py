from pathlib import Path
import subprocess,json,datetime,sys
def run(mode,name):
    filename=Path(name).resolve()
    args=['python3',str(Path(__file__).resolve().parent.parent / 'eval' / 'realism_judge.py'),mode,str(filename)]
    if mode=='pair':args+=[str(Path(__file__).resolve().parent.parent / 'references' / 'b4_grass_paver_leaves.jpg')]
    r=subprocess.run(args,capture_output=True,text=True,timeout=180)
    path=Path('judge_history.json')
    hist=json.loads(path.read_text()) if path.exists() else []
    try:result=json.loads(r.stdout)
    except ValueError:
        if not r.returncode:result=r.stdout
        else:result='Judge unavailable, exit '+str(r.returncode)
    hist.append(dict(time=datetime.datetime.now().isoformat(timespec='seconds'),image=filename.name,mode=mode,result=result))
    path.write_text(json.dumps(hist,ensure_ascii=False,indent=2)+'\n')
    print(json.dumps(result,ensure_ascii=False))
    if r.returncode:sys.exit(r.returncode)
for mode in sys.argv[2:]:run(mode,sys.argv[1])
