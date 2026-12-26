"""Call the independent evaluator from an already configured shell."""
import sys, subprocess,json,datetime,hashlib,fcntl
from pathlib import Path
script=str(Path(__file__).resolve().parent.parent / 'eval' / 'realism_judge.py')
path=Path(sys.argv[2])
args=[sys.argv[1],str(path.resolve())]
if sys.argv[1]=='pair':args.append(str((Path(__file__).resolve().parent.parent / 'references' / 'b5_greenbelt_sidewalk.jpg').resolve()))
entry={'image':path.name,'sha256':hashlib.sha256(path.read_bytes()).hexdigest(),'mode':args[0],'time':datetime.datetime.now().astimezone().isoformat()}
res=subprocess.run([sys.executable,script,*args],capture_output=True,text=True)
entry['exit_status']=res.returncode
if res.returncode==0:
    try:entry['result']=json.loads(res.stdout)
    except ValueError:entry['result']=res.stdout
else:entry['error']='No score returned'
with open('judge_history.json','a+',encoding='utf8') as f:
    fcntl.flock(f,fcntl.LOCK_EX)
    f.seek(0)
    j=json.loads(f.read() or '[]')
    j.append(entry)
    f.seek(0);f.truncate()
    json.dump(j,f,ensure_ascii=False,indent=2)
print(json.dumps(entry,ensure_ascii=False,indent=2))
sys.exit(res.returncode)
