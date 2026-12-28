import json, sys, tempfile, unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import backing, medir, solo


class Medir(unittest.TestCase):
    def test_grid_and_check_on_synth(self):
        """Violão sintetizado com tempos conhecidos: a grade precisa achá-los."""
        with tempfile.TemporaryDirectory() as d:
            s = backing.build(Path(d), "x", "", 96, "D A Bm G D A Bm G D", "D . D U . U D U", 1)
            y = medir.load(Path(d) / "audio.m4a")
        t0, bar, ts = medir.fit_grid(y, medir.parse_seq("A Bm G D A Bm G"), 1, 1.5, 3.5, (2.2, 2.8))
        self.assertAlmostEqual(bar, 2.5, delta=0.02); self.assertAlmostEqual(t0, 2.5, delta=0.12)
        c, T = medir.chroma(y); names = {x["name"] for x in s["chords"]}
        for a, b in zip(s["chords"], s["chords"][1:]):
            self.assertEqual(max(names, key=lambda n: medir.template_score(c, T, medir.tones(n, 1), a["t"], b["t"])), a["name"])

    def test_seq(self):
        self.assertEqual(medir.parse_seq("C:0.5 | G D"), [("C", .5), ("G", 1), ("D", 1)])


class Solo(unittest.TestCase):
    def test_example_is_valid_and_errors_are_clear(self):
        d = json.loads((Path(__file__).resolve().parents[2] / "solos/exemplo.json").read_text(encoding="utf-8"))
        solo.check(d)
        self.assertEqual({n["kind"] for n in d["notes"]}, {"pick", "slide", "hammer", "pull", "bend", "release"})
        d["notes"][0]["f"] = [9]
        with self.assertRaises(SystemExit):
            solo.check(d)


if __name__ == "__main__":
    unittest.main()
