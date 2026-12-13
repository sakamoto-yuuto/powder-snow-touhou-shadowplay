"""No media, GPU or master access in these tests."""
import unittest
from pair import setup, layout, left_index, validate_pts, encode_args, make_sample, match_audio


class Clocks(unittest.TestCase):
    def test_live_even_odd(self):
        take = setup('Live')
        self.assertEqual([left_index(take, i) for i in (0, 1, 2, 3, 27070, 27071)],
                         [0, 0, 1, 1, 13535, 13535])

    def test_tv_end_hold(self):
        take = setup('TV')
        idx = [left_index(take, i) for i in range(take.count)]
        self.assertEqual(idx[:8], [0]*7+[1])
        self.assertEqual(idx[-24:], [4460]+[4461]*23)
        self.assertEqual(max(idx), 4461)

    def test_reject_lost_frame(self):
        packets = [dict(pts=i*1000, duration=1000) for i in (0, 2, 1)]
        validate_pts(packets, '1/60000', 3)
        with self.assertRaises(ValueError):
            validate_pts(packets[:2]+packets[:1], '1/60000', 3)

    def test_single_audio_source(self):
        for key in ('Live', 'TV'):
            take = setup(key)
            sample = make_sample(take, 0, 120)
            args = list(map(str, encode_args(sample, 'probe.mp4', 13, False)))
            self.assertEqual([args[i+1] for i, t in enumerate(args) if t == '-map'], ['[pair]', '1:a:0'])
            self.assertEqual(args[args.index('-c:a')+1], 'copy')
            self.assertNotIn('-shortest', args)
            graph = layout(sample)
            self.assertIn('hstack=inputs=2:shortest=1', graph)
            self.assertNotIn('drawtext', graph)
            self.assertNotIn('overlay', graph)
            self.assertIn('color_primaries=bt709:color_trc=bt709:colorspace=bt709', graph)

    def test_smoke_inputs_only(self):
        for key in ('Live', 'TV'):
            take = setup(key)
            self.assertEqual(make_sample(take, 0, 120).right.parent.name, 'out')
            with self.assertRaises(ValueError):
                make_sample(take, 0, take.count)


class Packets(unittest.TestCase):
    def test_payload_clock_and_priming(self):
        old = [dict(pts=-1024, dts=-1024, data_hash='abcd', side_data_list=[dict(skip_samples=1024)])]
        self.assertEqual(match_audio(old, old), 0)
        for changed in (dict(pts=0), dict(dts=0), dict(data_hash='bad'), dict(side_data_list=[])):
            with self.assertRaises(ValueError):
                match_audio(old, [{**old[0], **changed}])
        with self.assertRaises(ValueError):
            match_audio(old, old+old)

    def test_excerpt(self):
        before = [dict(pts=i*1024, dts=i*1024, data_hash=str(i)) for i in range(100)]
        after = [{**row, 'pts':row['pts']-48000, 'dts':row['dts']-48000} for row in before[45:55]]
        self.assertEqual(match_audio(before, after, True, 1), 45)
        with self.assertRaises(ValueError):
            match_audio(before, after[:5]+after[6:], True, 1)


class Installed(unittest.TestCase):
    def test_points_at_the_two_D_releases(self):
        from pair import ROOT, HERE, MASTERS, CACHE, delivery
        for key in ('Live','TV'):
            take = setup(key)
            job = delivery(take, 'check', installed=True)
            self.assertEqual(job.drawing, ROOT/'out'/take.drawing)
            self.assertEqual(job.target, ROOT/'out'/(take.name+'.mp4'))
            self.assertEqual(job.cache, HERE)
            self.assertEqual(job.report, HERE/(take.name+'.installed.json'))
            for mode in ('build','check'):
                stage = delivery(take, mode)
                self.assertEqual(stage.drawing, MASTERS/take.drawing)
                self.assertEqual(stage.target, MASTERS/(take.name+'.mp4'))
                self.assertEqual(stage.cache, CACHE)
                self.assertEqual(stage.report, HERE/(take.name+'.check.json'))

    def test_installed_cannot_encode(self):
        from pair import delivery
        for mode in ('smoke', 'build'):
            with self.assertRaises(ValueError):
                delivery(setup('TV'), mode, installed=True)


if __name__ == '__main__':
    unittest.main()
