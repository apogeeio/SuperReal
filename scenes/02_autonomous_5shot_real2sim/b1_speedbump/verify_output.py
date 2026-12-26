"""Verify delivery files and relate a selected, judged frame to a fresh render."""
from pathlib import Path
from hashlib import sha256
import json
import numpy as np
from PIL import Image

root = Path(__file__).resolve().parent

def digest(name):
    return sha256((root / name).read_bytes()).hexdigest()

def pixels(name):
    with Image.open(root / name) as image:
        assert image.mode == 'RGB' and image.size == (1440, 1080)
        return np.array(image, dtype=np.int16)

def main():
    chosen = 'test05.png'
    names = ['final.png', chosen, 'offset.png', 'progress/packed_rerender.png',
             'B1_speedbump.blend', 'judge_history.json']
    hashes = {name: digest(name) for name in names}
    assert hashes[chosen] == hashes['final.png']
    a = pixels('final.png')
    b = pixels('progress/packed_rerender.png')
    assert not np.array_equal(a, pixels('offset.png'))
    diff = np.abs(a - b)
    history = json.loads((root / 'judge_history.json').read_text())
    records = {e['mode']: e['result'] for e in history if e['render'] == chosen and e['exitcode'] == 0}
    for e in history:
        assert (root / e['render']).is_file()
    result = dict(selected_render=chosen, resolution_wh=[1440,1080],
                  selected_single=records['single']['realism_score'],
                  selected_pair=records['pair']['avg_score_1'],
                  reference_pair=records['pair']['avg_score_2'],
                  packed_rerender_check=dict(changed_pixels=int(np.any(diff, axis=2).sum()),
                                             max_abs_8bit=int(diff.max()),
                                             mean_abs_8bit=float(diff.mean())),
                  sha256=hashes)
    print(json.dumps(result, indent=2))
if __name__=='__main__':
    main()
