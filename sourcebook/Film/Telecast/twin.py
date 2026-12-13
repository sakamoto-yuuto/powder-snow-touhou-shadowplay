"""Clean side-by-side telecast. Run with 'encode', then 'check'."""
from pathlib import Path
import argparse
import os
import re
import subprocess as sp
import tempfile
import time

import numpy as np

from cue import FTRACK, TOTAL
from proofread import ROOT, WORK, FF, log, require, digest, source_info, release_info, save

DRAWING = ROOT / 'out/POWDER-SNOW-TV.mp4'
DEST = ROOT / 'out/TV-and-Silhouette.mp4'
COMPAT = ROOT / 'Extras/work/ffmpeg-compat.exe'
SCALE = ('scale=1920:1080:flags=lanczos+accurate_rnd:in_range=tv:out_range=tv:'
         'in_color_matrix=bt709:out_color_matrix=bt709,setsar=1')
CLEAN = 4462  # excludes source 4462 and 4463
CUT = CLEAN * 6 + 1  # first discarded 60 Hz slot, 26773


def left_index(frame):
    require(0 <= frame < TOTAL, frame)
    return min(CLEAN - 1, max(0, (frame - 1) // 6))


def run(cmd, cwd):
    started = time.monotonic()
    argv = [str(x) for x in cmd]
    with sp.Popen(argv, stdin=sp.DEVNULL, stdout=sp.PIPE, cwd=cwd, encoding='utf8') as p:
        log('PID', p.pid, 'cwd', cwd, sp.list2cmdline(argv))
        for line in p.stdout:
            if line.startswith('frame='):
                log('PID', p.pid, line.strip())
        if p.wait():
            raise sp.CalledProcessError(p.returncode, argv)
    elapsed = round(time.monotonic() - started, 3)
    log('PID', p.pid, 'completed in', elapsed, 's')
    return elapsed


def inputs(exe, drawing, seek):
    cmd = [exe, *FF[1:], '-n', '-progress', 'pipe:1', '-stats_period', '30',
           '-filter_complex_threads', '2', '-threads', '2']
    if seek:
        cmd += ['-ss', str(seek)]
    return cmd + ['-i', FTRACK, '-threads', '3', '-i', drawing]


def render(path, drawing, frames=TOTAL, clean=CLEAN, seek=0, software=False):
    # tpad uses a frame count before retiming. This also supplies fps with lookahead at EOF.
    # 12 ms rounds to one 60 Hz clock tick. fps extends frame zero back to t=0.
    graph = (f'[0:v]trim=end_frame={clean},{SCALE},settb=1/60,tpad=stop_mode=clone:stop=5,'
             f'setpts=6*N+1,fps=60:start_time=0:round=near,trim=end_frame={frames},setpts=N[left];'
             f'[1:v]trim=end_frame={frames},settb=1/60,setpts=N,setsar=1[right];'
             '[left][right]hstack=inputs=2:shortest=1,format=yuv420p[pair]')
    if software:
        encoder = ['-c:v', 'libx264', '-threads', '5', '-tune', 'animation', '-crf', '13', '-preset', 'fast']
    else:
        require(digest(COMPAT) == '2ce797a0f88d7f067180338fb227f7b1928ea727bd9a4d7a1d022f7c52af71a3',
                'Unexpected NVENC executable')
        encoder = ['-c:v', 'h264_nvenc', '-gpu', '0', '-preset', 'p6', '-tune', 'hq', '-rc', 'vbr',
                   '-cq', '15', '-b:v', '0', '-maxrate', '80M', '-bufsize', '160M', '-bf', '3',
                   '-rc-lookahead', '16', '-multipass', 'qres', '-spatial-aq', '1', '-aq-strength', '6']
    cmd = inputs('ffmpeg' if software else COMPAT, drawing, seek)
    # Short test clips use a zero-based AAC excerpt. The full release copies every packet from input 0.
    if seek:
        cmd += ['-i', FTRACK]
    cmd += ['-filter_complex', graph, '-map', '[pair]', '-map', '2:a:0' if seek else '0:a:0',
            '-map_metadata', '-1', '-map_chapters', '-1', '-c:a', 'copy', '-r', '60', '-fps_mode', 'cfr',
            '-video_track_timescale', '60000', '-colorspace', 'bt709', '-color_trc', 'bt709',
            '-color_primaries', 'bt709', '-color_range', 'tv', '-profile:v', 'high', '-pix_fmt', 'yuv420p',
            '-g', '120', *encoder, '-movflags', '+faststart']
    if frames != TOTAL:
        cmd += ['-t', str(frames / 60)]
    return run([*cmd, path], WORK)


def encode(software=False):
    if DEST.exists():
        raise FileExistsError(DEST)
    source = source_info()
    picture = release_info(DRAWING, 1920, source)
    log('Encode sources', source['sha256'], picture['sha256'])
    stage = DEST.with_suffix(f'.{os.getpid()}.staging.mp4')
    seconds = render(stage, DRAWING, software=software)
    output = release_info(stage, 3840, source)
    require(digest(DRAWING) == picture['sha256'], 'TV master changed during encode')
    if DEST.exists():
        raise FileExistsError(DEST)
    stage.rename(DEST)
    log('Encoded', DEST, output['bytes'], 'bytes', seconds, 's', output['sha256'], 'next twin.py check')


def stats(file, count):
    scores = []
    with file.open('r', encoding='ascii') as f:
        for i, row in enumerate(f, 1):
            item = re.search(r'^n:(\d+)\s+.*?\bAll:([0-9.]+)', row)
            require(item and int(item[1]) == i, (file, i, row))
            scores.append(float(item[2]))
    require(len(scores) == count, (file, len(scores), count))
    worst = min(scores)
    summary = dict(checked_frames=count, min_ssim=worst, mean_ssim=sum(scores) / count,
                   worst_f=scores.index(worst), below_97=sum(s < .97 for s in scores))
    log(file.name, summary)
    require(worst >= .97 and summary['mean_ssim'] > .996, (file, summary))
    return summary


def compare(path, drawing, frames=TOTAL, seek=0):
    # Independent reference: quantize actual input PTS before trimming in the 60 Hz domain.
    # The encoder instead trims in the 10 Hz domain and generates new PTS. No shared frame equation.
    cut = min(frames, CUT - 60 * seek)
    graph = (f'[0:v]{SCALE},fps=60:start_time=0:round=near,trim=end_frame={cut},'
             f'tpad=stop_mode=clone:stop={frames - cut},settb=1/60[left];'
             f'[1:v]trim=end_frame={frames},settb=1/60,setsar=1[right];'
             '[2:v]settb=1/60,split=2[p][q];'
             '[p]crop=1920:1080:0:0[l];[q]crop=1920:1080:1920:0[r];'
             '[l][left]ssim=stats_file=left.log:shortest=1[ol];'
             '[r][right]ssim=stats_file=right.log:shortest=1[or]')
    cmd = inputs('ffmpeg', drawing, seek) + ['-threads', '4', '-i', path, '-filter_complex', graph,
            '-map', '[ol]', '-map', '[or]', '-map', '2:a:0', '-fps_mode', 'passthrough', '-f', 'null', 'NUL']
    with tempfile.TemporaryDirectory(dir=WORK) as tmp:
        elapsed = run(cmd, tmp)
        return dict(decoded_s=elapsed, **{s: stats(Path(tmp) / (s + '.log'), frames) for s in ('left', 'right')})



def luma(path, first, count, source=False):
    # Absolute seeks, no frame-rate conversion. Only the scalar comparison escapes memory.
    fps = 10 if source else 60
    graph = (f'trim=start_pts={192 + first * 1600},extractplanes=y' if source else
             f'settb=1/60,trim=start_pts={first},crop=1920:1080:0:0,'
             'scale=640:360:flags=area,format=yuv420p,extractplanes=y')
    cmd = [*FF, '-copyts', '-ss', str(max(0, first // fps - 1)), '-threads', '2', '-i', path, '-an',
           '-filter_threads', '1', '-vf', graph, '-frames:v', str(count), '-fps_mode', 'passthrough',
           '-threads', '1', '-f', 'rawvideo', 'pipe:1']
    b = sp.check_output(cmd, stdin=sp.DEVNULL)
    return np.frombuffer(b, dtype='u1').reshape(count, 360, 640).astype('i2')


def edges(path, frames=TOTAL, seek=0, tail=True):
    """Anchor against individually decoded 10 Hz frames, independent of either fps filter."""
    result = []
    for start, n in [(0, 25), (frames - 35, 35)]:
        order = [max(10 * seek, left_index(60 * seek + i)) for i in range(start, start + n)]
        end = tail and start + n == frames
        ref = luma(FTRACK, order[0], order[-1] - order[0] + 1 + 2 * end, source=True)
        actual = luma(path, start, n)
        expected = ref[np.asarray(order) - order[0]]
        mad = np.abs(actual - expected).mean(axis=(1, 2))
        require(mad.max() < 3, ('Unexpected left frame', start + int(mad.argmax()), float(mad.max())))
        entry = dict(start=start, source_indices=order, max_luma_mad=float(mad.max()))
        # On observable changes, compare each side of the transition against both neighbors.
        # This catches a one-frame displacement even when the rest of the scene is stationary.
        entry['distinct_transitions'] = []
        for k in range(1, n):
            if order[k] == order[k - 1]:
                continue
            changed = np.abs(expected[k] - expected[k - 1]) >= 12
            if changed.sum() < 64:
                continue
            for here, other in ((k - 1, k), (k, k - 1)):
                err = np.abs(actual[here] - expected[here])[changed].mean()
                alt = np.abs(actual[here] - expected[other])[changed].mean()
                require(err < alt, ('Left transition displaced', start + here, err, alt))
            entry['distinct_transitions'].append(start + k)
        if end:
            require(order[-24] == CLEAN - 2 and order[-23:] == [CLEAN - 1] * 23, 'Tail mapping')
            clean = ref[-3, -32:]
            retained = np.abs(actual[-23:, -32:] - clean).mean(axis=(1, 2))
            removed = np.abs(ref[-2:, -32:] - clean).mean(axis=(1, 2))
            require(retained.max() < 3 and removed.min() > 30, 'Unexpected lower edge on final hold')
            entry.update(last_clean_index=CLEAN - 1, held_frames=23,
                         bottom_mad_max=float(retained.max()), excluded_bottom_mad=removed.tolist())
        result.append(entry)
    log('Left mapping verified', result)
    return result


def check():
    source = source_info()
    drawing = release_info(DRAWING, 1920, source)
    report = release_info(DEST, 3840, source)
    log('TVPair clocks and AAC verified', report['sha256'], 'starting edge and SSIM checks')
    report.update(drawing=drawing['sha256'], mapping=edges(DEST), **compare(DEST, DRAWING))
    require(digest(DEST) == report['sha256'] and digest(DRAWING) == drawing['sha256']
            and digest(FTRACK) == source['sha256'], 'An input changed during validation')
    report['decoded'] = report['right']['checked_frames']
    output = ROOT / 'qa' / (DEST.stem + '.check.json')
    save(output, report)
    log('Verified both sources', output, report['sha256'])
    return report


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    modes = parser.add_subparsers(dest='mode', required=True)
    modes.add_parser('encode').add_argument('--software', action='store_true', help='Use libx264')
    modes.add_parser('check')
    args = parser.parse_args()
    log('TVPair', args.mode, 'PID', os.getpid())
    if args.mode == 'encode':
        encode(args.software)
    else:
        check()
