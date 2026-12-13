"""Validate launcher path quoting with a silent argument recorder. Never start a GUI."""
from pathlib import Path
import os,subprocess as sp,time
from portable import BAT,LAUNCH
from project import PROJECT,CACHE,HERE,mark
B=CACHE/'中文 测试 & Folder'
D=B/'影画 ! 限定'
TOOLS=B/'Tools'
APP=TOOLS/'Shotcut'
ENV=dict(os.environ,TEMP=str(CACHE),TMP=str(CACHE))
def check():
    APP.mkdir(exist_ok=True,parents=True)
    D.mkdir(exist_ok=True,parents=True)
    code=CACHE/'RecordArguments.cs'
    code.write_text('''using System;
using System.IO;
class RecordArguments {
    static void Main(string[] args) {
        File.WriteAllLines(Path.Combine(AppDomain.CurrentDomain.BaseDirectory,"observed.txt"),args,System.Text.Encoding.UTF8);
    }
}
''',encoding='ascii')
    exe=APP/'shotcut.exe'
    if not exe.exists():
        csc=Path(os.environ['WINDIR'])/'Microsoft.NET/Framework64/v4.0.30319/csc.exe'
        sp.run([str(csc),'/nologo','/target:winexe','/out:'+str(exe),str(code)],check=True,env=ENV,cwd=CACHE,creationflags=sp.CREATE_NO_WINDOW)
    expected=(D/PROJECT)
    expected.write_bytes((CACHE/'fixtures'/'Live'/PROJECT).read_bytes())
    cmd=D/LAUNCH
    cmd.write_bytes(BAT)
    assert cmd.read_bytes().isascii() and b'\n' not in cmd.read_bytes().replace(b'\r\n',b'')
    record=APP/'observed.txt'
    old=record.stat().st_mtime_ns if record.exists() else 0
    run=sp.run(['cmd.exe','/d','/v:off','/c','call',str(cmd)],cwd=CACHE,stdin=sp.DEVNULL,capture_output=True,env=ENV,
               creationflags=sp.CREATE_NO_WINDOW,timeout=20)
    if run.returncode:raise RuntimeError((run.returncode,run.stdout,run.stderr))
    for i in range(150):
        if record.exists() and record.stat().st_mtime_ns>old and record.stat().st_size:break
        time.sleep(.05)
    else:raise RuntimeError('No launch recorded')
    argv=record.read_text(encoding='utf-8-sig').splitlines()
    assert len(argv)==3 and argv[0]=='--appdata' and Path(argv[1]).resolve()==TOOLS/'ShotcutData' and Path(argv[2]).resolve()==expected,argv
    mark(f'Launcher ASCII CRLF, cmd.exe from unrelated cwd with spaces, CJK, ampersand and exclamation passed. No GUI. Arguments {argv}.')
if __name__=='__main__':check()
