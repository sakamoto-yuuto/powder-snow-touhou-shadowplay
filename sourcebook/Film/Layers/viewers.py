"""On Windows, report the app names sharing only our existing delivery files. Never close any window."""
from ctypes import *
from ctypes.wintypes import *
from pathlib import Path
import sys
class Process(Structure):
    _fields_=[('pid',DWORD),('opened',FILETIME)]
class Application(Structure):
    _fields_=[('proc', Process),('name',WCHAR*256),('service',WCHAR*64),('type',DWORD),('status',DWORD),('session',DWORD),('can_restart',BOOL)]
def apps(path):
    rm=WinDLL('rstrtmgr')
    key=create_unicode_buffer(33);handle=DWORD()
    result=rm.RmStartSession(byref(handle),0,key)
    if result:raise WinError(result)
    try:
        files=(LPCWSTR*1)(str(path))
        result=rm.RmRegisterResources(handle,1,files,0,None,0,None)
        if result:raise WinError(result)
        count=UINT();needed=UINT();reasons=DWORD()
        result=rm.RmGetList(handle,byref(needed),byref(count),None,byref(reasons))
        if result==0:return []
        if result!=234:raise WinError(result)
        data=(Application*needed.value)()
        count.value=needed.value
        result=rm.RmGetList(handle,byref(needed),byref(count),data,byref(reasons))
        if result:raise WinError(result)
        return [(a.proc.pid,a.name)for a in data[:count.value]]
    finally:rm.RmEndSession(handle)
if __name__=='__main__':
    dest=Path(__file__).resolve().parents[1]/'out'
    for p in dest.iterdir():
        if p.is_file()and p.suffix in ('.mp4','.checked') and p.resolve().parent==dest and p.stat().st_size>200000000:
            print(p.name,p.stat().st_file_attributes,p.stat().st_size,apps(p),flush=True)
