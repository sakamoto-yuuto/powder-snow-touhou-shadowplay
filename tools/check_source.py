"""在临时目录运行 sourcebook 的原始算法测试，不需要影片、模型或 FFmpeg。

运行 python tools/check_source.py -v。需要 Python 3.10+、NumPy 和 SciPy。
OpenCV 可选。--without-opencv 显式排除三项依赖 cv2 的画面节奏测试。
临时目录只含指定 Python 模块及手写夹具。夹具只用于模块初始化、路径匹配和
关键帧切点测试，不复现原作的内容、剪辑表或音频。不会启动渲染或编码器。
"""
import argparse
import importlib.util
import os
from pathlib import Path
import shutil
import sys
import tempfile
import unittest

SOURCE = Path(__file__).resolve().parents[1] / "sourcebook"
# Preserve the module layout used by old absolute imports and Path(__file__).
MODULES = {
    "Atelier/motionlab": ("grasp", "test_grasp"),
    "Film/edition": ("tracks", "test_tracks"),
    "Film/edition/camera": ("optics", "test_optics"),
    "Film/look": ("core",),
    "Film/Layers/pairs": ("pair", "test_pair"),
    "Film/Telecast": ("proofread", "twin"),
    "Film/Telecast/delivery": ("test_delivery",),
}
CASES = {
    "test_grasp": 4,
    "test_tracks.Tests.test_wrap": 1,
    "test_tracks.Tests.test_intervals": 1,
    "test_tracks.Tests.test_matrices": 1,
    "test_optics": 4,
    "test_pair": 9,
    "test_delivery": 6,
}
# Only a path and a synthetic upper bound are needed. Calling the actual
# shot lookup would mean a test has started depending on unreleased material.
CUE = """from pathlib import Path
D = Path(__file__).resolve().parent
AUDIO = D / 'unused.wav'
FTRACK = D / 'unused.mp4'
TOTAL = 30000

def locate(*args):
    raise AssertionError('No real cue data is available')
"""


def prepare(root, opencv):
    import numpy as np

    modules = dict(MODULES)
    if opencv:
        modules["Film/Layers"] = ("unit", "assemble", "sound", "cadence", "test_cadence")
    for folder, names in modules.items():
        target = root / folder
        target.mkdir(parents=True, exist_ok=True)
        for name in names:
            filename = name + ".py"
            shutil.copyfile(SOURCE / folder / filename, target / filename)
        sys.path.insert(0, str(target))

    film = root / "Film"
    (film / "Telecast/cue.py").write_text(CUE, encoding="utf8")
    (film / "cuts").mkdir()
    (film / "cuts/film.txt").write_text(
        "0 A 0 in synthetic\n1.25 B 1 in synthetic\n4.5 C 2 in synthetic\n", encoding="ascii")
    (film / "music").mkdir()
    (film / "music/score.json").write_text("{}", encoding="ascii")
    for stem in ("curves", "mouth"):
        np.savez(film / "music" / (stem + ".npz"))
    # pair.setup() unpacks exactly one matching name. The file stays empty.
    (film / "inputs").mkdir()
    (film / "inputs/fixture Live Ver.flv").touch()
    return film


def check(opencv, verbosity):
    cases = dict(CASES)
    if opencv:
        cases["test_cadence"] = 3
    else:
        print("EXCLUDED 3: test_cadence (OpenCV absent or disabled)")
    print("EXCLUDED 2: test_tracks.Tests.test_couture, test_sample (original assets)")
    print("Fixtures: synthetic cuts, empty score/arrays, cue paths and a filename only.", flush=True)
    suite = unittest.TestSuite()
    expected = sum(cases.values())
    counts_ok = True
    for name, count in cases.items():
        group = unittest.defaultTestLoader.loadTestsFromName(name)
        if group.countTestCases() != count:
            counts_ok = False
            print(f"Count mismatch: {name}, expected {count}, found {group.countTestCases()}")
        suite.addTests(group)
    result = unittest.TextTestRunner(stream=sys.stdout, verbosity=verbosity).run(suite)
    if (not counts_ok or not result.wasSuccessful() or result.skipped or result.expectedFailures
            or result.testsRun != expected):
        print(f"INCOMPLETE: expected {expected}, ran {result.testsRun}, skipped {len(result.skipped)}")
        return 1
    print(f"PASS: {result.testsRun} original tests, excluded {2 if opencv else 5}.")
    return 0


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("-v", "--verbose", action="store_true")
    parser.add_argument("--without-opencv", action="store_true", help="排除 test_cadence")
    args = parser.parse_args()
    if sys.flags.optimize:
        parser.error("请关闭 Python -O，保留所有断言")
    for package in ("numpy", "scipy"):
        if importlib.util.find_spec(package) is None:
            parser.error(f"缺少 {package}，请先安装 NumPy 和 SciPy")
    opencv = not args.without_opencv and importlib.util.find_spec("cv2") is not None
    sys.dont_write_bytecode = True
    for key in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS"):
        os.environ[key] = "1"
    old = Path.cwd()
    with tempfile.TemporaryDirectory(prefix="source-check-") as tmp:
        root = Path(tmp).resolve()
        os.environ["PS_ASSETS"] = str(root / "workspace")
        try:
            os.chdir(prepare(root, opencv))
            return check(opencv, 2 if args.verbose else 1)
        finally:
            # unit.py also changes the cwd. Windows needs it restored before cleanup.
            os.chdir(old)


if __name__ == "__main__":
    sys.exit(main())
