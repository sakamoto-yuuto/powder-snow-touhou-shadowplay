"""Read-only media checks and two-frame smoke test against the deployed portable engine."""
from argparse import ArgumentParser
import json,os,sys,zipfile,re
from project import STUDIO,SETS,HERE,CACHE,PROJECT,media_files,mark
from portable import TARGET,BAT,LAUNCH,digest
from picture_check import inspect_project,metrics
import engine
def audit(name):
    d=STUDIO/name
    path=d/PROJECT
    report=inspect_project(d,name)
    width,height,n,audio_n=report['shape']
    assert (d/LAUNCH).read_bytes()==BAT
    guide=(STUDIO/'Tools'/'README.md').read_text('utf8')
    for link in re.findall(r'\]\(([^)]+)\)',guide):
        if '://' not in link:assert (STUDIO/'Tools'/link).is_file()
    manifest=CACHE/'portable.sha256'
    hashes={line[66:]:line[:64] for line in manifest.read_text(encoding='utf8').splitlines()}
    for fn in ('shotcut.exe','melt.exe','libmlt-7.dll','lib/mlt/libmltxml.dll',
               'lib/mlt/libmltavformat.dll','lib/mlt/libmltqt6.dll','COPYING.txt','LICENSE'):
        assert digest(TARGET/fn)==hashes[fn],fn
    engine.TOOL=TARGET
    movie=engine.render(path,'portable-'+name,97,98)
    result=metrics(d,movie,width,height,97)
    assert result['max']<=5 and result['output_alpha_min']==255
    report.update(launcher=LAUNCH,launcher_sha256=digest(d/LAUNCH),engine=str(TARGET/'melt.exe'),
                  manifest_items=len(hashes),packaged_render=result)
    for suffix in ['picture','sound']:
        prev=json.loads((HERE/f'master-{name}-{suffix}.json').read_text(encoding='utf8'))
        assert prev['project_sha256']==report['project_sha256']
        if suffix=='picture':
            assert len(prev['checks'])==10
            assert all(x['max']<=5 and x['output_alpha_min']==255 for x in prev['checks'])
            report['max_channel_error']=max(x['max'] for x in prev['checks'])
            report['max_opaque_type_error']=max(x['ink_max'] for x in prev['checks'])
        else:
            assert prev['pass']
            report['samples_per_channel']=prev['output_samples_per_channel']
            report['aac_advance_frames']=prev.get('aac_clock',{}).get('max_advance_frames',0)
    dest=HERE/f'audit-{name}.json'
    dest.write_text(json.dumps(report,indent=2,ensure_ascii=False)+'\n',encoding='utf8')
    mark(f'Portable audit passed {dest} {report["project_sha256"]}.')
if __name__=='__main__':
    p=ArgumentParser()
    p.add_argument('names',nargs='+',choices=SETS)
    a=p.parse_args()
    for name in a.names:audit(name)
