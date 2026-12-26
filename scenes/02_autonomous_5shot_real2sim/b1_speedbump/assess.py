"""Run the external realism judge. Its environment is supplied out of band."""
import sys,subprocess,json,datetime,pathlib,fcntl
script=str(pathlib.Path(__file__).resolve().parent.parent / 'eval' / 'realism_judge.py')
mode,im=sys.argv[1:3]
args=[sys.executable,script,mode,im,*sys.argv[3:]]
r=subprocess.run(args,stdout=subprocess.PIPE,stderr=subprocess.PIPE,text=True)
try: result=json.loads(r.stdout)
except ValueError: result=r.stdout if not r.returncode else 'Judge failed, output suppressed'
entry=dict(time=datetime.datetime.now().astimezone().isoformat(),mode=mode,render=im,exitcode=r.returncode,result=result)
if mode=='pair':entry['reference']=pathlib.Path(sys.argv[3]).name
with open('judge_history.json','a+') as f:
 fcntl.flock(f,fcntl.LOCK_EX);f.seek(0)
 hist=json.loads(f.read() or '[]');hist.append(entry);f.seek(0);f.truncate()
 json.dump(hist,f,ensure_ascii=False,indent=2)
print(json.dumps(entry,ensure_ascii=False,indent=2))
