"""Store the output of the external benchmark without saving environment values."""
from pathlib import Path
from datetime import datetime
import os,sys,json,subprocess
d=Path(__file__).resolve().parent
gt=d.parent/'references'/'b3_manhole_tactile.jpg'
judge=str(d.parent/'eval'/'realism_judge.py')
history=d/'judge_history.json'
for mode in sys.argv[2:] or ['single','pair']:
    fn=Path(sys.argv[1])
    proc=subprocess.run(['python3',judge,mode,str(fn.resolve())]+([str(gt)]if mode=='pair' else []),capture_output=True,text=True)
    response=proc.stdout
    if proc.returncode:response='Judge exited with status '+str(proc.returncode)
    try:response=json.loads(response)
    except ValueError:pass
    record={'timestamp':datetime.now().astimezone().isoformat(),'image':fn.name,'mode':mode,'output':response}
    h=json.loads(history.read_text()) if history.exists() else []
    h.append(record);history.write_text(json.dumps(h,ensure_ascii=False,indent=2)+'\n')
    print(json.dumps(record,ensure_ascii=False),flush=True)
