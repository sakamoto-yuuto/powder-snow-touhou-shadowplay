"""Optional isolated MOV integration check. Only an A glyph and transparent pixels."""
import argparse
import json
from pathlib import Path
import subprocess
import sys
import tempfile

import numpy as np

HERE = Path(__file__).resolve().parent


def require(ok, message):
    if not ok:
        raise ValueError(message)


def run(*args, fail=None):
    p = subprocess.run(list(map(str, args)), capture_output=True)
    if fail is None:
        require(p.returncode == 0, p.stderr.decode("utf-8", errors="replace"))
    else:
        require(p.returncode != 0 and fail.encode("ascii") in p.stderr,
                f"Expected a nonzero exit with {fail}")
    return p.stdout


def decode(path, count):
    raw = run("ffmpeg", "-nostdin", "-v", "error", "-xerror", "-i", path,
              "-pix_fmt", "argb", "-f", "rawvideo", "pipe:1")
    return np.frombuffer(raw, dtype=np.uint8).reshape(count, 180, 320, 4)


def check(d, args):
    source, empty = d/"single.json", d/"empty.json"
    full, base, patch, joined = (d/name for name in ("single.mov", "empty.mov",
                                                       "patch.mov", "joined.mov"))
    data = [dict(start_ms=500, end_ms=900, units=["A"], translation="A")]
    source.write_text(json.dumps(data), encoding="utf-8")
    empty.write_text("[]", encoding="utf-8")
    cmd = [sys.executable, "-B", HERE/"render_mov.py"]
    opts = ["--font", args.font, "--font-index", args.font_index,
            "--size", "320x180"]
    run(*cmd, source, full, *opts, "--frames", 61, "--luma", 0)
    pixels = decode(full, 61)
    alpha = pixels[..., 0]
    require(not pixels[:31].any() and not pixels[54:].any(), "Incorrect timing")
    require(not pixels[:, :90].any(), "Nontransparent exterior")
    require(0 < alpha[34].max() < 255 and alpha[43].max() == 255, "Incorrect fade")
    require(np.all(pixels[..., 1:][alpha > 0] == 255), "Expected straight white")
    require(not pixels[..., 1:][alpha == 0].any(), "Nonzero transparent RGB")

    run(*cmd, empty, base, *opts, "--frames", 61)
    require(not decode(base, 61).any(), "Empty track contains ink")
    run(*cmd, source, patch, *opts, "--start-frame", 30, "--frames", 30, "--luma", 0)
    require(np.array_equal(decode(patch, 30), pixels[30:60]), "Patch offset mismatch")
    tracks = HERE.parent/"tracks"/"tracks.py"
    run(sys.executable, "-B", tracks, "splice", base, joined, "--replace", 30, 60, patch)
    require(np.array_equal(decode(joined, 61), pixels), "Spliced track differs")

    auto = d/"auto.mov"
    run(*cmd, source, auto, *opts, "--start-frame", 30, "--luma", 1)
    dark = decode(auto, 24)
    require(np.array_equal(dark[..., 0], alpha[30:54]), "Luma changed opacity")
    require(np.all(dark[..., 1:][dark[..., 0] > 0] == 18), "Incorrect dark ink")
    data[0]["end_ms"] = 901
    source.write_text(json.dumps(data), encoding="utf-8")
    fractional = d/"fractional.mov"
    run(*cmd, source, fractional, *opts, "--start-frame", 30)
    decode(fractional, 25)
    run(*cmd, source, d/"bad.mov", *opts, "--size", "301x180", fail="16:9")
    before = auto.read_bytes()
    run(*cmd, empty, auto, *opts, "--frames", 1, fail="exists")
    require(before == auto.read_bytes(), "Output was overwritten")
    data[0]["translation"] = "\U0010ffff"
    source.write_text(json.dumps(data), encoding="utf-8")
    missing = d/"missing.mov"
    run(*cmd, source, missing, *opts, fail="U+10FFFF")
    require(not missing.exists(), "Left a broken output")
    print("PASS: 61 frames, straight white/dark, blank, 30-frame patch, tracks splice,"
          " auto length, existing file and missing glyph checks.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--font", required=True, type=Path)
    parser.add_argument("--font-index", type=int, default=0)
    with tempfile.TemporaryDirectory(prefix="titlekit-check-") as directory:
        check(Path(directory), parser.parse_args())
