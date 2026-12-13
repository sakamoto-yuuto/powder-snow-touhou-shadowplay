"""Compare the original and optimized V2 piano on separate CPU canvases."""
from pathlib import Path
import argparse
import json
from statistics import median
import sys
from time import perf_counter

import numpy as np
import skia

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE.parent), str(HERE.parent.parent / "studio")]
from keys import piano
import keyperf


def timed(fn, canvas, t, duration, variant):
    start = perf_counter()
    fn(canvas, t, duration, variant)
    return round((perf_counter() - start) * 1000, 4)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--frames", type=int, default=4)
    parser.add_argument("--variants", type=int, nargs="+", default=[0, 1, 2, 3])
    args = parser.parse_args()
    a = np.full((1080, 1920, 4), 37, np.uint8)
    b = np.full_like(a, 17)
    c, d = skia.Canvas(a), skia.Canvas(b)
    results = []
    for v in args.variants:
        duration = (28.87, 73.87, 235., 391.)[v] - piano.STARTS[v]
        cold = timed(keyperf.draw, d, 0., duration, v)
        cold_ref = timed(piano.draw, c, 0., duration, v)
        assert np.array_equal(a, b), "cold frame differs"
        print(f"variant={v} cold_original_ms={cold_ref} cold_fast_ms={cold}", flush=True)
        for i in range(args.frames):
            t = round([.43, 1.6, duration*.78, duration+.18][i % 4] * 60 + i // 4) / 60
            if i % 2:
                fast = timed(keyperf.draw, d, t, duration, v)
                ref = timed(piano.draw, c, t, duration, v)
            else:
                ref = timed(piano.draw, c, t, duration, v)
                fast = timed(keyperf.draw, d, t, duration, v)
            if not np.array_equal(a, b):
                diff = np.abs(a.astype(np.int16) - b)
                raise AssertionError((v,t,diff.max(),diff.mean(),np.count_nonzero(diff)))
            item = dict(variant=v, t=t, original_ms=ref, fast_ms=fast, max_error=0)
            results.append(item)
            print(json.dumps(item), flush=True)
    ref = [x["original_ms"] for x in results]
    fast = [x["fast_ms"] for x in results]
    print(json.dumps(dict(frames=len(results), original_median_ms=median(ref),
                          fast_median_ms=median(fast), median_ratio=median(ref)/median(fast),
                          total_ratio=sum(ref)/sum(fast), max_error=0)), flush=True)


if __name__ == "__main__":
    main()
