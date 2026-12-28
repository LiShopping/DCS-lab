"""Media-free regression checks for the public C05 cut."""

import hashlib
from pathlib import Path
import tempfile
import unittest

import assemble
import flight


class Timeline(unittest.TestCase):
    def setUp(self):
        self.plan = assemble.load_plan()

    def test_chapters(self):
        frames = [s["frame"] for s in self.plan["stops"]]
        self.assertEqual(frames[15:19], [4743, 5287, 6015, 6565])
        self.assertEqual(frames[25:27], [11067, 11347])
        self.assertEqual(assemble.time_labels(14953), ("00:05:11.521", "00:05:11:25"))
        metadata = assemble.metadata(self.plan, ticks=1000)
        self.assertEqual(metadata.count("[CHAPTER]"), 35)
        self.assertIn("START=9241000\nEND=9655000\ntitle=22 · AGV 机器人接板", metadata)
        self.assertIn("END=14953000", metadata)

    def test_edit_boundaries(self):
        edits = self.plan["edits"]
        self.assertEqual(sum(e["end_exclusive"] - e["start"] for e in edits), 1424)
        self.assertEqual(edits[2]["end_exclusive"], edits[3]["start"])
        self.assertEqual(edits[3]["source_start"], 30)
        self.assertEqual((edits[5]["end_exclusive"] - edits[5]["start"]) // 2, 79)
        self.assertEqual(edits[-1]["end_exclusive"], 11069)
        self.assertEqual(edits[1]["end_exclusive"], 6015)
        self.assertGreaterEqual(edits[2]["start"], 7487)

    def test_reject_wrong_frames(self):
        self.plan["stops"][18]["frame"] += 1
        with self.assertRaises(ValueError):
            assemble.validate(self.plan)

    def test_reject_overlap(self):
        self.plan["edits"][3]["start"] -= 1
        with self.assertRaises(ValueError):
            assemble.validate(self.plan)

    def test_reject_half_pair(self):
        self.plan["edits"][5]["end_exclusive"] -= 1
        with self.assertRaises(ValueError):
            assemble.validate(self.plan)

    def test_reject_wide_shot_gap(self):
        self.plan["edits"][3]["start"] += 1
        with self.assertRaises(ValueError):
            assemble.validate(self.plan)

    def test_reject_partial_digest(self):
        self.plan["inputs"][0]["sha256"] = "abc"
        with self.assertRaises(ValueError):
            assemble.validate(self.plan)

    def test_reveal_and_land(self):
        rows = [flight.sample(frame) for frame in range(1629, 1776)]
        self.assertAlmostEqual(rows[0][1], 0.256558, places=6)
        self.assertGreater(rows[0][-2], rows[0][-1])
        for a, b in zip(rows, rows[1:]):
            self.assertLess(a[1], b[1])
            self.assertGreaterEqual(a[2], b[2])
            self.assertLessEqual(a[-2], b[-2])
            self.assertLessEqual(a[-1], b[-1])
        self.assertEqual(rows[-1][6:], (894, 960, 1026, 1, 1))
        self.assertNotEqual(flight.warp(0.64, 0), flight.warp(0.64, 294))
        for depth in (0, 294):
            self.assertEqual(flight.warp(3.31, depth), (1, 0, 0, 0, 1, 0, 0, 0))

    def test_reject_corrupt_input(self):
        with tempfile.TemporaryDirectory() as folder:
            part = Path(folder) / "example.mp4"
            spec = {"bytes": 4, "sha256": hashlib.sha256(b"test").hexdigest()}
            with self.assertRaises(ValueError):
                assemble.check_file(part, spec)
            part.write_bytes(b"test")
            self.assertEqual(assemble.check_file(part, spec), spec["sha256"])
            part.write_bytes(b"TEST")
            with self.assertRaises(ValueError):
                assemble.check_file(part, spec)

    def test_no_overwrite(self):
        with tempfile.TemporaryDirectory() as folder:
            with self.assertRaises(FileExistsError):
                assemble.assemble(self.plan, [], Path(folder), "unused")

    def test_concat_quoting(self):
        entry = assemble.playlist([Path("a b'c.mp4")], [{"frames": 4743}])
        self.assertIn("a b'\\''c.mp4'", entry)
        self.assertIn("duration 98.812500000000", entry)
        with self.assertRaises(ValueError):
            assemble.playlist([Path("a\nb.mp4")], [{"frames": 4743}])


if __name__ == "__main__":
    unittest.main()
