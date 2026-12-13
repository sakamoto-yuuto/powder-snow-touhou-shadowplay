"""Tiny, local FFmpeg integration tests. No external files or Python packages."""
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

CLI = Path(__file__).resolve().with_name("tracks.py")


def run(*args, fail=False):
    p = subprocess.run([str(x) for x in args], capture_output=True)
    if (p.returncode != 0) != fail:
        raise AssertionError((args, p.returncode, p.stderr.decode(errors="replace")))
    return p.stdout


def cli(*args, fail=False):
    return run(sys.executable, CLI, *args, fail=fail)


def signal(path, src, *args):
    run("ffmpeg", "-nostdin", "-v", "error", "-n", "-filter_threads", "1",
        "-f", "lavfi", "-i", src, *args, "-threads", "1", path)


def alpha(path, frames, color="white@0.5"):
    signal(path, f"color={color}:s=32x24:r=60,format=argb", "-frames:v", frames,
           "-c:v", "qtrle", "-g", 30, "-video_track_timescale", 60000)


def sha(path):
    return hashlib.sha256(path.read_bytes()).digest()


def packets(path, stream):
    data = run("ffprobe", "-v", "error", "-select_streams", stream, "-show_packets",
               "-show_entries", "packet=data_hash,pts,dts", "-show_data_hash", "sha256",
               "-of", "json", path)
    return json.loads(data)["packets"]


class Tracks(unittest.TestCase):
    def test_ranges(self):
        data = cli("plan", 301, "--range", 121, 146, "--range", 287, 291)
        self.assertEqual(json.loads(data), [[120, 301]])
        data = cli("plan", 301, "--alpha", "--range", 287, 291, "--range", 121, 146)
        self.assertEqual(json.loads(data), [[120, 150], [270, 300]])
        cli("plan", 301, "--range", -1, 100, fail=True)
        cli("plan", 301, "--range", 300, 302, fail=True)

    def test_roundtrip(self):
        with tempfile.TemporaryDirectory(prefix="tiny ' tracks ") as d:
            root = Path(d)
            plate, layer, audio, master, patch, changed, edited, copied = [
                root / n for n in ("plate.mp4", "layer.mov", "audio.m4a", "master.mp4",
                                   "patch.mov", "new.mov", "edited.mp4", "copy.mp4")]
            signal(plate, "color=black:s=32x24:r=60", "-frames:v", 300, "-c:v", "libx264",
                   "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc",
                   "bt709", "-color_range", "tv", "-bsf:v",
                   "h264_metadata=colour_primaries=1:transfer_characteristics=1:"
                   "matrix_coefficients=1:video_full_range_flag=0",
                   "-video_track_timescale", 60000)
            signal(audio, "anullsrc=r=48000:cl=stereo:d=5", "-c:a", "aac")
            alpha(layer, 300, "white@0")
            alpha(patch, 120)
            saved = {f: sha(f) for f in (plate, layer, audio, patch)}
            cli("compose", plate, layer, audio, master)
            saved[master] = sha(master)
            swap = ["--replace", 120, 240, patch]
            cli("splice", layer, changed, *swap)
            cli("revise", master, plate, edited, *swap)
            self.assertEqual(packets(edited, "a"), packets(audio, "a"))
            for old, new in [(master, edited), (layer, changed)]:
                x, y = packets(old, "v"), packets(new, "v")
                self.assertEqual(len(y), 300)
                self.assertEqual(x[:120] + x[240:], y[:120] + y[240:])
                self.assertNotEqual(x[120:240], y[120:240])
                run("ffmpeg", "-v", "error", "-xerror", "-threads", "1", "-i", new,
                    "-map", "0:v", "-f", "null", "-")
            raw = run("ffmpeg", "-v", "error", "-threads", "1", "-i", edited,
                      "-pix_fmt", "yuv420p", "-f", "rawvideo", "-")
            luma = [raw[i * 32 * 24 * 3 // 2] for i in (119, 120, 239, 240)]
            self.assertTrue(all(abs(x - y) <= 3 for x, y in zip(luma, [16, 125, 125, 16])), luma)
            segment = root / "segment.mp4"
            run("ffmpeg", "-nostdin", "-v", "error", "-n", "-ss", 2, "-i", edited,
                "-map", "0:v:0", "-an", "-c:v", "copy", "-frames:v", 120,
                "-video_track_timescale", 60000, segment)
            cli("splice", master, copied, "--replace", 120, 240, segment)
            self.assertEqual(packets(copied, "v"), packets(edited, "v"))
            self.assertEqual(packets(copied, "a"), packets(edited, "a"))
            tail, multi = root / "tail.mov", root / "multi.mp4"
            alpha(tail, 60)
            cli("revise", master, plate, multi, "--replace", 240, 300, tail,
                "--replace", 0, 120, patch)
            self.assertEqual(packets(multi, "v")[120:240], packets(master, "v")[120:240])
            self.assertEqual(packets(multi, "a"), packets(audio, "a"))
            cli("compose", plate, layer, audio, master, fail=True)
            bad = root / "bad.mp4"
            short, late = root / "short.m4a", root / "late.mov"
            signal(short, "anullsrc=r=48000:cl=stereo:d=4", "-c:a", "aac")
            run("ffmpeg", "-nostdin", "-v", "error", "-n", "-itsoffset", "0.5",
                "-i", layer, "-c", "copy", "-video_track_timescale", 60000, late)
            cli("compose", plate, layer, short, bad, fail=True)
            cli("compose", plate, late, audio, bad, fail=True)
            cli("compose", plate, patch, audio, bad, fail=True)
            cli("revise", master, plate, bad, "--replace", 1, 121, patch, fail=True)
            cli("revise", master, plate, bad, "--replace", 0, 240, patch, fail=True)
            cli("revise", master, plate, bad, *swap, *swap, fail=True)
            self.assertFalse(bad.exists())
            self.assertEqual(saved, {f: sha(f) for f in saved})


if __name__ == "__main__":
    unittest.main()
