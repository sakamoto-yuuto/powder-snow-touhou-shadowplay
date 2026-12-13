"""Tiny, local delivery checks. Never writes a release or touches a master."""
from pathlib import Path
import json
import os
import sys
import tempfile

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
import project
import proofread as qa
import twin


def main():
    winter = project.cache / 'review-Winter.mp4'
    # The release roll pointers change when a new take locks. This preview remains Winter.
    cuts = [json.loads((project.roll / f'{i:02}-Winter.json').read_text('utf8')) for i in range(3)]
    for record in cuts:
        assert qa.digest(project.cache / record['file']) == record['sha256']
    qa.log('Smoke PID', os.getpid(), 'sources verified', winter)
    result = dict(source=qa.source_info(), seams=qa.seams(winter, cuts, project.cache))
    result['verified_vcl_packets'] = qa.verify_reels(winter, cuts, project.cache)
    assert result['seams']['checked_frames'] == 168
    assert twin.left_index(0) == twin.left_index(6) == 0 and twin.left_index(7) == 1
    assert twin.left_index(26766) == 4460 and twin.left_index(26767) == twin.left_index(26789) == 4461
    with tempfile.TemporaryDirectory(dir=HERE) as tmp:
        tmp = Path(tmp)
        for label, seek, count, clean in [('opening', 0, 300, 50), ('ending', 445, 90, 12)]:
            # Both right sides come from Winter. Only the source clock moves for the second take.
            sample = tmp / (label + '.mp4')
            twin.render(sample, winter, frames=count, clean=clean, seek=seek)
            v, a = qa.timeline(sample, 3840, count)
            prefix = qa.capture(*qa.FF, '-i', project.FTRACK, '-map', '0:a:0', '-frames:a', a['nb_frames'],
                                '-c:a', 'copy', '-f', 'hash', '-hash', 'sha256', '-')
            assert qa.audio_hash(sample) == prefix
            rows = qa.decode(sample, count)
            rows['aac_prefix_sha256'] = prefix
            assert rows['decoded'] == count
            sides = twin.compare(sample, winter, count, seek=seek)
            first = twin.edges(sample, count, seek, tail=(label == 'ending'))
            result[label] = dict(video=v, audio=a, bytes=sample.stat().st_size, **rows, **sides, mapping=first)
            qa.log('Smoke pass', label, count, 'frames', sides, first)
        assert sum(f.stat().st_size for f in tmp.iterdir() if f.is_file()) < 200_000_000
    qa.save(HERE / 'smoke.json', result)
    qa.log('Smoke complete', HERE / 'smoke.json', 'temporary clips removed')


if __name__ == '__main__':
    main()
