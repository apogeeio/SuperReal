"""Verify generated B5 deliveries and the two build paths. No reference input."""
import hashlib,json
from pathlib import Path
from PIL import Image
import numpy as np
root=Path(__file__).resolve().parent
def checksum(name):
    return hashlib.sha256((root/name).read_bytes()).hexdigest()
def pixels(name):
    with Image.open(root/name) as im:
        assert im.size==(1080,1440) and im.mode=='RGB',name
        return np.array(im,dtype='int16')
final=pixels('final.png')
camera='garden_09_mobile.png'
assert checksum('final.png')==checksum(camera)
result={'final':'final.png','scored_as':camera,'sha256':checksum(camera),'size':[1080,1440],'scene':'greenbelt.blend','blend_sha256':checksum('greenbelt.blend'),'camera_jpeg_quality':83}
history=json.loads((root/'judge_history.json').read_text())
for entry in history:
    if entry['sha256']==result['sha256']:
        score=entry['result']
        if entry['mode']=='single':result['single']=score['realism_score']
        if entry['mode']=='pair':result['pair']={k:score[k]for k in ('avg_score_1','avg_score_2','verdict','position_consistent')}
assert 'single' in result and 'pair' in result
assert all(checksum(e['image'])==e['sha256'] for e in history)
result['matched_history_entries']=len(history)
result['checks']={}
for name in ('rebuild_mobile.png','replay.png'):
    error=abs(pixels(name)-final)
    result['checks'][name]={'mae_8bit':float(error.mean()),'max_8bit':int(error.max()),'pct_identical_rgb_pixels':float(100*np.all(error==0,axis=2).mean())}
    assert error.mean()<.1
for side in ['offset_left.png','offset_right.png']:
    assert abs(pixels(side)-final).mean()>5
    result['checks'][side]={'sha256':checksum(side)}
result['scene_summary']=json.loads((root/'scene_check.json').read_text())
assert len(result['scene_summary']['cameras'])==3 and not result['scene_summary']['unpacked_images']
(root/'delivery.json').write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n')
print(json.dumps(result,ensure_ascii=False,indent=2))
