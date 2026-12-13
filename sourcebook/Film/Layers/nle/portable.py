"""Install nothing. Copy one checked Shotcut portable directory and add simple launchers."""
from __future__ import annotations
from pathlib import Path
import argparse,hashlib,json,shutil,zipfile
from project import STUDIO,SETS,PROJECT,CACHE,HERE,mark
VERSION='26.11.15'
SHA='d704c12a8ce6d1fbe1a13155578ee5cf36b749a26503500cce38d8e68f900b0d'
TARGET=STUDIO/'Tools'/'Shotcut'
LAUNCH='Open-Shotcut.cmd'
BAT=r'''@echo off
setlocal DisableDelayedExpansion
set "APP=%~dp0..\Tools\Shotcut\shotcut.exe"
set "PRJ=%~dp0Powder-Snow.mlt"
set "CFG=%~dp0..\Tools\ShotcutData"
if not exist "%APP%" goto missing
if not exist "%PRJ%" goto missing
start "" "%APP%" --appdata "%CFG%" "%PRJ%"
exit /b %errorlevel%
:missing
echo Keep this project beside the Tools folder and its Shotcut files.
pause
exit /b 2
'''.replace('\n','\r\n').encode('ascii')
def digest(path):
    with path.open('rb') as f:
        return hashlib.file_digest(f,'sha256').hexdigest()
def deploy():
    src=CACHE/'Shotcut'
    z=CACHE/f'shotcut-win64-{VERSION}.zip'
    if digest(z)!=SHA:raise RuntimeError('Archive digest mismatch')
    with zipfile.ZipFile(z) as archive:
        expected={Path(i.filename).relative_to('Shotcut'):i for i in archive.infolist() if not i.is_dir()}
        if not TARGET.exists():
            current={p.relative_to(src):p.stat().st_size for p in src.rglob('*') if p.is_file()}
            assert current=={p:i.file_size for p,i in expected.items()}
            mark(f'Copying {len(expected)} files once {src} -> {TARGET}.')
            shutil.copytree(src,TARGET)
            mark(f'Copy complete. Next compare SHA-256 of each installed file to checked archive {z}.')
        else:mark('Existing portable tree detected. Verifying without writing.')
        manifest=[]
        for p,i in expected.items():
            target=TARGET/p
            with archive.open(i,'r') as srcfile:
                ref=hashlib.file_digest(srcfile,'sha256').hexdigest()
            if digest(target)!=ref:
                raise RuntimeError(f'Bad file {p}')
            manifest.append(f'{ref}  {p.as_posix()}\n')
        assert (TARGET/'COPYING.txt').is_file() and (TARGET/'LICENSE').is_file()
    m=CACHE/'portable.sha256'
    m.write_text(''.join(sorted(manifest)),encoding='utf8')
    mark(f'Verified {TARGET}, {len(expected)} files, {sum(i.file_size for i in expected.values())} B, licenses preserved. Manifest {m} sha256={digest(m)}.')
def add_launcher(name):
    path=STUDIO/name/LAUNCH
    assert (TARGET/'shotcut.exe').is_file() and (path.parent/PROJECT).is_file()
    if path.exists() and path.read_bytes()==BAT:
        mark(f'Launcher unchanged {path}.')
        return
    with path.open('xb') as f:f.write(BAT)
    mark(f'Created ASCII CRLF launcher {path}.')
if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('--deploy',action='store_true')
    parser.add_argument('--launchers',nargs='+',choices=SETS)
    args=parser.parse_args()
    if args.deploy:deploy()
    for name in args.launchers or []:add_launcher(name)
