from gather import *
import re
codes='111_33 113_24 141_11 143_20 33_01 22_22'.split()
def gather():
    html=(p/'raw'/'times.html').read_text()
    log(f'PID {os.getpid()} python throwing_src.py > tossing.log，依次获取 CMU 空手投掷候选。')
    entries=json.loads((p/'sources.json').read_text(encoding='utf8'))
    for code in codes:
        sub=code.split('_')[0]
        i=html.find(code+'.amc')
        fps=re.findall(r'<TD>(\d+)</TD>',html[i:i+400])[0]
        log(f'CMU {code} 确认官方时基 {fps}Hz，获取文件。')
        for name in [sub+'.asf',code+'.amc']:
            if any(d['name']==name for d in entries):continue
            got=get(name,cmu+sub+'/'+name)
            if got:
                entries.append(got)
                (p/'sources.json').write_text(json.dumps(entries,indent=2),encoding='utf8')
    log(f'throwing_src.py 完成，候选清单共 {len(entries)} 项。')
if __name__=='__main__':gather()
