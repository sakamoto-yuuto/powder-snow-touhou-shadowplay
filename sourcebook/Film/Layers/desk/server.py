"""Local interactive proof desk. The browser gets rendered PNGs and isolated job IDs only."""
import sys,os,json,time,re,threading,webbrowser,traceback,uuid,argparse,mimetypes,socket,urllib.request,subprocess as sp
from pathlib import Path
from http.server import BaseHTTPRequestHandler,ThreadingHTTPServer
from urllib.parse import urlsplit,parse_qs
from concurrent.futures import ThreadPoolExecutor
DESK=Path(__file__).resolve().parent
sys.path.insert(0,str(DESK.parent))
from unit import HERE,ROOT,ASSETS,CACHE,journal,write
from edit import Viewer,InputError,project,prepare,check
from revise import DELIVER,PREVIEWS
UI=DESK/'ui'
RUN=DESK/'runtime'
APP='PowderSnow.Proof/1'
FILES={'/':('index.html','text/html'),'/index.html':('index.html','text/html'),'/desk.js':('desk.js','application/javascript'),'/desk.css':('desk.css','text/css')}
def worker(job):
    folder=job['dir'];tag=folder.name
    env={**os.environ,'PYTHONUTF8':'1','POWDER_QUARTO':'1'}
    cmd=[str(ROOT/'render/SnowProjector.exe'),'-B','-u',str(HERE/'revise.py'),str(folder)]
    log=folder/'process.log'
    try:
        with log.open('wb')as f:
            with sp.Popen(cmd,stdout=f,stderr=sp.STDOUT,env=env,cwd=ROOT,creationflags=getattr(sp,'CREATE_NO_WINDOW',0))as p:
                journal('proof job',tag,'pid',p.pid,sp.list2cmdline(cmd),'log',log)
                rc=p.wait()
        job['exit']=rc
        if rc!=0:journal('proof job stopped',tag,rc)
        else:journal('proof job done',tag)
    except Exception:
        traceback.print_exc();job['exit']=-1
def lookup(token):
    check(isinstance(token,str)and re.fullmatch('[a-f0-9]{32}',token),'请检查任务编号。')
    with lock:
        e=jobs.get(token)
        if e is not None:return e
        for parent in [PREVIEWS,DELIVER]:
            if not parent.is_dir():continue
            for d in parent.glob('*-'+token):
                if d.is_symlink()or not d.is_dir()or d.resolve().parent!=parent.resolve():continue
                if not(d/'progress.json').is_file()or not(d/'edit.json').is_file():continue
                e={'dir':d,'exit':'restarted'};jobs[token]=e
                return e
    raise InputError('找不到这次导出，请重新提交。')
def submit(request):
    ed,updates=prepare(request,True)
    kind,key=request['kind'],request['id']
    gfx.submit(view.update,ed,updates).result(timeout=44)
    with lock:
        check(not any(d.get('exit')is None for d in jobs.values()),'有一个任务正在生成中，请等它结束。')
        token=uuid.uuid4().hex
        folder=(PREVIEWS if kind=='preview'else DELIVER)/(time.strftime('%Y%m%d-%H%M%S')+'-'+ed+'-'+(key if kind!='full'else 'All')+'-'+token)
        folder.mkdir(parents=True,exist_ok=False)
        write(folder/'edit.json',dict(edition=ed,id=key,kind=kind,edits=updates))
        write(folder/'progress.json',dict(state='working',progress=.002,note='正在打开影片和字库'))
        e=jobs[token]={'dir':folder,'exit':None}
        queue.submit(worker,e)
        return token
def status(token):
    job=lookup(token)
    d=job['dir']
    rec=json.loads((d/'progress.json').read_text('utf8'))
    if rec['state']=='working' and job.get('exit')is not None:
        if job['exit']!='restarted' or time.time()-(d/'progress.json').stat().st_mtime>240:
            rec.update(state='failed',note='进程已经中断，请重新提交。之前的成片保持原样。')
    rec['folder']=str(d)
    rec['media']=('/api/media?job='+token)if rec['state']=='done'and rec.get('media')=='Preview.mp4'else ''
    return rec
class Handler(BaseHTTPRequestHandler):
    server_version='ProofDesk'
    def log_message(self,*msg):pass
    def setup(self):
        super().setup();self.connection.settimeout(65)
    def header(self,code,mime,length,extra=None):
        self.send_response(code)
        self.send_header('Content-Type',mime)
        self.send_header('Content-Length',str(length))
        self.send_header('Cache-Control','no-store')
        self.send_header('Cross-Origin-Resource-Policy','same-origin')
        self.send_header('X-Content-Type-Options','nosniff')
        self.send_header('X-Frame-Options','DENY')
        self.send_header('Referrer-Policy','no-referrer')
        for k,v in (extra or {}).items():self.send_header(k,v)
        self.end_headers()
    def send(self,b,mime,code=200):
        self.header(code,mime,len(b))
        if self.command!='HEAD':self.wfile.write(b)
    def obj(self,item,status=200):
        self.send(json.dumps(item,ensure_ascii=False).encode('utf-8'),'application/json; charset=utf-8',status)
    def preview(self,token):
        d=lookup(token)['dir'];file=d/'Preview.mp4'
        check(status(token)['media']and file.is_file() and file.resolve().parent==d.resolve() and d.parent==PREVIEWS,'预览尚未生成。')
        size=file.stat().st_size
        x=0;y=size-1;code=200;extra={'Accept-Ranges':'bytes'}
        if 'Range'in self.headers:
            m=re.fullmatch(r'bytes=(\d*)-(\d*)',self.headers['Range'])
            if not m or not any(m.groups()):
                self.header(416,'video/mp4',0,{'Content-Range':f'bytes */{size}'});return
            a,b=m.groups()
            if not a:x=max(0,size-int(b))
            else:x=int(a);y=min(y,int(b)if b else y)
            if x>y or x>=size:
                self.header(416,'video/mp4',0,{'Content-Range':f'bytes */{size}'});return
            code=206;extra['Content-Range']=f'bytes {x}-{y}/{size}'
        n=y-x+1;self.header(code,'video/mp4',n,extra)
        if self.command=='HEAD':return
        with file.open('rb')as f:
            f.seek(x)
            while n:
                data=f.read(min(n,128*1024))
                if not data:return
                self.wfile.write(data);n-=len(data)
    def route(self,post):
        global last_use
        try:
            host=self.headers.get('Host','')
            if host!=self.server.address or self.headers.get('Origin','http://'+host)!='http://'+host or self.headers.get('Sec-Fetch-Site','none')not in('same-origin','none'):
                self.obj({'error':'限本机校样室访问。'},403);return
            u=urlsplit(self.path)
            check(not u.netloc and len(self.path)<180,'路径格式有误。')
            path=u.path;qs=parse_qs(u.query)
            last_use=time.monotonic()
            if not post:
                token=qs.get('job',[''])[0]
                if path in FILES:
                    file,mime=FILES[path]
                    return self.send((UI/file).read_bytes(),mime+'; charset=utf-8')
                if path=='/api/health':return self.obj({'app':APP,'pid':os.getpid()})
                if path=='/api/project':return self.obj(project(qs.get('edition',['Live'])[0]))
                if path=='/api/status':return self.obj(status(token))
                if path=='/api/media':return self.preview(token)
            else:
                check(self.headers.get_content_type()=='application/json' and not self.headers.get('Transfer-Encoding'),'只接受本机的 JSON 编辑请求。')
                n=self.headers.get('Content-Length','')
                check(n.isdigit()and len(n)<8 and 0<int(n)<=100000,'请求大小不合适。')
                data=json.loads(self.rfile.read(int(n)))
                check(type(data)is dict,'草稿格式无效。')
                if path=='/api/frame':
                    result=gfx.submit(view.still,data).result(timeout=55)
                    return self.send(result,'image/png')
                if path=='/api/render':return self.obj({'job':submit(data)},202)
                if path=='/api/reveal':
                    d=lookup(data.get('job'))['dir']
                    check(d.resolve().parent in (DELIVER.resolve(),PREVIEWS.resolve())and d.is_dir(),'导出文件夹已移走。')
                    os.startfile(str(d))
                    return self.obj({'ok':True})
            self.obj({'error':'没有此页面。'},404)
        except (BrokenPipeError,ConnectionResetError,ConnectionAbortedError):pass
        except InputError as e:self.obj({'error':str(e)},422)
        except (UnicodeError,json.JSONDecodeError):self.obj({'error':'请求内容需要 UTF-8 编码。'},400)
        except (TimeoutError,sp.TimeoutExpired):self.obj({'error':'渲染器响应超时，请稍后再试。'},503)
        except Exception:
            traceback.print_exc();self.obj({'error':'本次处理失败，原片未改动。请查看校样室运行记录。'},500)
    def do_GET(self):self.route(False)
    do_HEAD=do_GET
    def do_POST(self):self.route(True)
class Local(ThreadingHTTPServer):
    allow_reuse_address=False
    def server_bind(self):
        if hasattr(socket,'SO_EXCLUSIVEADDRUSE'):
            self.socket.setsockopt(socket.SOL_SOCKET,socket.SO_EXCLUSIVEADDRUSE,1)
        super().server_bind()
def main():
    global gfx,queue,jobs,view,lock,last_use
    a=argparse.ArgumentParser()
    a.add_argument('--port',type=int,default=48561)
    a.add_argument('--open',action='store_true')
    a.add_argument('--idle',type=int,default=5400)
    o=a.parse_args()
    RUN.mkdir(exist_ok=True)
    for port in range(o.port,o.port+10):
        host=f'127.0.0.1:{port}';url='http://'+host
        try:
            app=Local(('127.0.0.1',port),Handler)
            break
        except OSError:
            try:
                req=urllib.request.build_opener(urllib.request.ProxyHandler({}))
                with req.open(url+'/api/health',timeout=.6)as r:
                    if json.loads(r.read(512))['app']==APP:
                        if o.open:webbrowser.open(url)
                        return
            except Exception:continue
    else:raise RuntimeError('No local port available')
    app.address=host;app.timeout=.5
    gfx=ThreadPoolExecutor(max_workers=1,thread_name_prefix='Projection')
    queue=ThreadPoolExecutor(max_workers=1,thread_name_prefix='Printing')
    jobs={};view=Viewer();lock=threading.Lock();last_use=time.monotonic()
    stop=RUN/f'stop.{os.getpid()}'
    receipt=RUN/f'listen-{os.getpid()}.json'
    write(receipt,dict(pid=os.getpid(),url=url,stopfile=str(stop)))
    journal('proof desk started',os.getpid(),url,'idle',o.idle,'s',receipt)
    if o.open:webbrowser.open(url)
    try:
        while not stop.exists():
            app.handle_request()
            with lock:working=any(d.get('exit')is None for d in jobs.values())
            if not working and o.idle and time.monotonic()-last_use>o.idle:break
    except KeyboardInterrupt:pass
    finally:
        app.server_close()
        queue.shutdown(wait=True)
        gfx.submit(view.close).result();gfx.shutdown(wait=True)
        stop.unlink(missing_ok=True);receipt.unlink(missing_ok=True)
        journal('proof desk stopped',os.getpid())
if __name__=='__main__':main()
