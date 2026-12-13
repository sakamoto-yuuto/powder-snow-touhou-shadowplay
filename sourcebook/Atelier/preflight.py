"""Quick local check for a reproducible Blender build. No network or workspace changes."""
from pathlib import Path
import hashlib,json,sys
import numpy,scipy,moderngl,glcontext,skia,cv2
root=Path(__file__).resolve().parent
print('Python',sys.version,sys.executable)
print('numpy',numpy.__version__,'scipy',scipy.__version__,'skia',skia.__version__,'OpenCV',cv2.__version__,'ModernGL',moderngl.__version__)
items=json.loads((root/'stencil/manifest.json').read_bytes())['objects']
maps=set(d['file']for d in items.values())
for m in maps:
    path=root/'stencil'/m
    assert path.is_file(),path
    with numpy.load(path,allow_pickle=False) as f:assert sum(f['count'].astype('int64'))==len(f['step'])==len(f['weights'])
print('Installed subdivision maps',len(maps),'objects',len(items))
for name in ['Encore','PortraitB-Yuki','PortraitB-Rina']:
    receipt=root/'evidence'/(name+'-native.json')
    if not receipt.exists():continue
    d=json.loads(receipt.read_bytes())
    p=root/'library'/d['file']
    with p.open('rb')as f:h=hashlib.file_digest(f,'sha256').hexdigest()
    print(name,h,'release version' if h==d['sha256'] else 'locally edited')
    assert not d['invalid']
print('Scene dependencies available')
