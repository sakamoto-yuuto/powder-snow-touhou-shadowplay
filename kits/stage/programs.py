"""Assemble original GLSL 4.30 programs as strings without creating a GPU context."""
from pathlib import Path
ROOT=Path(__file__).resolve().parent/'shaders'

def patch(text, old, new):
    if text.count(old) != 1:
        raise ValueError(f'Expected exactly one shader insertion point for {old!r}')
    return text.replace(old,new)

def src(p):return (ROOT/p).read_text('utf8')
def concert_fragment():
    shader=src('light.frag')
    shader=patch(shader, 'uniform float soprano;','''uniform float soprano;
uniform float level;
uniform float macro;
uniform float pair;
uniform float solo;
uniform float burst;
uniform float shut;
uniform vec4 opal;
uniform float warmth;
uniform float cue;
uniform vec3 viewer;''')
    shader=patch(shader, 'vec3 V=normalize(eye);','vec3 V=normalize(viewer-wp);')
    shader=patch(shader, '    if(mode==1) {',src('concert.glsl')+'\n    if(mode==1) {')
    return shader

def programs():
    """Yield (program name, stage-to-source mapping)."""
    for vert, frag in [('house','house'),('gem','gem'),('snow','snow'),('lens','light'),
                       ('key','key'),('umbra','key')]:
        yield vert, dict(vertex_shader=src(vert+'.vert'), fragment_shader=src(frag+'.frag'))
    yield 'actor', dict(vertex_shader=src('actor.vert'), fragment_shader=concert_fragment())
    for frag in ['pen','haze','combine','soften','print','afterglow']:
        yield frag, dict(vertex_shader=src('screen.vert'), fragment_shader=src(frag+'.frag'))
    ink=patch(src('pen.frag'),'outputpixel=vec4(bg,background==2?0.:1.);','outputpixel=vec4(0.);')
    yield 'stage-ink', dict(vertex_shader=src('screen.vert'), fragment_shader=ink)
    for name in ['angles','limit']:
        yield name, dict(compute_shader=src(name+'.comp'))

if __name__ == '__main__':
    for name, stages in programs():
        print(name, {stage:len(code) for stage,code in stages.items()})
