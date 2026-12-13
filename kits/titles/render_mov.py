"""Optional 60 fps straight-alpha QuickTime Animation export for titlekit JSON."""
import argparse
from functools import lru_cache
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import tempfile

import numpy as np
import skia as sk

from ink_math import compose
import titlekit


def font_for(path, index, rows):
    # Read through pathlib so non-ASCII font paths work on Windows.
    face = sk.Typeface.MakeFromData(sk.Data.MakeWithCopy(path.read_bytes()), index)
    if face is None:
        raise ValueError("Cannot load font face. Check file and --font-index")
    font = sk.Font(face, 128)
    font.setSubpixel(True)
    chars = sorted({ch for r in rows for s in (*r["units"], r["sub"]) for ch in s})
    gids = font.textToGlyphs("".join(chars))
    missing = [f"U+{ord(c):04X}" for c, g in zip(chars, gids) if not g]
    if missing or len(gids) != len(chars):
        raise ValueError("Missing glyphs: " + ", ".join(missing[:16]))
    return font


class Raster:
    """Skia draws coverage only. A palette assigns unassociated RGB even at A=1."""
    def __init__(self, font, w, h, luma):
        self.font = font
        self.mask = np.zeros((h, w), np.uint8)
        self.canvas = sk.Canvas(self.mask, colorType=sk.kAlpha_8_ColorType,
                                alphaType=sk.kPremul_AlphaType)
        self.canvas.scale(w/1920, h/1080)
        self.paint = sk.Paint(Color=sk.ColorWHITE, AntiAlias=True)
        level = round(255*compose((.07, .07, .07, 1.), [luma]*5)[0])
        self.palette = np.full((256, 4), level, np.uint8)
        self.palette[:, 0] = np.arange(256, dtype=np.uint8)
        self.palette[0] = 0
        self.blank = bytes(w*h*4)

    @lru_cache(maxsize=512)
    def bounds(self, text):
        box = sk.Rect.MakeEmpty()
        advance = self.font.measureText(text, bounds=box)
        if advance <= 0 or box.isEmpty():
            raise ValueError("No printable contours in a text unit")
        return box, advance

    def draw(self, objects):
        if not objects:
            return self.blank
        self.mask.fill(0)
        for item in objects:
            opacity = round(255*item["alpha"])
            if not opacity:
                continue
            text = item["text"]
            box, advance = self.bounds(text)
            # Preserve side bearings and spaces while fitting the ink envelope.
            xmin, xmax = min(0, box.left()), max(advance, box.right())
            sx = item["width"]/(xmax-xmin)
            sy = item["size"]/max(128, box.height())
            self.paint.setAlpha(opacity)
            self.canvas.save()
            self.canvas.translate(item["x"], item["y"])
            self.canvas.rotate(item["angle"])
            self.canvas.scale(sx, sy)
            self.canvas.drawSimpleText(text, -(xmin+xmax)/2, -box.centerY(),
                                       self.font, self.paint)
            self.canvas.restore()
        return memoryview(self.palette[self.mask]).cast("B")


def encode(dest, raster, rows, size, start, frames):
    cmd = ["ffmpeg", "-nostdin", "-v", "error", "-xerror", "-n",
           "-f", "rawvideo", "-pix_fmt", "argb", "-video_size", size,
           "-framerate", "60", "-i", "pipe:0", "-an", "-map_metadata", "-1",
           "-vf", "setsar=1", "-c:v", "qtrle", "-g", "30", "-pix_fmt", "argb",
           "-video_track_timescale", "60000", "-movie_timescale", "60000", dest]
    with subprocess.Popen(cmd, stdin=subprocess.PIPE) as proc:
        try:
            with proc.stdin:
                for frame in range(start, start+frames):
                    # Integer floor preserves half-open millisecond cue boundaries.
                    items = titlekit.snapshot(rows, frame*1000//60)
                    proc.stdin.write(raster.draw(items))
            code = proc.wait()
            if code:
                raise subprocess.CalledProcessError(code, cmd)
        except BaseException:
            if proc.poll() is None:
                proc.kill()
            raise


def verify(dest, width, height, frames):
    entries = ("stream=codec_name,pix_fmt,width,height,avg_frame_rate,time_base,"
               "duration_ts,nb_frames,start_pts:packet=pts,dts,duration,flags")
    info = json.loads(subprocess.check_output([
        "ffprobe", "-v", "error", "-show_entries", entries, "-of", "json", dest]))
    stream, = info["streams"]
    if not (stream["codec_name"] == "qtrle" and stream["pix_fmt"] == "argb"
            and stream["avg_frame_rate"] == "60/1" and stream["time_base"] == "1/60000"
            and stream["start_pts"] == 0 and stream["duration_ts"] == 1000*frames
            and (stream["width"], stream["height"]) == (width, height)
            and int(stream["nb_frames"]) == len(info["packets"]) == frames):
        raise ValueError("Unexpected MOV metadata")
    for i, packet in enumerate(info["packets"]):
        if not (packet["pts"] == packet["dts"] == 1000*i and packet["duration"] == 1000
                and (i % 30 or "K" in packet["flags"])):
            raise ValueError(f"Unexpected timing or missing keyframe at {i}")


def render(opts):
    out = opts.output.absolute()
    if os.path.lexists(out):
        raise ValueError("Output already exists")
    if out.suffix.lower() != ".mov":
        raise ValueError("Expected a .mov output")
    match = re.fullmatch(r"([1-9]\d*)x([1-9]\d*)", opts.size, re.ASCII)
    if not match:
        raise ValueError("Expected --size WIDTHxHEIGHT")
    w, h = map(int, match.groups())
    if w*9 != h*16 or not 16 <= w <= 7680:
        raise ValueError("Expected a 16:9 size, up to 7680x4320")
    if opts.font_index < 0 or not 0 <= opts.luma <= 1 or opts.start_frame < 0:
        raise ValueError("Use nonnegative indices and --luma in [0,1]")
    raw = json.loads(opts.input.read_text(encoding="utf-8-sig"))
    rows = [] if raw == [] else titlekit.prepare(raw)
    frames = opts.frames
    if frames is None:
        end = max((r["b"] for r in rows), default=0)
        frames = (end*60+999)//1000 - opts.start_frame
    if frames <= 0 or opts.start_frame+frames > 21600000:
        raise ValueError("Use a positive --frames count within the 100-hour timeline")
    font = font_for(opts.font, opts.font_index, rows)
    raster = Raster(font, w, h, opts.luma)
    with tempfile.TemporaryDirectory(dir=out.parent) as directory:
        dest = Path(directory)/"layer.mov"
        encode(dest, raster, rows, opts.size, opts.start_frame, frames)
        verify(dest, w, h, frames)
        try:
            os.link(dest, out)
        except FileExistsError:
            raise
        except OSError:
            with dest.open("rb") as src, out.open("xb") as sink:
                shutil.copyfileobj(src, sink)
    print(f"Verified {frames} frames, {opts.size}, 60 fps, QTRLE straight ARGB")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("input", type=Path, help="titlekit JSON")
    parser.add_argument("output", type=Path, help="new .mov path")
    parser.add_argument("--font", required=True, type=Path, help="local font file")
    parser.add_argument("--font-index", type=int, default=0, help="face index in collection")
    parser.add_argument("--size", default="1920x1080", help="16:9 WIDTHxHEIGHT")
    parser.add_argument("--start-frame", type=int, default=0, help="absolute first frame")
    parser.add_argument("--frames", type=int, help="frame count, default through final cue")
    parser.add_argument("--luma", type=float, default=1., help="background estimate [0,1]")
    try:
        render(parser.parse_args())
    except (ValueError, OSError, KeyError, RuntimeError, subprocess.CalledProcessError) as exc:
        parser.error(str(exc))
