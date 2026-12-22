"""ROS 없이 가상의 시각을 넣어 송신 조건과 수신기 동작을 점검합니다."""
import unittest

from protocol import LAB, Link, Radio, load_policy

POSE = dict(x=1.0, y=2.0, yaw=0.0, phase='DRIVE')


def accept_all(rows):
    return [[r[0], r[1]] for r in rows]


def packet(stamp, seq=1):
    return dict(robot='waffle1', stamp=stamp, seq=seq, frame='map', **POSE)


class RadioTests(unittest.TestCase):
    def setUp(self):
        self.radio = Radio()

    def send(self, now):
        self.radio.advance(now)
        self.radio.schedule(now, POSE, 'test', 'waffle1')

    def seqs(self, now):
        return [p['seq'] for p in self.radio.due(now)]

    def test_auto_timeline(self):
        self.radio.set_mode('auto', 700)
        for t, mode in [(0, 'normal'), (3000, 'delay'), (8000, 'normal'), (11000, 'loss'),
                        (15000, 'normal'), (18000, 'duplicate'), (21000, 'reverse'),
                        (24000, 'odom'), (26000, 'normal')]:
            self.radio.advance(t+700)
            self.assertEqual(self.radio.mode, mode)
        self.assertEqual(self.radio.remaining(26700), 0)

    def test_delay_preserves_stamp(self):
        self.radio.set_mode('delay', 100)
        self.send(100)
        self.assertEqual(self.seqs(899), [])
        self.assertEqual(next(self.radio.due(900))['stamp'], 100)

    def test_loss_and_recovery(self):
        self.radio.set_mode('loss', 0)
        self.send(0)
        self.send(3900)
        self.send(4000)
        self.assertEqual(self.seqs(4000), [3])
        self.assertEqual(self.radio.lost, 2)

    def test_manual_reset_clears_queue(self):
        self.radio.set_mode('delay', 0)
        self.send(0)
        self.radio.set_mode('normal', 100)
        self.send(100)
        self.assertEqual(self.seqs(1000), [2])

    def test_duplicate(self):
        self.radio.set_mode('duplicate', 0)
        self.send(0)
        self.assertEqual(self.seqs(29), [1])
        self.assertEqual(self.seqs(30), [1])

    def test_out_of_order(self):
        self.radio.set_mode('reverse', 0)
        for t in range(0, 500, 100):
            self.send(t)
        self.assertEqual(self.seqs(500), [1, 2, 4, 5, 3])

    def test_frame_change(self):
        self.radio.set_mode('odom', 0)
        self.send(0)
        self.send(4100)
        self.assertEqual([p['frame'] for p in self.radio.due(4100)], ['odom', 'map'])

    def test_bad_controls(self):
        for args in [('unknown', 0), ('loss', 0, -1), ('delay', 0, 2001),
                     ('delay', 0, True), ('loss', 0, 0, 0), ('loss', 0, 0, 15001)]:
            with self.assertRaises(ValueError):
                self.radio.set_mode(*args)


class LinkTests(unittest.TestCase):
    def test_age_silence_and_recovery(self):
        link = Link()
        self.assertEqual(link.snapshot(0, POSE)['status'], 'INIT')
        link.receive(packet(0), 30, accept_all)
        for now, status in [(500, 'LIVE'), (501, 'STALE'), (1229, 'STALE'), (1230, 'GAP')]:
            self.assertEqual(link.snapshot(now, POSE)['status'], status)
        link.receive(packet(1500, 2), 1501, accept_all)
        self.assertEqual(link.snapshot(1501, POSE)['status'], 'LIVE')

    def test_rejection_preserves_last_accepted_pose(self):
        link = Link()
        link.receive(packet(0), 0, accept_all)
        def reject_new(rows):
            self.assertEqual(rows, [['waffle1', 1, 0, 'map'], ['waffle1', 3, 801, 'map']])
            return accept_all(rows[:-1])
        link.receive(packet(500, 3), 1301, reject_new)
        state = link.snapshot(1330, dict(POSE, x=1.2))
        self.assertEqual((state['status'], state['age'], state['silence']), ('STALE', 1330, 29))
        self.assertEqual((state['last']['seq'], state['error'], state['reject']), (1, .2, 1))

    def test_independent_receivers(self):
        a, b = Link(), Link()
        a.receive(packet(0), 0, accept_all)
        b.receive(packet(0), 0, accept_all)
        a.receive(packet(1400, 2), 1401, accept_all)
        self.assertEqual(a.snapshot(1500, POSE)['status'], 'LIVE')
        self.assertEqual(b.snapshot(1500, POSE)['status'], 'GAP')

    def test_invalid_return_value(self):
        with self.assertRaises(ValueError):
            Link().receive(packet(0), 1, lambda rows: True)

    def test_starter_baseline(self):
        solve, score = load_policy(LAB / 'starter/22.py')
        self.assertEqual(score, '1/4')
        link = Link()
        self.assertEqual(link.receive(packet(0), 3, solve), 'accept')
        self.assertEqual(link.receive(packet(0), 33, solve), 'accept')


if __name__ == '__main__':
    unittest.main()
