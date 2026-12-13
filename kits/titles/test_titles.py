import json
from math import cos, radians, sin
from pathlib import Path
import unittest
from xml.etree import ElementTree as ET

import titlekit as kit
from ink_math import compose, straight_rgba, video_luma


class TimelineTests(unittest.TestCase):
    def setUp(self):
        self.raw = json.loads(Path(__file__).with_name("example.json").read_text("utf-8"))
        self.rows = kit.prepare(self.raw)

    def test_offline_fixture(self):
        html = Path(__file__).with_name("demo.html").read_text("utf-8")
        embedded = html.split('<script type="application/json" id="fixture">', 1)[1]
        self.assertEqual(json.loads(embedded.split("</script>", 1)[0]), self.raw)

    def test_overlap_is_partitioned(self):
        srt = kit.subrip(self.rows)
        self.assertTrue(srt.startswith(b"\xef\xbb\xbf"))
        s = srt.decode("utf-8-sig")
        self.assertNotIn("\n", s.replace("\r\n", ""))
        self.assertEqual(s.count("-->"), 4)
        self.assertIn("00:00:01,200 --> 00:00:02,600\r\n北を探す\r\n"
                      "寻找北方\r\n経路 07\r\n第七号路线\r\n\r\n", s)

    def test_half_open_and_fixed_slots(self):
        self.assertEqual(len(kit.snapshot(self.rows, 1199)), 5)
        self.assertEqual(len(kit.snapshot(self.rows, 1200)), 8)
        self.assertEqual(len(kit.snapshot(self.rows, 2600)), 3)
        self.assertEqual(kit.snapshot(self.rows, 7000), [])
        self.assertEqual(kit.snapshot(self.rows, 2100)[-1]["y"],
                         kit.snapshot(self.rows, 2800)[-1]["y"])

    def test_hit_and_stagger(self):
        hit = kit.snapshot(self.rows, 1250)
        self.assertGreater(hit[3]["size"], hit[0]["size"])
        self.assertEqual(hit[6]["alpha"], 0)
        self.assertGreater(hit[5]["alpha"], 0)
        self.assertLess(kit.snapshot(self.rows, 2599)[0]["alpha"], 0.01)

    def test_svg_escapes_text(self):
        row = {**self.raw[1], "units": ["<a&b>"]}
        svg = kit.svg(kit.snapshot(kit.prepare([row]), 2000))
        self.assertEqual(ET.fromstring(svg)[0].text, "<a&b>")
        self.assertNotIn(b"<animate", svg)

    def test_gaps_and_slot_reuse(self):
        a = dict(start_ms=0, end_ms=300, units=["A"], translation="甲")
        b = dict(start_ms=100, end_ms=500, units=["B"], translation="乙")
        c = dict(start_ms=300, end_ms=400, units=["C"], translation="丙")
        d = dict(start_ms=800, end_ms=900, units=["D"], translation="丁")
        rows = kit.prepare([b, c, d, a])
        self.assertEqual([r["slot"] for r in rows], [0, 1, 0, 0])
        self.assertEqual(kit.snapshot(rows, 500), [])
        self.assertEqual(kit.subrip(rows).count(b"-->"), 5)
        self.assertEqual(kit.stamp(3600001), "01:00:00,001")

    def test_invalid_inputs(self):
        for err in [{"end_ms": 0}, {"start_ms": False}, {"start_ms": 1.5},
                    {"units": ["x\n"]}, {"units": ["\u0000"]}, {"arc": float("nan")},
                    {"hits_ms": [0]}, {"motion": "unknown"}, {"step_ms": 1000},
                    {"track": -10}, {"units": ["放" * 500], "hits_ms": [0]}]:
            with self.subTest(err=err), self.assertRaises(ValueError):
                kit.prepare([{**self.raw[0], **err}])
        with self.assertRaises(ValueError):
            kit.prepare([self.raw[0]] * 3)

    def test_safe_box_for_each_rotated_unit(self):
        for t in range(0, 7000, 37):
            for e in kit.snapshot(self.rows, t):
                c, s = abs(cos(radians(e["angle"]))), abs(sin(radians(e["angle"])))
                dx = (e["width"] * c + e["size"] * s) / 2
                dy = (e["width"] * s + e["size"] * c) / 2
                self.assertGreaterEqual(min(e["x"] - dx, 1920 - e["x"] - dx), 4)
                self.assertGreaterEqual(min(e["y"] - dy, 1080 - e["y"] - dy), 4)


class InkTests(unittest.TestCase):
    def test_straight(self):
        self.assertEqual(straight_rgba(bytes([0, 0, 0, 0, 64, 0, 128, 128])),
                         bytes([0, 0, 0, 0, 128, 0, 255, 128]))
        for bad in (bytes([0]), bytes([129, 0, 0, 128])):
            with self.assertRaises(ValueError):
                straight_rgba(bad)

    def test_all_valid_channel_values_round_trip(self):
        for a in range(256):
            source = bytes(v for c in range(a + 1) for v in (c, c, c, a))
            restored = straight_rgba(source)
            self.assertEqual(restored[3::4], source[3::4])
            self.assertEqual([(c*a + 127)//255 for c in restored[::4]], list(range(a + 1)))

    def test_luma_and_auto(self):
        self.assertEqual([video_luma(i) for i in (0, 16, 235, 255)], [0, 0, 1, 1])
        self.assertEqual(compose((0, 0, 0, 1), [0]*5), (1, 1, 1, 1))
        self.assertEqual(compose((0, 0, 0, 1), [1]*5), (0, 0, 0, 1))
        self.assertAlmostEqual(compose((0, 0, 0, 1), [.455]*5)[0], .5)

    def test_over(self):
        self.assertEqual(compose((1, 1, 1, 0), [1]*5), (0, 0, 0, 0))
        out = compose((1, 0, 0, .5), [1]*5, lower=(0, 0, 1, .5), dark=0)
        self.assertEqual(out, (2/3, 0, 1/3, .75))
        self.assertEqual(compose((0, 0, 0, 0), [1]*5, coast=.5, shade=.5, dark=0),
                         (2/3, 2/3, 2/3, .75))


if __name__ == "__main__":
    unittest.main()
