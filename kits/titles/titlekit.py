"""Portable bilingual captions, with single-time text layout inspection."""
import argparse
import json
import math
from pathlib import Path
import sys
import unicodedata
from xml.etree import ElementTree as ET

from ink_math import compose, smooth


def number(n, lo, hi, integer=False):
    if type(n) not in (int, float) or not lo <= n <= hi or (integer and type(n) != int):
        raise ValueError(f"Expected {'integer' if integer else 'number'} in [{lo}, {hi}]")
    return n


def clean(text):
    if not isinstance(text, str) or not text.strip() or any(
            unicodedata.category(ch) in ("Cc", "Cs", "Zl", "Zp") or
            ch in "\ufffe\uffff" for ch in text):
        raise ValueError("Expected a nonempty, single-line string")
    return text


def advance(text):
    """Estimated width in em. No font lookup or shaping is performed."""
    return sum(1 if unicodedata.east_asian_width(c) in "WF" else .51 if c.isspace()
               else .6 for c in text if unicodedata.category(c) not in ("Mn", "Me", "Cf"))


def prepare(data):
    if not isinstance(data, list) or not data:
        raise ValueError("Expected a nonempty array of cues")
    rows = []
    fields = {"start_ms", "end_ms", "units", "translation", "step_ms", "hits_ms",
              "motion", "track", "arc"}
    for item in data:
        if not isinstance(item, dict) or item.keys() - fields:
            raise ValueError("Unknown fields or invalid cue")
        a = number(item.get("start_ms"), 0, 359999998, True)
        b = number(item.get("end_ms"), a + 1, 359999999, True)
        units = item.get("units")
        if not isinstance(units, list) or not units:
            raise ValueError("Expected an array of text units")
        widths = [advance(clean(u)) for u in units]
        sub = clean(item.get("translation"))
        if min(*widths, advance(sub)) <= 0:
            raise ValueError("Expected visible text in each unit and translation")
        motion = item.get("motion", "glide")
        if motion not in ("glide", "rise", "script", "pulse"):
            raise ValueError("Unknown motion")
        step = number(item.get("step_ms", 65), 0, 359999999, True)
        if (len(units) - 1)*step >= b - a:
            raise ValueError("Last unit starts after the cue. Reduce step_ms")
        hits = item.get("hits_ms", [None]*len(units))
        if not isinstance(hits, list) or len(hits) != len(units):
            raise ValueError("One hit offset or null per unit required")
        for h in hits:
            if h is not None:
                number(h, 0, b - a - 1, True)
        track = number(item.get("track", 8), 0, 100)
        arc = number(item.get("arc", 0), -80, 80)
        size = min(110, (1560 - (len(units) - 1)*track)/sum(widths))
        sub_size = min(45, 1560/advance(sub))
        if size < 23 or sub_size < 23:
            raise ValueError("Text too long. Split it or reduce tracking")
        rows.append(dict(a=a, b=b, units=units, sub=sub, widths=widths,
                         size=size, sub_size=sub_size, step=step, hits=hits,
                         track=track, motion=motion, arc=arc))
    rows.sort(key=lambda r: r["a"])
    until = [0, 0]
    for r in rows:
        slot = next((i for i, end in enumerate(until) if end <= r["a"]), None)
        if slot is None:
            raise ValueError(f'More than two active cues at {r["a"]} ms')
        r["slot"] = slot
        until[slot] = r["b"]
    return rows


def stamp(t):
    sec, ms = divmod(t, 1000)
    minutes, sec = divmod(sec, 60)
    hours, minutes = divmod(minutes, 60)
    return f"{hours:02}:{minutes:02}:{sec:02},{ms:03}"


def subrip(rows):
    edges = sorted({t for r in rows for t in (r["a"], r["b"])})
    events = []
    active = {}
    index = 0
    for start, end in zip(edges, edges[1:]):
        active = {i: r for i, r in active.items() if start < r["b"]}
        while index < len(rows) and rows[index]["a"] == start:
            row = rows[index]
            active[row["slot"]] = row
            index += 1
        if active:
            lines = [str(len(events) + 1), f"{stamp(start)} --> {stamp(end)}"]
            for key in sorted(active):
                row = active[key]
                lines.extend(("".join(row["units"]), row["sub"]))
            events.append("\r\n".join(lines) + "\r\n\r\n")
    return "".join(events).encode("utf-8-sig")


def pose(text, x, y, width, size, age, duration, delay, hit, motion, slot):
    short = duration < 2800
    enter = 290 if short else 570
    u = smooth((age - delay)/enter)
    rem = 1 - u
    dx, dy, angle, k = {
        "glide": (.28, .08, 0, 1),
        "rise": (-.31, .42, 7, 1),
        "script": (-.13, .07, -5, 1),
        "pulse": (0, 0, 8, .56 + .44*u + .09*math.sin(math.pi*u)),
        "sub": (.28, 0, 0, 1),
    }[motion]
    x += dx*size*rem
    y += dy*size*rem
    angle *= rem
    left = duration - age
    release = smooth(1 - left/min(540, duration*.19))
    if motion == "script":
        x += 22*release
        y -= 12*release
    elif motion == "pulse":
        k *= 1 + .04*release
    if hit is not None and hit > delay + 200:
        pulse = smooth((age - hit + 200)/240)*smooth((hit + 620 - age)/580)
        k += .038*pulse
        y -= .035*size*pulse
    alpha = smooth((age - delay)/(.63*enter))*smooth(left/(147 if short else 345))
    c = abs(math.cos(math.radians(angle)))
    s = abs(math.sin(math.radians(angle)))
    ex, ey = (c*width + s*size)/2, (s*width + c*size)/2
    k = min(k, 956/ex, 266/ey)
    x = max(4 + ex*k, min(x, 1916 - ex*k))
    y = max(544 + ey*k, min(y, 1076 - ey*k)) - slot*540
    return dict(text=text, x=x, y=y, width=width*k, size=size*k,
                angle=angle, alpha=alpha, slot=slot, translation=motion == "sub")


def snapshot(rows, at):
    """Sample a single absolute millisecond. Units use a centered parabolic arc."""
    number(at, 0, 359999999, True)
    result = []
    for r in rows:
        if not r["a"] <= at < r["b"]:
            continue
        age, duration = at - r["a"], r["b"] - r["a"]
        size = r["size"]
        widths = [w*size for w in r["widths"]]
        span = sum(widths) + (len(widths) - 1)*r["track"]
        cursor = -span/2
        for j, (unit, width) in enumerate(zip(r["units"], widths)):
            x = cursor + width/2
            y = 777 + r["arc"]*((2*x/span)**2 - 1)
            result.append(pose(unit, 960 + x, y, width, size, age, duration,
                               j*r["step"], r["hits"][j], r["motion"], r["slot"]))
            cursor += width + r["track"]
        sub = r["sub"]
        result.append(pose(sub, 960, 968, advance(sub)*r["sub_size"], r["sub_size"],
                           age, duration, min(220, duration//5), None, "sub", r["slot"]))
    return result


def svg(layout, luma=1.):
    """Static transparent SVG using only generic font fallback."""
    root = ET.Element("svg", xmlns="http://www.w3.org/2000/svg", viewBox="0 0 1920 1080")
    for e in layout:
        ink = compose((.07, .07, .07, 1.), [luma]*5)
        color = round(255*ink[0])
        node = ET.SubElement(root, "text", {
            "transform": f'translate({e["x"]:.4f} {e["y"]:.4f}) rotate({e["angle"] or 0.:.4f})',
            "font-family": "sans-serif", "font-size": f'{e["size"]:.4f}',
            "text-anchor": "middle", "dominant-baseline": "central",
            "textLength": f'{e["width"]:.4f}', "lengthAdjust": "spacingAndGlyphs",
            "xml:space": "preserve", "fill": f"rgb({color},{color},{color})",
            "opacity": f'{e["alpha"]:.6f}'})
        node.text = e["text"]
    return ET.tostring(root, encoding="utf-8", xml_declaration=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("input", type=Path)
    parser.add_argument("--at", type=int, default=0, help="absolute time in milliseconds")
    parser.add_argument("--srt", type=Path, help="new output file, whole timeline")
    parser.add_argument("--svg", type=Path, help="new output file, one static layout")
    parser.add_argument("--luma", type=float, default=1., help="SVG background estimate [0,1]")
    args = parser.parse_args()
    try:
        rows = prepare(json.loads(args.input.read_text("utf-8-sig")))
        layout = snapshot(rows, args.at)
        number(args.luma, 0, 1)
        outputs = [p for p in (args.srt, args.svg) if p is not None]
        if len(set(map(Path.resolve, outputs))) != len(outputs) or any(p.exists() for p in outputs):
            raise ValueError("Choose distinct new paths for SRT and SVG")
        if args.srt:
            with args.srt.open("xb") as f:
                f.write(subrip(rows))
        if args.svg:
            with args.svg.open("xb") as f:
                f.write(svg(layout, args.luma))
        print(json.dumps(layout, ensure_ascii=False, indent=2))
    except (OSError, ValueError) as exc:
        parser.error(str(exc))


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    main()
