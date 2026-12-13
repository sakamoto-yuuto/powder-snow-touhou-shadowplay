"""Build and independently validate the two unlabelled side-by-side masters."""
import argparse
from dataclasses import dataclass
import datetime as dt
from fractions import Fraction
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import subprocess as sp
import sys
import tempfile
import time

import numpy as np

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
WORK = Path('workspace/_work')
CACHE = WORK / 'pairs'
MASTERS = WORK / 'masters'
FF7 = ROOT / 'Extras/work/ffmpeg-compat.exe'
FF7_HASH = '2ce797a0f88d7f067180338fb227f7b1928ea727bd9a4d7a1d022f7c52af71a3'
LIVE_SHA = '687f7fc8ac133b54d9cda2c597699aefe4245ab2b738a707cd7126f1e5dd4cc3'
TV_SHA = '5c5f7e324f0c312b086a17df4ea0219936e3a3680bbcbb0ced6cb960e67aa33a'
LIVE_AAC = 'f5bf4b175fa9b61dab0930853cdce3109518baf9be0ff2d83c810f8dc2e40dfe'
TV_AAC = '8c79e867321c90ed58d31b6ef09fa910e1d23f38ad75e63746ee11b3f29a14cc'
TV_OLD_AAC = '9e817f46afe030540ee6fb3ed121d36810751609d032adb65c4841b90bb823d8'
SCALE = ('scale=1920:1080:flags=lanczos+accurate_rnd:in_range=tv:out_range=tv:'
         'in_color_matrix=bt709:out_color_matrix=bt709,setsar=1')
COLOUR = 'h264_metadata=colour_primaries=1:transfer_characteristics=1:matrix_coefficients=1:video_full_range_flag=0'
BASE = ['-nostdin', '-hide_banner', '-v', 'error', '-xerror']
PROBE = ['ffprobe', '-v', 'error']
sys.path.insert(0, str(ROOT / 'Telecast'))
import cue as tvcue


def need(ok, details):
    if not ok:
        raise ValueError(details)


def log(*args):
    line = f'{dt.datetime.now().astimezone().isoformat(timespec="seconds")} PAIR {os.getpid()} ' + ' '.join(map(str, args))
    with (HERE / 'HANDOFF.md').open('a', encoding='utf8') as stream:
        print(line, file=stream)
    print(line, flush=True)


def sha(path):
    with path.open('rb') as f:
        return hashlib.file_digest(f, 'sha256').hexdigest()


def save(path, data):
    need(path.parent == HERE and not path.is_symlink(), path)
    temp = path.with_suffix(f'.{os.getpid()}.pending')
    with temp.open('x', encoding='utf8') as f:
        json.dump(data, f, ensure_ascii=False, indent=2, allow_nan=False)
        f.write('\n')
    os.replace(temp, path)


def capture(*args):
    return sp.check_output(list(map(str, args)), stdin=sp.DEVNULL, encoding='utf8').strip()


def run(args, directory):
    argv = list(map(str, args))
    then = time.monotonic()
    with sp.Popen(argv, cwd=directory, stdin=sp.DEVNULL, stdout=sp.PIPE,
                  stderr=sp.STDOUT, encoding='utf8', errors='replace') as proc:
        log('PID', proc.pid, 'cwd', directory, sp.list2cmdline(argv))
        for row in proc.stdout:
            if row.startswith('frame=') or '=' not in row:
                log('PID', proc.pid, row.strip())
        rc = proc.wait()
        elapsed = round(time.monotonic() - then, 3)
        log('PID', proc.pid, 'exit', rc, 'elapsed', elapsed)
        if rc:
            raise sp.CalledProcessError(rc, argv)
    return elapsed


@dataclass(frozen=True)
class Edition:
    key: str
    source: Path
    drawing: str
    count: int
    left_count: int
    left_rate: int
    source_sha: str
    audio_sha: str

    @property
    def tv(self):
        return self.key == 'TV'

    @property
    def name(self):
        return self.key + '-and-Silhouette'


@dataclass(frozen=True)
class Clip:
    edition: Edition
    right: Path
    start: int
    count: int
    trial: bool

    @property
    def reaches_tail(self):
        return self.start * 60 + self.count == self.edition.count


def setup(key):
    if key == 'Live':
        source, = Path('inputs').glob('*Live Ver*.flv')
        return Edition(key, source, 'POWDER-SNOW.mp4', 27072, 13536, 30, LIVE_SHA, LIVE_AAC)
    need(key == 'TV', key)
    return Edition(key, tvcue.FTRACK, 'POWDER-SNOW-TV.mp4', 26790, 4464, 10, TV_SHA, TV_AAC)


def make_sample(take, seek, n):
    need(0 <= seek and 60 <= n <= 240 and 60*seek+n <= take.count, (seek, n))
    return Clip(take, ROOT / 'out' / take.drawing, seek, n, True)


def left_index(take, i):
    need(0 <= i < take.count, i)
    return min(4461, max(0, (i-1)//6)) if take.tv else i//2


def streams(path):
    info = json.loads(capture(*PROBE, '-show_chapters', '-show_entries',
        'stream=codec_type,codec_name,width,height,profile,pix_fmt,color_range,color_space,color_transfer,'
        'color_primaries,time_base,start_pts,duration_ts,duration,nb_frames,r_frame_rate,avg_frame_rate,'
        'sample_aspect_ratio,sample_rate,channels', '-of', 'json', path))
    v, a = info['streams']
    need(v['codec_type'] == 'video' and a['codec_type'] == 'audio', path)
    return v, a, info.get('chapters', [])


def packets(path, kind):
    fields = 'packet=pts,duration' if kind == 'v' else 'packet=pts,dts,duration,data_hash,size,flags:packet_side_data'
    extra = ['-show_data_hash', 'SHA256'] if kind == 'a' else []
    return json.loads(capture(*PROBE, '-select_streams', kind + ':0', '-show_entries', fields,
                              *extra, '-of', 'json', path))['packets']


def audiohash(path):
    return capture('ffmpeg', *BASE, '-i', path, '-map', '0:a:0', '-c:a', 'copy', '-f', 'hash',
                   '-hash', 'sha256', '-').split('=')[-1].lower()


def validate_pts(rows, time_base, count):
    step = 1 / (60 * Fraction(time_base))
    need(step.denominator == 1 and len(rows) == count, (step, count, len(rows)))
    step = int(step)
    for i, row in enumerate(sorted(rows, key=lambda r: r['pts'])):
        need((row['pts'], row['duration']) == (step*i, step), (i, row))


def clock(path, n, output):
    v, a, chapters = streams(path)
    need((v['width'], v['height'], int(v['nb_frames']), v['start_pts']) ==
         (3840 if output else 1920, 1080, n, 0), (path, v))
    need(v['r_frame_rate'] == v['avg_frame_rate'] == '60/1' and
         v['duration_ts'] * Fraction(v['time_base']) == Fraction(n, 60), (path, v))
    need((a['codec_name'], a['channels'], a['sample_rate'], a['time_base']) ==
         ('aac', 2, '48000', '1/48000'), (path, a))
    if output:
        need(not chapters and v['codec_name'] == 'h264' and v['profile'] == 'High' and
             v['pix_fmt'] == 'yuv420p' and v['time_base'] == '1/60000' and
             v['color_range'] == 'tv' and v['sample_aspect_ratio'] == '1:1' and
             all(v.get(k) == 'bt709' for k in ('color_space','color_transfer','color_primaries')), v)
    validate_pts(packets(path, 'v'), v['time_base'], n)
    return v, a


def preflight(clip):
    take = clip.edition
    need(sha(take.source) == take.source_sha, ('Original changed', take.source))
    v, _, _ = streams(take.source)
    need((v['width'], v['height'], int(v['nb_frames']), v['color_space'], v['color_range']) ==
         ((640, 360) if take.tv else (1280, 720)) + (take.left_count, 'bt709', 'tv'), v)
    tick = Fraction(v['time_base'])
    raw = sorted(p['pts'] for p in packets(take.source, 'v'))
    need(len(raw) == take.left_count, 'source frame count')
    deviation = max(abs(float(tick*p) - (i/take.left_rate + (.012 if take.tv else 0)))
                    for i, p in enumerate(raw))
    need(deviation < (.000001 if take.tv else .0011), ('source clock drift', deviation))
    drawing_hash = sha(clip.right)
    _, right_audio = clock(clip.right, take.count, False)
    expected = TV_OLD_AAC if take.tv and clip.trial else take.audio_sha
    need(audiohash(clip.right) == expected, ('Wrong master AAC', clip.right, expected))
    need(abs(float(right_audio['duration']) - take.count/60) < .03, right_audio)
    log('Checked original, drawing, source clock and AAC', take.key, drawing_hash, expected)
    return dict(drawing=drawing_hash, source_sha256=take.source_sha, source_audio='SHA256='+expected,
                max_input_jitter_s=deviation)


def inputs(exe, clip):
    cmd = [exe, *BASE, '-n', '-progress', 'pipe:1', '-stats_period', '30',
           '-filter_complex_threads', '2']
    for source, threads in ((clip.edition.source, 2), (clip.right, 3)):
        if clip.start:
            cmd.extend(['-ss', str(clip.start)])
        cmd.extend(['-threads', str(threads), '-i', source])
    return cmd


def layout(clip):
    n = clip.count
    tv = clip.edition.tv
    left_count = 4462-10*clip.start if tv else 13536-30*clip.start
    retime = '6*N+1' if tv else '2*N'
    return (
        f'[0:v]trim=end_frame={left_count},{SCALE},settb=1/60,tpad=stop_mode=clone:stop={5 if tv else 2},'
        f'setpts={retime},fps=60:start_time=0:round=near,trim=end_frame={n},setpts=N[left];'
        f'[1:v]trim=end_frame={n},settb=1/60,setpts=N,setsar=1[right];'
        '[left][right]hstack=inputs=2:shortest=1,format=yuv420p,'
        'setparams=range=limited:color_primaries=bt709:color_trc=bt709:colorspace=bt709[pair]')


def encode_args(clip, target, cq, software):
    if software:
        encoder = ['-c:v','libx264','-preset','fast','-crf','12','-tune','animation','-threads','4']
    else:
        encoder = ['-c:v','h264_nvenc','-gpu','0','-preset','p6','-tune','hq','-rc','vbr',
                   '-cq',str(cq),'-b:v','0','-maxrate',('135M' if clip.edition.tv else '80M'),
                   '-bufsize',('270M' if clip.edition.tv else '160M'),'-bf','3',
                   '-rc-lookahead','16','-multipass','qres','-spatial-aq','1','-aq-strength','6']
    return [*inputs('ffmpeg' if software else FF7, clip),
            '-filter_complex',layout(clip),'-map','[pair]','-map','1:a:0','-c:a','copy',
            '-map_metadata','-1','-map_chapters','-1','-r','60','-fps_mode','cfr',
            '-video_track_timescale','60000','-colorspace','bt709','-color_range','tv',
            '-color_primaries','bt709','-color_trc','bt709','-profile:v','high',
            '-pix_fmt','yuv420p','-g','120',*encoder,'-bsf:v',COLOUR,'-movflags','+faststart+write_colr',
            *(['-t',str(clip.count/60)] if clip.trial else []),target]


def elementary_colour(path):
    """Read H.264 VUI separately so an MP4 colr atom alone cannot satisfy the test."""
    raw = sp.check_output(['ffmpeg', *BASE, '-i', path, '-map', '0:v:0', '-c:v', 'copy',
                           '-frames:v', '2', '-bsf:v', 'h264_mp4toannexb', '-f', 'h264', '-'],
                          stdin=sp.DEVNULL)
    keys = ('color_space', 'color_primaries', 'color_transfer', 'color_range')
    args = [*PROBE, '-f', 'h264', '-show_entries', 'stream='+','.join(keys), '-of', 'json', 'pipe:0']
    fields, = json.loads(sp.check_output(args, input=raw))['streams']
    need(tuple(fields.get(k) for k in keys) == ('bt709', 'bt709', 'bt709', 'tv'), fields)
    return fields


def match_audio(orig, copy, trial=False, start=0):
    need(orig and copy, 'No audio packets')
    if not trial:
        need(len(orig) == len(copy), ('AAC packet count', len(orig), len(copy)))
        for k, (before, after) in enumerate(zip(orig, copy)):
            need(before == after, ('AAC packet modified', k, before, after))
        return 0
    pts = copy[0]['pts'] + start*48000
    offset = next((i for i, row in enumerate(orig) if row['pts'] == pts), None)
    need(offset is not None and offset + len(copy) <= len(orig), ('AAC offset', pts, copy[0]))
    for i, row in enumerate(copy):
        before = orig[offset+i]
        need(row['pts'] == before['pts']-start*48000 and
             row['dts'] == before['dts']-start*48000 and
             row['data_hash'] == before['data_hash'], ('AAC excerpt', i, before, row))
    return offset


def verify_audio(clip, path):
    before = packets(clip.right, 'a')
    after = packets(path, 'a')
    offset = match_audio(before, after, clip.trial, clip.start)
    digest = audiohash(path)
    if not clip.trial:
        need(digest == clip.edition.audio_sha, ('Unexpected AAC payload', digest))
    log('Verified', len(after), 'AAC packets against drawing at offset', offset, digest)
    return dict(audio_packets_checked=len(after), output_audio='SHA256='+digest,
                audio_packet_offset=offset, first_audio_packet=after[0], last_audio_packet=after[-1])


def cuts(clip):
    if clip.edition.tv:
        frames = [*tvcue.marks, 26767, 26773]
    else:
        rows = (ROOT / 'cuts/film.txt').read_text('utf-8-sig').splitlines()
        frames = [round(float(row.split()[0])*60) for row in rows if row.strip() and not row.startswith('#')]
    start = clip.start*60
    return sorted({0, clip.count-1, *(i-start for i in frames if start <= i < start+clip.count)})


def stats(file, clip):
    scores = []
    with file.open('r', encoding='ascii') as f:
        for i, row in enumerate(f, 1):
            item = re.search(r'^n:(\d+)\s+.*?\bAll:([0-9.]+)', row)
            need(item and int(item[1]) == i, (file, i, row))
            scores.append(float(item[2]))
    need(len(scores) == clip.count, (file, len(scores), clip.count))
    worst = min(scores)
    result = dict(checked_frames=len(scores), min_ssim=worst, mean_ssim=sum(scores) / len(scores),
                  worst_f=scores.index(worst), below_97=sum(s < .97 for s in scores))
    log(file.name, result)
    need(worst >= .97 and result['mean_ssim'] > .996, (file, result))
    result['boundary_min_ssim'] = {str(clip.start*60+i): min(scores[max(0, i-3):i+4]) for i in cuts(clip)}
    return result


def compare(clip, path, tmp):
    # Independent reference uses true timestamps and 60 Hz trim, unlike the index-based encoder.
    n = clip.count
    cut = min(n, 26773-60*clip.start) if clip.edition.tv else n
    ref = (f'[0:v]{SCALE},fps=60:start_time=0:round=near,trim=end_frame={cut},'
           f'tpad=stop_mode=clone:stop={n-cut},settb=1/60[left];'
           f'[1:v]trim=end_frame={n},settb=1/60,setsar=1[right];'
           '[2:v]settb=1/60,split=2[p][q];'
           '[p]crop=1920:1080:0:0[l];[q]crop=1920:1080:1920:0[r];'
           '[l][left]ssim=stats_file=left.log:shortest=1[ol];'
           '[r][right]ssim=stats_file=right.log:shortest=1[or]')
    args = [*inputs('ffmpeg', clip), '-threads','4','-i',path,'-filter_complex',ref,
            '-map','[ol]','-map','[or]','-map','2:a:0','-fps_mode','passthrough','-f','null','NUL']
    elapsed = run(args, tmp)
    return dict(decoded_s=elapsed, **{s:stats(tmp/(s+'.log'), clip) for s in ('left','right')})



def luma(path, start, count, rate):
    # Decode native frames by absolute PTS without fps, using 640x360 as a shared luma grid.
    layers = [f'settb=1/{rate}', f'trim=start_pts={start}']
    if rate == 60:
        layers += ['crop=1920:1080:0:0']
    if rate != 10:
        layers += ['scale=640:360:flags=area','format=yuv420p']
    layers += ['extractplanes=y']
    args = ['ffmpeg', *BASE, '-copyts','-ss',str(max(0, start//rate-1)),'-threads','2',
            '-i',path,'-an','-filter_threads','1','-vf',','.join(layers),'-frames:v',str(count),
            '-fps_mode','passthrough','-threads','1','-f','rawvideo','pipe:1']
    return np.frombuffer(sp.check_output(args, stdin=sp.DEVNULL), dtype='u1').reshape(count,360,640).astype('i2')


def edges(clip, path):
    result = []
    take = clip.edition
    for start, count in [(0, 25), (clip.count-35, 35)]:
        order = [max(take.left_rate*clip.start, left_index(take, 60*clip.start+i))
                 for i in range(start, start+count)]
        hold = take.tv and clip.reaches_tail and start+count == clip.count
        original = luma(take.source, order[0], order[-1]-order[0]+1+2*hold, take.left_rate)
        actual = luma(path, start, count, 60)
        expected = original[np.asarray(order)-order[0]]
        mad = np.abs(actual-expected).mean(axis=(1,2))
        need(mad.max() < 3, ('Unexpected left frame', start+int(mad.argmax()), float(mad.max())))
        entry = dict(start=start, source_indices=order, max_luma_mad=float(mad.max()),
                     distinct_transitions=[])
        for k in range(1, count):
            if order[k] == order[k-1]:
                continue
            changed = np.abs(expected[k]-expected[k-1]) >= 12
            if changed.sum() < 64:
                continue
            for here, other in ((k-1, k), (k, k-1)):
                err = np.abs(actual[here]-expected[here])[changed].mean()
                alt = np.abs(actual[here]-expected[other])[changed].mean()
                need(err < alt, ('Left transition displaced', start+here, err, alt))
            entry['distinct_transitions'].append(start+k)
        if hold:
            need(order[-24] == 4460 and order[-23:] == [4461]*23, 'TV tail hold')
            retained = np.abs(actual[-23:, -32:]-original[-3, -32:]).mean(axis=(1,2))
            removed = np.abs(original[-2:, -32:]-original[-3, -32:]).mean(axis=(1,2))
            need(retained.max() < 3 and removed.min() > 30, 'TV bottom edge')
            entry.update(last_clean_index=4461, held_frames=23,
                         bottom_mad_max=float(retained.max()), excluded_bottom_mad=removed.tolist())
        result.append(entry)
    log('Native luma anchor checks', result)
    return result


@dataclass(frozen=True)
class Delivery:
    drawing: Path
    target: Path
    report: Path
    cache: Path


def delivery(take, mode, installed=False):
    need(mode in ('build', 'check') and (not installed or mode == 'check'),
         'Installed releases are read-only. Use check Live --installed or check TV --installed.')
    media = ROOT / 'out' if installed else MASTERS
    suffix = '.installed.json' if installed else '.check.json'
    return Delivery(media / take.drawing, media / (take.name+'.mp4'),
                    HERE / (take.name+suffix), HERE if installed else CACHE)


def clean(tmp, trial, cache=CACHE):
    need(tmp.resolve().parent == cache.resolve() and tmp.resolve() == tmp, tmp)
    for name in (['probe.mp4'] if trial else []) + ['left.log','right.log']:
        path = tmp / name
        if path.exists():
            need(path.is_file() and not path.is_symlink() and path.resolve().parent == tmp, path)
            path.unlink()
    tmp.rmdir()
    log('Removed only own probe/logs from', tmp)


def execute(clip, mode, cq, software, *, installed=False):
    take = clip.edition
    trial = mode == 'smoke'
    need(trial == clip.trial and not (installed and mode != 'check'), 'Invalid mode')
    if trial:
        cache = CACHE
    else:
        job = delivery(take, mode, installed)
        cache = job.cache
        need(clip.right == job.drawing, 'Mismatched right-hand input')
    if mode != 'check' and not software:
        need(sha(FF7) == FF7_HASH, 'Unexpected compatibility encoder')
    info = preflight(clip)
    if not installed:
        cache.mkdir(parents=True, exist_ok=True)
    need(cache.resolve() == cache, 'Unexpected cache path')
    if not trial:
        target = job.target
        need(target.parent.resolve() == target.parent and target.parent.is_dir(), 'Unexpected output location')
        need(not target.is_symlink() and target.exists() == (mode == 'check'), ('Output state', target, mode))
    tmp = Path(tempfile.mkdtemp(dir=cache, prefix=take.key+'-'))
    if trial:
        target = tmp / 'probe.mp4'
    log(mode, take.key, 'seek', clip.start, 'frames', clip.count, 'work', tmp, 'output', target)
    try:
        if mode != 'check':
            info['encoded_s'] = run(encode_args(clip, target, cq, software), tmp)
            info['encoder'] = 'libx264 CRF12' if software else f'h264_nvenc p6 CQ{cq}'
        digest = sha(target)
        video, audio = clock(target, clip.count, True)
        info.update(video=video, audio=audio, h264_vui=elementary_colour(target))
        info.update(verify_audio(clip, target))
        info.update(mapping=edges(clip, target))
        info.update(compare(clip, target, tmp))
        need(sha(target) == digest and sha(clip.right) == info['drawing'] and
             sha(take.source) == take.source_sha, 'File changed during QA')
        cache_bytes = sum(p.stat().st_size for p in tmp.iterdir())
        need(cache_bytes < 3_000_000_000, cache_bytes)
        info.update(sha256=digest, bytes=target.stat().st_size, cache_bytes=cache_bytes,
                    source_file=str(take.source), drawing_file=str(clip.right), output_file=None if trial else str(target),
                    file=None if trial else str(target), duration_s=clip.count/60,
                    start_s=clip.start, frames=clip.count, decoded=info['right']['checked_frames'],
                    pts_checked=clip.count, trial=trial, verified_at=dt.datetime.now().astimezone().isoformat())
        log('Checked', take.key, clip.count, 'frames, bytes', info['bytes'], 'cache', cache_bytes, digest)
        return info
    finally:
        clean(tmp, trial, cache)


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('mode', choices=['smoke', 'build', 'check'])
    cli.add_argument('edition', choices=['Live','TV'])
    cli.add_argument('--cq', type=int, choices=[12,13])
    cli.add_argument('--software', action='store_true')
    cli.add_argument('--installed', action='store_true',
                     help='check only: read both MP4s from Film/out, keep workspace/_work untouched')
    args = cli.parse_args()
    if args.installed and (args.mode != 'check' or args.software or args.cq is not None):
        cli.error('--installed is only for check, without encoder options')
    take = setup(args.edition)
    if args.cq is None:
        args.cq = 12 if take.tv else 13
    log('Starting', sys.executable, sp.list2cmdline(sys.argv), 'FFmpeg', shutil.which('ffmpeg'))
    if args.mode == 'smoke':
        report = HERE / (take.name+'.smoke.json')
        checks = []
        for seek in [0, 444 if take.tv else 449]:
            clip = make_sample(take, seek, take.count-seek*60 if seek else 120)
            checks.append(execute(clip, args.mode, args.cq, args.software))
            save(report, checks)
    else:
        job = delivery(take, args.mode, args.installed)
        clip = Clip(take, job.drawing, 0, take.count, False)
        report = job.report
        save(report, execute(clip, args.mode, args.cq, args.software, installed=args.installed))
    log('Complete', args.mode, take.key, report)


if __name__ == '__main__':
    try:
        main()
    except Exception as error:
        log('FAILED', repr(error))
        raise
