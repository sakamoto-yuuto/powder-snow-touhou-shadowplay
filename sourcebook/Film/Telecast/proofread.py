"""Frame-accurate TV release checks, called by project.py TAG check."""
from datetime import datetime
from fractions import Fraction
from pathlib import Path
import hashlib
import json
import os
import subprocess as sp
import tempfile

import numpy as np

from cue import AUDIO, D, FTRACK, TOTAL, locate

ROOT = D.parent
WORK = D / 'delivery'
SOURCE_SHA = '5c5f7e324f0c312b086a17df4ea0219936e3a3680bbcbb0ced6cb960e67aa33a'
PROBE = ['ffprobe', '-v', 'error']
FF = ['ffmpeg', '-nostdin', '-v', 'error', '-xerror']


def log(*items):
    line = datetime.now().astimezone().isoformat(timespec='seconds') + ' ' + ' '.join(map(str, items))
    with (WORK / 'HANDOFF.md').open('a', encoding='utf8') as f:
        print(line, file=f)
    print(line, flush=True)


def require(condition, detail):
    if not condition:
        raise ValueError(detail)


def save(path, record):
    # Publish only after validation. A failed run cannot leave a partial success file.
    with tempfile.NamedTemporaryFile('w', encoding='utf8', dir=path.parent, delete=False) as f:
        json.dump(record, f, ensure_ascii=False, indent=2, allow_nan=False)
    os.replace(f.name, path)


def capture(*args):
    return sp.check_output(args, stdin=sp.DEVNULL, encoding='utf8').strip()


def digest(path):
    with path.open('rb') as stream:
        return hashlib.file_digest(stream, 'sha256').hexdigest()


def audio_hash(path):
    return capture(*FF, '-i', path, '-map', '0:a:0', '-c:a', 'copy', '-f', 'hash', '-hash', 'sha256', '-')


def packets(path, kind):
    d = json.loads(capture(*PROBE, '-select_streams', kind + ':0', '-show_entries',
                           'packet=pts,duration', '-of', 'json', path))
    return [(t['pts'], t['duration']) for t in d['packets']]


def timeline(path, width, count):
    """Check exact presentation ticks independently of the decoder and container duration string."""
    d = json.loads(capture(*PROBE, '-show_chapters', '-show_entries',
                           'stream=codec_name,codec_type,width,height,profile,pix_fmt,color_space,color_range,'
                           'sample_rate,channels,time_base,start_pts,start_time,duration_ts,duration,nb_frames,'
                           'avg_frame_rate,r_frame_rate', '-of', 'json', path))
    require(not d.get('chapters'), 'Unexpected chapters')
    v, a = d['streams']
    raw = width == 640
    fps, height, start = (10, 360, Fraction(12, 1000)) if raw else (60, 1080, Fraction(0))
    require((v['codec_type'], v['codec_name'], v['pix_fmt'], v['width'], v['height'],
             v['color_space'], v['color_range'], int(v['nb_frames'])) ==
            ('video', 'h264', 'yuv420p', width, height, 'bt709', 'tv', count), (path, v))
    base = Fraction(v['time_base'])
    require(Fraction(v['r_frame_rate']) == Fraction(v['avg_frame_rate']) == fps
            and v['start_pts'] * base == start and v['duration_ts'] * base == Fraction(count, fps), v)
    first, step = start / base, 1 / (base * fps)
    require(first.denominator == step.denominator == 1, 'Nonintegral frame boundaries')
    ticks = sorted(packets(path, 'v'))
    require(len(ticks) == count, f'Expected {count} frames, saw {len(ticks)}')
    for i, item in enumerate(ticks):
        require(item == (int(first) + i * int(step), int(step)), (path, 'video pts/duration', i, item))
    require((a['codec_type'], a['codec_name'], a['sample_rate'], a['channels'], a['start_pts'],
             a['time_base']) == ('audio', 'aac', '48000', 2, 0, '1/48000'), (path, a))
    audio = packets(path, 'a')
    require(len(audio) == int(a['nb_frames']) and 0 < audio[-1][1] <= 1024, a)
    for i, item in enumerate(audio):
        require(item == (1024 * i, 1024 if i < len(audio) - 1 else audio[-1][1]), (path, 'aac', i, item))
    require(sum(audio[-1]) == a['duration_ts'], a)
    if raw or count == TOTAL:
        require((len(audio), a['duration_ts']) == (20929, 21431280), (path, a))
    else:
        require(abs(count * 800 - a['duration_ts']) < 1024, a)
    return v, a


def source_info():
    require(digest(FTRACK) == SOURCE_SHA, 'F recording changed')
    v, a = timeline(FTRACK, 640, 4464)
    h = audio_hash(FTRACK)
    require(h == 'SHA256=' + AUDIO, 'Unexpected source AAC')
    return dict(sha256=SOURCE_SHA, video=v, audio=a, source_audio=h)


def release_info(path, width, source):
    v, a = timeline(path, width, TOTAL)
    audio = audio_hash(path)
    require(audio == source['source_audio'] == 'SHA256=' + AUDIO, 'AAC packet payloads differ')
    return dict(file=str(path), sha256=digest(path), bytes=path.stat().st_size, video=v, audio=a,
                source_audio=source['source_audio'], output_audio=audio, source_sha256=source['sha256'],
                pts_checked=TOTAL, audio_packets_checked=int(a['nb_frames']), duration_s=TOTAL / 60)


def runs(mask, least):
    indices = np.flatnonzero(mask)
    segments = np.split(indices, np.flatnonzero(np.diff(indices) > 1) + 1)
    return [[int(block[0]), int(block[-1])] for block in segments if len(block) >= least]


def decode(path, count):
    """Decode both streams with fatal errors, without CFR synthesis hiding a missed frame."""
    cmd = [*FF, '-threads', '4', '-i', str(path), '-filter_threads', '2', '-map', '0:v:0',
           '-vf', 'scale=192:108:flags=area,format=gray', '-fps_mode', 'passthrough',
           '-threads', '1', '-f', 'rawvideo', 'pipe:1', '-map', '0:a:0', '-f', 'null', 'NUL']
    y, contrast, delta = [], [], []
    prev = None
    with sp.Popen(cmd, stdout=sp.PIPE) as process:
        log('Full video/audio decode PID', process.pid, sp.list2cmdline(cmd))
        while buf := process.stdout.read(192 * 108):
            require(len(buf) == 192 * 108, 'Incomplete decoded frame')
            g = np.frombuffer(buf, dtype='u1').astype('f4')
            y.append(float(g.mean()))
            contrast.append(float(g.std()))
            delta.append(255.0 if prev is None else float(np.abs(g - prev).mean()))
            prev = g
        require(process.wait() == 0 and len(y) == count, ('decode', process.returncode, len(y), count))
    uniform = runs(np.asarray(contrast) < 2, 11)
    still = runs(np.asarray(delta) < .08, 24)
    # The inscription, final card, fades and near-still drawings are intentional possibilities.
    # Keep the complete candidate list for editorial review, including holds inside the titles.
    details = [dict(kind=kind, start=i, end=j, first_scene=locate(i).name, last_scene=locate(j).name,
                    luma_min=min(y[i:j + 1]), luma_max=max(y[i:j + 1]))
               for kind, spans in [('uniform', uniform), ('hold', still)] for i, j in spans]
    log('Decoded', count, 'frames, low contrast', uniform, 'near holds', still)
    return dict(decoded=len(y), uniform_over_180ms=uniform, near_hold_over_400ms=still,
                luma=dict(min=min(y), max=max(y), mean=float(np.mean(y))), review_spans=details,
                largest_edits_seconds=[round(int(i) / 60, 3) for i in sorted(np.argsort(delta[1:])[-12:] + 1)])


def coded_pictures(path):
    # Concatenating MP4 may insert parameter sets. Compare the coded slices themselves
    # in decode order, even when a newer take changed nothing near the boundaries.
    data = capture(*FF, '-i', path, '-map', '0:v:0', '-c:v', 'copy', '-bsf:v',
                   'h264_mp4toannexb,filter_units=pass_types=1|5', '-f', 'framehash', '-hash', 'sha256', '-')
    return [row.rsplit(',', 1)[1].strip() for row in data.splitlines() if row.startswith('0,')]


def verify_reels(path, records, cache):
    sequence = coded_pictures(path)
    require(len(sequence) == records[-1]['end'], ('Video packet count', len(sequence)))
    for rec in records:
        expected = coded_pictures(cache / rec['file'])
        require(len(expected) == rec['end'] - rec['start'], ('Reel packet count', rec['file']))
        require(expected == sequence[rec['start']:rec['end']], ('TV reel version mismatch', rec['file']))
    log(path.name, len(sequence), 'coded H.264 pictures match the locked reels')
    return len(sequence)


def hashes(path, start, count):
    """Hash complete decoded YUV planes. Keep absolute timestamps through the input seek."""
    data = capture(*FF, '-copyts', '-threads', '2', '-ss', str(max(0, start // 60 - 1)), '-i', path,
                   '-an', '-vf', f'settb=1/60,trim=start_pts={start}', '-frames:v', str(count),
                   '-fps_mode', 'passthrough', '-threads', '1', '-f', 'framehash', '-hash', 'sha256', '-')
    rows = [line.split(',') for line in data.splitlines() if line and not line.startswith('#')]
    require('#tb 0: 1/60' in data and len(rows) == count, (path, start, len(rows)))
    for i, row in enumerate(rows):
        require(int(row[2]) == start + i and int(row[4]) == 3110400, (path, start, i, row))
    return [row[-1].strip() for row in rows]


def seams(path, records, cache):
    events, reels = [], []
    cursor, span = 0, 42
    for i, rec in enumerate(records):
        require(rec['start'] == cursor and rec['end'] - cursor >= span, rec['file'])
        reels.append(dict(n=i, file=rec['file'], frames=rec['end'] - cursor, seconds=rec['seconds'],
                          sha256=rec['sha256']))
        if i:
            prev = records[i - 1]
            left = hashes(cache / prev['file'], reels[i - 1]['frames'] - span, span)
            right = hashes(cache / rec['file'], 0, span)
            match = hashes(path, cursor - span, 2 * span)
            ref = left + right
            for frame, (a, b) in enumerate(zip(ref, match), cursor - span):
                require(a == b, ('Decoded splice mismatch', i, frame))
            combined = hashlib.sha256(''.join(match).encode('ascii')).hexdigest()
            events.append(dict(frame=cursor, boundary=cursor / 60, start=cursor - span,
                               end_exclusive=cursor + span, matched=True, sha256=combined))
            log(path.name, 'seam', i, 'at', cursor, 'matched', 2 * span, 'full YUV frames')
        cursor = rec['end']
    seconds = sum(r['seconds'] for r in reels)
    return dict(print=path.stem, frames=cursor, checked_frames=len(events) * 2 * span,
                reels=reels, seams=events, elapsed=round(seconds, 3), throughput=round(cursor / seconds, 3))


def inspect(tag):
    from project import bounds, cache, specific, take
    require(tag and all(c.isalnum() or c in '-_' for c in tag), 'Invalid candidate tag')
    path = ROOT / 'out' / f'POWDER-SNOW-TV-{specific(tag)}.mp4'
    log('TV proof PID', os.getpid(), path, 'locking reel references')
    require(bounds[0] == 0 and bounds[-1] == TOTAL and len(bounds) == 16, 'Unexpected TV edit list')
    records = [take(i) for i in range(len(bounds) - 1)]
    report = release_info(path, 1920, source_info())
    log('Full packet timing and F AAC verified', report['sha256'])
    report['verified_vcl_packets'] = verify_reels(path, records, cache)
    report.update(decode(path, TOTAL))
    cuts = seams(path, records, cache)
    require(cuts['frames'] == TOTAL and cuts['checked_frames'] == 14 * 84, cuts['checked_frames'])
    require(digest(path) == report['sha256'], 'TV candidate changed during verification')
    cuts['sha256'] = report['sha256']
    base = ROOT / 'qa' / path.stem
    save(base.with_suffix('.seams.json'), cuts)
    save(base.with_suffix('.check.json'), report)
    log('TV verified', base, 'decoded', TOTAL, 'seam frames', cuts['checked_frames'], report['sha256'])
    return report
