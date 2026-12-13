"""Look up simultaneous plates from TV's receipt and verify both runs in the bundled MLT."""
from project import STUDIO,HERE,PROJECT,mark,json
from picture_check import inspect_project,metrics
from portable import TARGET
import engine
def main():
    engine.TOOL=TARGET
    folder=STUDIO/'TV'
    report=inspect_project(folder,'TV')
    width,height,n,an=report['shape']
    info=json.loads((folder/'02-Type.mov.json').read_text(encoding='utf-8-sig'))
    runs=[]
    for f,count,*_ in info['frames_sample']:
        if count<=1:continue
        if not runs or f>runs[-1][-1]+30:runs.append([])
        runs[-1].append(f)
    assert runs
    report.update(overlap_frames=info['dual'],sampled_runs=runs,checks=[])
    for run in runs:
        frame=run[len(run)//2]
        movie=engine.render(folder/PROJECT,f'TV-overlap-{frame}',frame,frame+1)
        result=metrics(folder,movie,width,height,frame)
        assert result['max']<=5 and result['output_alpha_min']==255 and result['edge']>0
        report['checks'].append(result)
        mark(f'TV overlapping type at frame {frame} {result}')
    target=HERE/'master-TV-overlap.json'
    target.write_text(json.dumps(report,indent=2,ensure_ascii=False)+'\n',encoding='utf8')
    mark(f'TV overlap checks complete {target}.')
if __name__=='__main__':main()
