"""Local entry point for the Powder Snow tools. Python 3.10 or newer."""
from __future__ import annotations

import argparse
from collections import Counter
import hashlib
import importlib.metadata
import importlib.util
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parent
KIT = ROOT / "kits"
MANIFEST = "SHA256SUMS.txt"
VERSION = "1.0.1"
ENV = dict(os.environ, PYTHONUTF8="1", PYTHONDONTWRITEBYTECODE="1", OMP_NUM_THREADS="1",
           OPENBLAS_NUM_THREADS="1", MKL_NUM_THREADS="1", NUMEXPR_NUM_THREADS="1")


def package(label: str, distribution: str | None = None) -> str:
    if not importlib.util.find_spec(label):
        return "not installed"
    try:
        return importlib.metadata.version(distribution or label)
    except importlib.metadata.PackageNotFoundError:
        return "available"


def doctor(args: argparse.Namespace) -> None:
    print(f"Powder Snow {VERSION}  |  Python {sys.version.split()[0]}")
    print("Offline title editor: kits/titles/demo.html")
    print("Title CLI and source search: Python standard library")
    for mod in ("numpy", "scipy", "moderngl", "cv2", "skia"):
        dist = {"skia": "skia-python", "cv2": "opencv-python"}.get(mod)
        version = package(mod, dist)
        if mod == "cv2" and version == "available":
            version = package(mod, "opencv-python-headless")
        print(f"{mod:10s} {version}")
    for label, exe in [("ffmpeg", "ffmpeg"), ("ffprobe", "ffprobe"), ("blender", args.blender)]:
        print(f"{label:10s} {shutil.which(exe) or 'not on PATH'}")
    print("The check command runs the smoke tests. No automatic installations.")


def digest(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def verify(args: argparse.Namespace) -> None:
    # The manifest is relative to this extracted copy. Never follow an absolute path.
    seen: set[str] = set()
    errors = []
    for line in (ROOT / MANIFEST).read_text(encoding="utf-8").splitlines():
        sha, name = line.split("  ", 1)
        path = ROOT / name
        if (len(sha) != 64 or not name or name in seen or "\\" in name or
                ":" in name or name == MANIFEST or Path(name).is_absolute() or
                ".." in Path(name).parts or path.is_symlink() or path.resolve() != path or
                not path.resolve().is_relative_to(ROOT)):
            raise ValueError("Invalid manifest entry: " + name)
        seen.add(name)
        if not path.is_file() or sha != digest(path):
            errors.append(name)
    if not seen:
        raise ValueError("The manifest is empty")
    if args.strict:
        actual = {p.relative_to(ROOT).as_posix() for p in ROOT.rglob("*") if p.is_file()}
        errors += sorted(actual - seen - {MANIFEST})
    if errors:
        raise ValueError("New, changed or missing files:\n" + "\n".join(errors))
    print(f"PASS  {len(seen)} recorded files, SHA-256")


def search(args: argparse.Namespace) -> None:
    files = json.loads((ROOT / "sourcebook/catalog.json").read_text(encoding="utf-8"))
    if not args.words:
        for name, count in sorted(Counter(f["group"] for f in files).items()):
            print(f"{name:15s} {count:3d}")
        print(f"{len(files)} documents. Example: python snow.py find hand contact")
        return
    hits = 0
    for f in files:
        values = [f["path"], f["group"], *f.get("api", []), *f.get("imports", [])]
        text = " ".join(values).casefold()
        if all(w.casefold() in text for w in args.words):
            print(f"{f['group']:14s} sourcebook/{f['path']}")
            hits += 1
    print(f"{hits} matching files")


def invoke(label, command, cwd, quiet=False):
    print("\n-- " + label, flush=True)
    task = subprocess.run(command, cwd=cwd, env=ENV, stdout=subprocess.PIPE if quiet else None,
                          stderr=subprocess.STDOUT if quiet else None)
    if task.returncode and quiet:
        print(task.stdout.decode("utf-8", "replace"))
    if task.returncode == 77:
        raise RuntimeError(label + " skipped by the host. See requirements for this optional check.")
    if task.returncode:
        raise RuntimeError(f"{label} failed (exit {task.returncode})")
    return task.stdout


def python(label, folder, script, *args, quiet=False):
    return invoke(label, [sys.executable, "-B", script, *map(str, args)], folder, quiet=quiet)


def demo(args: argparse.Namespace) -> None:
    target = args.output.expanduser().resolve()
    target.mkdir(parents=True, exist_ok=False)
    folder = KIT / "titles"
    # A single typeset moment, plus a bilingual subtitle stream. No movie, no network.
    result = python("Title layout", folder, "titlekit.py", "example.json", "--at", 1800,
                    "--srt", target / "example.srt", "--svg", target / "example.svg", quiet=True)
    layout = json.loads(result.decode("utf-8"))
    (target / "layout.json").write_text(json.dumps(layout, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    plan = python("Edit plan", KIT / "tracks", "tracks.py", "plan", 600,
                  "--range", 137, 181, "--range", 411, 423, quiet=True)
    (target / "replace.json").write_text(json.dumps(json.loads(plan), indent=2) + "\n", encoding="utf-8")
    print(f"Created example.srt, example.svg, layout.json and replace.json in {target}")


def check(args: argparse.Namespace) -> None:
    if not __debug__:
        raise ValueError("Run without -O so assertions remain active")
    flags = set(args.only or ["base"])
    if "all" in flags:
        flags = {"base", "motion", "stage", "foley", "tracks", "source", "glsl", "blender"}
        if args.font or "alpha" in args.only:
            flags.add("alpha")
        else:
            print("Optional MOV test skipped. Supply --font to include it.")
    if "alpha" in flags and (not args.font or not args.font.is_file()):
        raise ValueError("Pass --font with the path to a local font file containing Latin A")
    if "base" in flags:
        python("Bilingual layouts", KIT / "titles", "-m", "unittest", "discover", "-v")
        with tempfile.TemporaryDirectory(prefix="snow-check-") as tmp:
            out = Path(tmp) / "Example"
            demo(argparse.Namespace(output=out))
            if len(list(out.iterdir())) != 4:
                raise RuntimeError("Unexpected sample output")
    if "motion" in flags:
        python("Motion", KIT / "motion", "-m", "unittest", "-v", "test_motion")
    if "stage" in flags:
        python("Stage geometry", KIT / "stage", "selftest.py")
    if "foley" in flags:
        folder = KIT / "foley"
        # Check both the delivered samples and an independently synthesized bank.
        python("Foley bank", folder, "verify.py", "bank", "--compare")
        with tempfile.TemporaryDirectory(prefix="foley-") as td:
            out = Path(td) / "bank"
            python("Foley synthesis", folder, "studio.py", out)
            python("Foley measurements", folder, "verify.py", out, quiet=True)
            same = sum(digest(f) == digest(folder / "bank" / f.name) for f in out.glob("*.wav"))
            print(f"Fresh WAVs byte-identical to the release: {same}/15")
            if args.exact_audio and same != 15:
                raise RuntimeError("The DSP environment changed one or more recordings")
    if "tracks" in flags:
        python("Three-track fixture", KIT / "tracks", "test_tracks.py", "-v")
    if "alpha" in flags:
        python("Transparent MOV and splice", KIT / "titles", "check_mov.py", "--font", args.font.resolve())
    if "source" in flags:
        python("Production algorithms", ROOT, "tools/check_source.py", "-v")
    if "glsl" in flags:
        python("OpenGL compile and link only", KIT / "stage", "check_glsl.py")
    if "blender" in flags:
        exe = shutil.which(args.blender)
        if not exe:
            raise RuntimeError("Pass --blender with the path to a local Blender executable")
        launch = [str(Path(exe).resolve()), "--background", "--factory-startup",
                  "--disable-autoexec", "-t", "2", "--python-exit-code", "1", "--python"]
        for study in ("v18", "quad"):
            invoke("Static model / " + study, launch + ["build.py", "--", "--study", study], KIT / "model")
        invoke("Armatures and drivers", launch + ["blender_check.py"], KIT / "stage")
    print("\nPASS  " + ", ".join(sorted(flags)))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--version", action="version", version=VERSION)
    sub = parser.add_subparsers(required=True)
    def command(name, handler, text):
        child = sub.add_parser(name, help=text)
        child.set_defaults(handler=handler)
        return child
    doc = command("doctor", doctor, "report optional dependencies, no installation")
    finder = command("find", search, "search the production code index by path, import, or symbol")
    finder.add_argument("words", nargs="*")
    ver = command("verify", verify, "verify this release against SHA256SUMS.txt")
    ver.add_argument("--strict", action="store_true", help="also reject files added since extraction")
    d = command("demo", demo, "export a small bilingual example into a NEW folder")
    d.add_argument("output", type=Path)
    chk = command("check", check, "run local tests, standard library by default")
    chk.add_argument("only", nargs="*", metavar="GROUP",
                     help="base, tracks, motion, stage, foley, source, glsl, blender, alpha or all")
    chk.add_argument("--font", type=Path, help="local font with Latin A for the optional alpha test")
    chk.add_argument("--exact-audio", action="store_true", help="require bit-exact resynthesis of all sounds")
    for c in (doc, chk):
        c.add_argument("--blender", default=os.environ.get("BLENDER", "blender"), help="Blender executable")
    args = parser.parse_args()
    if getattr(args, "handler", None) is check:
        unknown = set(args.only) - set("base tracks motion stage foley source glsl blender alpha all".split())
        if unknown:
            parser.error("Unknown group: " + ", ".join(sorted(unknown)))
    try:
        args.handler(args)
    except (OSError, ValueError, RuntimeError, subprocess.SubprocessError) as e:
        print(f"Error: {e}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
