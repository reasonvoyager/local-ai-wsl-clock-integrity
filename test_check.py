"""Synthetic clocks only. No WSL or service calls."""
import contextlib
import io
import unittest
from unittest.mock import patch

import check


def series(rate=1, settling=1):
    rows = []
    for i in range(25):
        wall = i * 10**10
        adjusted = round((min(i, 12)*settling + max(i-12, 0)*rate) * 1e10)
        rows.append(check.Sample(wall, 10**9, wall, (adjusted, adjusted, wall, wall), 300000))
    return rows


class Tests(unittest.TestCase):
    def score(self, rows):
        with contextlib.redirect_stdout(io.StringIO()):
            return check.assess(rows)

    def test_settling(self):
        self.assertTrue(self.score(series(settling=1.1)))

    def test_fast_and_slow(self):
        for rate in (1.1, .92):
            self.assertFalse(self.score(series(rate)))

    def test_utc_offset(self):
        self.assertFalse(self.score([r._replace(utc_ns=r.utc_ns+101000000) for r in series()]))

    def test_small_step(self):
        rows = series()
        rows[-1] = rows[-1]._replace(guest=(240000000000,)*3 + (240021000000,))
        self.assertFalse(self.score(rows))

    def test_inconclusive(self):
        for change in (dict(frequency=1), dict(count=1), dict(latency_ns=11000000)):
            rows = series()
            rows[-1] = rows[-1]._replace(**change)
            with self.assertRaises(ValueError):
                self.score(rows)
        with self.assertRaises(ValueError):
            self.score(series()[:-1])

    def test_protocol(self):
        with patch("check.select.select", return_value=([1], [], [])), \
             patch("check.os.read", return_value=b"4 100 10 621355968000000001\r\n"), \
             patch("check.stamp", side_effect=[(1,)*4, (5,)*4]*2), \
             patch("check.subprocess.Popen") as proc:
            self.assertEqual(check.sample(proc, 4), check.Sample(100, 10, 100, (3,)*4, 4))
            with self.assertRaises(ValueError):
                check.sample(proc, 5)


if __name__ == "__main__":
    unittest.main()
