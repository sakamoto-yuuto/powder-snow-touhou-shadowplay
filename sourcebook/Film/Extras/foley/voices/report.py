from edges import *

def round6(x): return round(float(x),6)
def clockfit(data,a,b):
    t=data[:,0]
    m=(t>=a)&(t<=b)&(abs(data[:,5])>.11)&(abs(data[:,4]-1.87)<.02)
    c=np.polyfit(t[m],data[m,4],1)
    for _ in range(5):
        ok=(np.abs(np.polyval(c,t)-data[:,4])<.00029)&m
        c=np.polyfit(t[ok],data[ok,4],1)
    resid=np.abs(np.polyval(c,t[ok])-data[ok,4])*1000
    return dict(intercept_s=round(float(c[1]),9),drift=round(float(c[0]),12),
                fit_anchors=int(sum(ok)),candidate_anchors=int(sum(m)),
                retained_abs_error_ms_p95=round(float(np.quantile(resid,.95)),4))
def convert(t,s):return round6(t+t*s['drift']+s['intercept_s'])
def inverse(e,s):return round6((e-s['intercept_s'])/(1.+s['drift']))
def stats(rows,a,b):
    mask=(rows[:,0]>=a)&(rows[:,0]<b)
    z=rows[mask]
    if not len(z): return {}
    return dict(n=len(z),mid_median=round6(np.median(abs(z[:,2]))),side_median=round6(np.median(abs(z[:,5]))),
                best_peak_over_rms_min=round6(np.min(np.maximum(z[:,3],z[:,6]))))
events=[
 (167.40,167.86,'三声敲门，起点分别约 167.40、167.60、167.80'),
 (198.38,198.88,'短吸气与哽咽'),(200.34,200.98,'再次抽泣'),
 (226.62,230.84,'掌声涌起，叠入间奏，渐弱范围为听感估计'),
 (229.79,230.12,'倒吸气'),(230.69,232.15,'女声提到藤井'),(232.64,233.34,'男声接话'),
 (234.04,234.40,'女声叫由绮'),(234.89,236.19,'女声继续'),(237.22,237.83,'短问句'),
 (246.36,247.24,'女声致歉'),(247.61,248.49,'男声答复'),
 (274.29,276.88,'连续急促喘息'),
 (405.44,406.92,'女声独白 1'),(407.93,409.12,'独白 2'),(409.68,411.23,'独白 3'),
 (411.66,413.35,'独白 4'),(415.54,415.91,'独白短应声'),(416.34,416.90,'独白 5'),
 (417.57,420.02,'独白最后一句'),
 (428.44,431.80,'电视版独立尾音，逐渐衰减'),(431.54,446.485,'蝉声渐入，432.40 后突出'),
 (431.80,432.09,'首个强喘息'),(433.26,433.49,'再次喘息'),
 (434.01,434.36,'脚步及喘息'),(435.30,435.76,'脚步及喘息'),
 (436.04,436.18,'较高人声短气音'),(436.93,437.07,'第二次短气音'),
 (438.99,439.28,'喘气'),(440.08,440.32,'喘气'),(441.23,441.50,'最后一处强喘息'),
 (441.50,446.485,'连续蝉声和环境底声')]
def main():
    rows=np.loadtxt(ROOT/'tv_scan.tsv')
    meta=json.loads((ROOT/'../../../music/score.json').read_text(encoding='utf8'))
    pre=clockfit(rows,5,129.5)
    song=clockfit(rows,130.4,428.21)
    first=130.16
    last=428.44
    sections=[]
    def segment(a,b,s,frame):
        return dict(f_start=a,f_end=b,e_start=convert(a,s),e_end_exclusive=convert(b,s),
                    add_frames_at_60fps=frame,clock=s,correlation=stats(rows,a,b))
    # Deliberately leave the TV-only ambience unmapped.
    segments=[segment(121,first,pre,113),segment(first,last,song,112),
              dict(f_start=last,f_end=446.485,e_start=None,e_end_exclusive=None,add_frames_at_60fps=None,description='TV only')]
    for section in meta['sections']:
        for a,b,s in [(121,first,pre),(first,last,song)]:
            t0=max(a,inverse(section['start'],s));t1=min(b,inverse(section['end'],s))
            if t1<=t0:continue
            sections.append(dict(name=section['name'],f_start=t0,f_end=t1,e_start=convert(t0,s),e_end=convert(t1,s),**stats(rows,t0,t1)))
    def line(a,b):
        fs=inverse(a,song); fe=inverse(b,song)
        return dict(f_start=fs,f_end=fe,e_start=a,e_end=b,f_first_frame=round(fs*60),f_end_frame=round(fe*60),
                    **stats(rows,fs,fe))
    vocals=[dict(id=i['id'],singer=i['singer'],**line(i['voice_start'],i['voice_end'])) for i in meta['lines']]
    vocalises=[line(a,b) for a,b in meta['vocalises']]
    dialogue=[dict(f_start=a,f_end=b,e_start=convert(a,song) if a<last else None,
                   e_end=convert(b,song) if b<=last else None,description=desc) for a,b,desc in events]
    for t in [130.1,130.16,130.20]:
        row=np.loadtxt(ROOT/'entry.tsv')
        print('entry',row[np.argmin(abs(row[:,0]-t))])
    for t in [428.4,428.44,428.5]:
        row=np.loadtxt(ROOT/'exit.tsv')
        print('exit',row[np.argmin(abs(row[:,0]-t))])
    bars=[]
    for j,e in enumerate(meta['downbeats'],1):
        if e<122.87:continue
        k=pre if e<=132 else song
        t=inverse(e,k)
        bars.append(dict(score_bar_1based=j,e_downbeat=e,f_downbeat=t if t<last else None))
    z=rows[(rows[:,0]>=130.5)&(rows[:,0]<=428)]
    dev=1000*abs(z[:,4]-(song['intercept_s']+z[:,0]*song['drift']))
    print('all anchors incl outliers',len(z),np.quantile(dev,[.50,.95,.99,1]))
    summary=dict(f_timebase='TV FLV decoded sample zero, seconds',e_timebase='Live song.m4a decoded sample zero, seconds',
                 formula='E = F * (1 + drift) + intercept_s. All ranges are half-open. No mapping after 428.44.',
                 fps=60,segments=segments,side_anchor_validation=dict(anchors=len(z),median_ms=round6(np.median(dev)),max_ms=round6(max(dev))),
                 sections=sections,sung_lines=vocals,vocalises=vocalises,overlays=dialogue,score_bars=bars)
    (ROOT/'tv_alignment.json').write_text(json.dumps(summary,indent=2,ensure_ascii=False)+'\n',encoding='utf8')
    print('segments',segments)
    log(f'tv_alignment.json 已写 {len(sections)} 段、{len(vocals)} 行歌唱、{len(vocalises)} 无词人声、{len(dialogue)} 声音标记。下一步核对帧差和报告。')
if __name__=='__main__': main()
