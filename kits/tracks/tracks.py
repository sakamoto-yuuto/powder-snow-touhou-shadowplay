"""Three-track composition and verified stream-copy edits. See README.md."""
import argparse
import json
import os
from pathlib import Path
import shutil
import subprocess
import tempfile


def check(ok, message):
    if not ok:
        raise ValueError(message)


def ff(*args):
    subprocess.run(["ffmpeg", "-nostdin", "-v", "error", "-xerror", "-n",
                    "-filter_complex_threads", "1", *map(str, args)], check=True)


def media_input(path):
    return ["-protocol_whitelist", "file", "-f", "mov", "-threads", "2", "-i", path]


def intervals(total, ranges, step, expand=False):
    result = []
    for a, b in sorted(ranges):
        check(0 <= a < b <= total, f"区间 [{a}, {b}) 超出 0..{total} 或为空")
        if expand:
            a = a // step * step
            b = min(total, (b + step - 1) // step * step)
            if result and a <= result[-1][1]:
                result[-1] = (result[-1][0], max(b, result[-1][1]))
                continue
        check(a % step == 0 and (b == total or b % step == 0), f"切点必须对齐 {step} 帧")
        check(not result or a >= result[-1][1], "替换区间重叠")
        result.append((a, b))
    return result


def idr_at(handle, packet, prefix):
    """In length-prefixed AVC, reject an open-GOP I picture marked as a keyframe."""
    pos = int(packet["pos"])
    end = pos + int(packet["size"])
    while pos + prefix < end:
        handle.seek(pos)
        length = int.from_bytes(handle.read(prefix), "big")
        pos += prefix + length
        if not length or pos > end:
            return False
        unit = handle.read(1)
        if not unit:
            return False
        typ = unit[0] & 31
        if 1 <= typ <= 5:
            return typ == 5
    return False


class Media:
    """Use packet metadata, including AAC priming and reordered H.264 samples."""
    def __init__(self, path, kind, *, cut=False):
        self.path = Path(path).resolve(strict=True)
        check(self.path.is_file(), "只接受本地媒体文件")
        entries = ("stream=index,codec_type,codec_name,width,height,pix_fmt,avg_frame_rate,"
                   "time_base,start_pts,duration_ts,nb_frames,color_range,color_space,"
                   "color_transfer,color_primaries,extradata_hash,channels,sample_rate,"
                   "sample_aspect_ratio,nal_length_size:stream_side_data=rotation:"
                   "packet=stream_index,pts,dts,duration,flags,data_hash,pos,size:"
                   "packet_side_data=skip_samples,discard_padding")
        info = json.loads(subprocess.check_output([
            "ffprobe", "-v", "error", "-protocol_whitelist", "file", "-f", "mov",
            "-show_packets", "-show_streams", "-show_entries", entries,
            "-show_data_hash", "sha256", "-of", "json", str(self.path)]))
        self.video, self.audio = [], []
        self.sound_config = None
        streams = info["streams"]
        types = [s["codec_type"] for s in streams]
        allowed = {"alpha": [["video"]], "plate": [["video"]], "audio": [["audio"]],
                   "master": [["video", "audio"]], "print": [["video"], ["video", "audio"]]}
        check(sorted(types) in [sorted(x) for x in allowed[kind]], f"{self.path.name} 轨道数量或类型错误")
        for s in streams:
            rows = [p.copy() for p in info["packets"] if p["stream_index"] == s["index"]]
            check(rows and s["start_pts"] == 0 and len(rows) == int(s["nb_frames"]),
                  f"{self.path.name} 起点或包数不符")
            for row in rows:
                del row["stream_index"]
                check(row.get("data_hash"), "ffprobe 未返回包摘要")
            if s["codec_type"] == "video" and cut and kind != "alpha":
                prefix = int(s["nal_length_size"])
                check(prefix in (1, 2, 4), "需要 AVC 长度前缀")
                with self.path.open("rb") as handle:
                    for i in range(0, len(rows), 120):
                        check(idr_at(handle, rows[i], prefix), f"第 {i} 帧不是 IDR 切点")
            for row in rows:
                row.pop("pos", None)
            if s["codec_type"] == "audio":
                check(s["codec_name"] == "aac" and s["sample_rate"] == "48000"
                      and s["channels"] == 2 and s["time_base"] == "1/48000", "需要双声道 48 kHz AAC")
                check(all(p["pts"] == p["dts"] and p["duration"] > 0 for p in rows)
                      and all(p["pts"] + p["duration"] == q["pts"] for p, q in zip(rows, rows[1:]))
                      and rows[-1]["pts"] + rows[-1]["duration"] == s["duration_ts"],
                      "AAC 时间戳不连续")
                self.audio, self.sound_config = rows, s["extradata_hash"]
                self.samples = s["duration_ts"]
                continue
            self.size = s["width"], s["height"]
            self.frames = n = len(rows)
            check(s["avg_frame_rate"] == "60/1" and s["time_base"] == "1/60000"
                  and s["duration_ts"] == 1000 * n
                  and s.get("sample_aspect_ratio", "1:1") in ("1:1", "N/A")
                  and not any(d.get("rotation") for d in s.get("side_data_list", [])),
                  "需要 60 fps、1/60000 时基、正方像素、无旋转的视频")
            self.delay = rows[0]["dts"]
            check(sorted(p["pts"] for p in rows) == list(range(0, n * 1000, 1000))
                  and all(p["dts"] == self.delay + i * 1000 and p["duration"] == 1000
                          for i, p in enumerate(rows)), "视频时间戳有错位、缺口或重复")
            alpha = kind == "alpha"
            if alpha:
                check((s["codec_name"], s["pix_fmt"]) == ("qtrle", "argb"), "需要 qtrle / ARGB 透明轨")
            else:
                check((s["codec_name"], s["pix_fmt"]) == ("h264", "yuv420p")
                      and s.get("color_range") == "tv" and all(s.get(k) == "bt709"
                      for k in ("color_space", "color_transfer", "color_primaries")),
                      "需要标记为 BT.709 限幅的 H.264 / yuv420p 视频")
            self.config = None if alpha else s["extradata_hash"]
            if cut:
                step = 30 if alpha else 120
                for i, p in enumerate(rows):
                    check(i // step == p["pts"] // (1000 * step), "跨切点的显示帧顺序")
                    if i % step == 0:
                        check("K" in p["flags"] and p["pts"] == 1000 * i,
                              f"第 {i} 帧缺少随机访问点")
            self.video = rows
        if self.audio and self.video:
            self.sync(self.frames)

    def sync(self, frames):
        check(self.samples == 800 * frames, "声音时长与画面不符，每帧应有 800 个采样")

    def match(self, other, frames):
        check(self.size == other.size and other.frames == frames, "视频尺寸或帧数不匹配")


BLEND = (
    "[0:v]settb=1/60,setpts=N,scale=iw:ih:in_color_matrix=bt709:in_range=tv:out_range=full:"
    "flags=bilinear+accurate_rnd+full_chroma_int,format=rgb24,setsar=1[plate];"
    "[1:v]settb=1/60,setpts=N,format=rgba[type];"
    "[plate][type]overlay=x=0:y=0:format=rgb:alpha=straight:shortest=1:repeatlast=0,"
    "format=rgb24,scale=iw:ih:in_range=full:out_range=tv:out_color_matrix=bt709:"
    "flags=bilinear+accurate_rnd+full_chroma_int,format=yuv420p,setsar=1[v]"
)
MUX = ["-map_metadata", "-1", "-map_chapters", "-1", "-video_track_timescale", "60000",
       "-movie_timescale", "60000"]


def composite(plate, layer, start, out):
    ff("-ss", f"{start/60:.9f}", *media_input(plate.path), *media_input(layer.path),
       "-filter_complex", BLEND, "-map", "[v]", "-an", "-frames:v", layer.frames,
       "-fps_mode", "passthrough", "-c:v", "libx264", "-threads", 2, "-preset", "fast",
       "-crf", 12, "-tune", "animation", "-g", 120, "-x264-params",
       "open-gop=0:scenecut=0:keyint=120:min-keyint=1:force-cfr=1",
       "-colorspace", "bt709", "-color_range", "tv", "-color_trc", "bt709",
       "-color_primaries", "bt709", "-bsf:v",
       "h264_metadata=colour_primaries=1:transfer_characteristics=1:"
       "matrix_coefficients=1:video_full_range_flag=0",
       *MUX, out)
    result = Media(out, "plate", cut=True)
    plate.match(result, layer.frames)
    return result


def splice(base, swaps, alpha, temp):
    """Cut by packet count. Concat only sees short, generated relative names."""
    pieces = []
    cursor = 0
    for a, b, clip in swaps:
        check((clip.config, clip.delay) == (base.config, base.delay),
              "替换片段的解码参数或 DTS 起点与底片不匹配")
        if a > cursor:
            pieces.append((base, cursor, a))
        pieces.append((clip, 0, b - a))
        cursor = b
    if cursor < base.frames:
        pieces.append((base, cursor, base.frames))

    lines = ["ffconcat version 1.0"]
    expected = []
    suffix = ".mov" if alpha else ".mp4"
    for i, (src, a, b) in enumerate(pieces):
        segment = temp / f"part{i}{suffix}"
        ff("-ss", f"{a/60:.9f}", *media_input(src.path), "-map", "0:v:0", "-an",
           "-c:v", "copy", "-frames:v", b-a, *MUX, segment)
        lines.extend([f"file {segment.name}", f"duration {(b-a)/60:.9f}"])
        shift = (len(expected) - a) * 1000
        for p in src.video[a:b]:
            expected.append(dict(p, pts=p["pts"] + shift, dts=p["dts"] + shift))
    playlist = temp / "cuts.ffconcat"
    playlist.write_text("\n".join(lines) + "\n", encoding="ascii")
    video = temp / ("join" + suffix)
    ff("-f", "concat", "-safe", "1", "-auto_convert", "0", "-protocol_whitelist", "file",
       "-i", playlist, "-map", "0:v:0", "-c:v", "copy", *MUX, video)
    return video, expected


def process(opts, temp):
    alpha = opts.out.suffix.lower() == ".mov"
    if opts.action == "compose":
        plate = Media(opts.plate, "plate")
        layer = Media(opts.layer, "alpha")
        plate.match(layer, plate.frames)
        audio = Media(opts.audio, "audio")
        audio.sync(plate.frames)
        base = composite(plate, layer, 0, temp / "picture.mp4")
        video, expected = base.path, base.video
    else:
        revise = opts.action == "revise"
        base = Media(opts.base, "master" if revise else "alpha" if alpha else "print", cut=True)
        audio = base
        if revise:
            plate = Media(opts.plate, "plate")
            base.match(plate, base.frames)
        updates = sorted((int(a), int(b), path) for a, b, path in opts.replace)
        intervals(base.frames, [(a, b) for a, b, _ in updates], 30 if alpha else 120)
        swaps = []
        for i, (a, b, path) in enumerate(updates):
            clip = Media(path, "alpha" if revise or alpha else "print", cut=not revise)
            base.match(clip, b - a)
            if revise:
                clip = composite(plate, clip, a, temp / f"patch{i}.mp4")
            swaps.append((a, b, clip))
        video, expected = splice(base, swaps, alpha, temp)

    if audio.audio:
        final = temp / "result.mp4"
        ff(*media_input(video), *media_input(audio.path), "-map", "0:v:0", "-map", "1:a:0",
           "-c", "copy", *MUX, "-movflags", "+faststart", final)
    else:
        final = video
    result = Media(final, "alpha" if alpha else "print", cut=True)
    base.match(result, base.frames)
    check(result.video == expected and result.config == base.config, "输出画面逐包验证失败")
    check(result.audio == audio.audio and result.sound_config == audio.sound_config,
          "输出声音逐包验证失败")
    return final, base.frames, len(result.audio)


def publish(source, dest):
    # link() publishes atomically and cannot overwrite a concurrently created file.
    try:
        os.link(source, dest)
    except FileExistsError:
        raise
    except OSError:
        with source.open("rb") as src, dest.open("xb") as out:
            shutil.copyfileobj(src, out, length=1024 * 1024)


def main():
    parser = argparse.ArgumentParser(description="60 fps 三轨合成与逐包验证")
    commands = parser.add_subparsers(dest="action", required=True)
    plan = commands.add_parser("plan", help="展开并合并需要重做的帧段")
    plan.add_argument("frames", type=int)
    plan.add_argument("--range", type=int, metavar=("START", "END"), action="append",
                      required=True, nargs=2)
    plan.add_argument("--alpha", action="store_true", help="仅修改透明轨，按 30 帧对齐")
    compose = commands.add_parser("compose", help="合成静音画面、透明 MOV、AAC 声音")
    for name in ("plate", "layer", "audio", "out"):
        compose.add_argument(name, type=Path)
    for name, help_text in (("splice", "按包替换 MOV 或 MP4 的视频"),
                            ("revise", "只合成新透明段，接回原有声 MP4")):
        p = commands.add_parser(name, help=help_text)
        p.add_argument("base", type=Path)
        if name == "revise":
            p.add_argument("plate", type=Path)
        p.add_argument("out", type=Path)
        p.add_argument("--replace", nargs=3, metavar=("START", "END", "CLIP"),
                       required=True, action="append")
    opts = parser.parse_args()
    try:
        if opts.action == "plan":
            print(json.dumps(intervals(opts.frames, opts.range, 30 if opts.alpha else 120, True)))
            return
        valid = [".mp4", ".mov"] if opts.action == "splice" else [".mp4"]
        check(opts.out.suffix.lower() in valid, f"输出扩展名必须为 {' / '.join(valid)}")
        check(not os.path.lexists(opts.out), "输出已存在，拒绝覆盖")
        with tempfile.TemporaryDirectory(dir=opts.out.absolute().parent) as d:
            final, count, packets = process(opts, Path(d))
            publish(final, opts.out)
        print(f"已验证 {count} 帧画面、{packets} 个音频包。输出 {opts.out}")
    except (ValueError, KeyError, OSError, subprocess.CalledProcessError) as exc:
        parser.error(str(exc))


if __name__ == "__main__":
    main()
