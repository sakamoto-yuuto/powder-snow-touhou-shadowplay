"""Wait for the verified sibling metadata, then create and exercise one delivery.
Only run for an edition already cleared by the primary editor.
"""
import time,argparse,json
from concurrent.futures import ThreadPoolExecutor
from project import STUDIO,SETS,media_files,create,mark
from portable import add_launcher
from picture_check import main as video
from sound_check import main as sound
from audit import audit
def ready(name):
    folder=STUDIO/name
    for file in media_files(name):
        media=folder/file
        receipt=folder/(file+'.json')
        if not media.is_file() or not receipt.is_file():return False
        try:meta=json.loads(receipt.read_text(encoding='utf-8-sig'))
        except (OSError,json.JSONDecodeError):return False
        if meta.get('file')!=file or meta.get('bytes')!=media.stat().st_size or not meta.get('sha256'):return False
        if file.startswith('02-') and (meta.get('frames')!=SETS[name][2] or meta.get('start')!=0 or meta.get('end')!=SETS[name][2]):return False
    return True
def main(name,timeout):
    end=time.monotonic()+timeout
    mark(f'Waiting up to {timeout}s for {STUDIO/name} finalized sidecars. No master changes.')
    while not ready(name):
        if time.monotonic()>end:
            mark(f'Waiting expired {name}. No project written. Restart after media receipt.')
            raise SystemExit(3)
        time.sleep(10)
    mark(f'{name} all 3 receipts complete. Next inspect stream headers, create project and launcher.')
    create(name)
    add_launcher(name)
    with ThreadPoolExecutor(max_workers=2) as pool:
        a=pool.submit(sound,name)
        v=pool.submit(video,name)
        v.result()
        a.result()
    audit(name)
if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('edition',choices=SETS)
    parser.add_argument('--timeout',type=int,default=0)
    args=parser.parse_args()
    main(args.edition,args.timeout)
