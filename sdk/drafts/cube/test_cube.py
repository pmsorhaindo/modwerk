"""Stock-free checks, runnable from the draft and the doctor's staged copy."""
import json
from pathlib import Path
import sys
import runpy
import unittest

HERE = Path(__file__).resolve().parent
SDK = next(parent for parent in HERE.parents if parent.name == "sdk")
sys.path.insert(0, str(SDK / "octabam/tools"))
import cube_model as model
import generate
import generate_cube
import manifest
import static_manifest
from remix import stock
from remix.schema import NO_FALLBACK


class CubeTests(unittest.TestCase):
    def test_contract(self):
        doc = json.loads((HERE / "octamod.module.json").read_text())
        notes = json.loads((HERE / "CHANGELOG.json").read_text())
        self.assertEqual(doc["version"], notes[0]["version"])
        for module in (manifest.MODULE, static_manifest.MODULE):
            self.assertEqual((module.name, module.key, module.category.value, module.author),
                             (doc["id"], doc["key"], doc["category"], doc["author"]["github"]))
        self.assertEqual({c["name"]: c["default"] for c in doc["controls"]}, model.DEFAULTS)
        for control in doc["controls"]:
            name = control["name"]
            self.assertEqual(control["count"], model.COUNTS.get(name, 121 if name == "PTCH" else 128))

    def test_private_recipe(self):
        remix = runpy.run_path(str(HERE / "static_remix.py"))["REMIX"]
        self.assertTrue(remix.static_stock)
        self.assertEqual(remix.fallback, NO_FALLBACK)
        self.assertEqual(remix.modules, ("CUBE", *(m.key for m in stock.MODULES)))
        self.assertEqual(static_manifest.VOICE.payloads, {"B"})
        self.assertEqual(static_manifest.VOICE.hooks[0].site_on("B"), 0x1A2)
        self.assertFalse(manifest.MODULE.detours)
        for unit in static_manifest.MODULE.linked:
            self.assertTrue(unit.dram)
            self.assertTrue((HERE / Path(unit.source).name).is_file())

    def test_generated_sources(self):
        self.assertEqual(generate.tables(), (HERE / "cube_tables.inc").read_text())
        self.assertEqual(generate.voice(), (HERE / "cube_voice.asm").read_text())

    def test_wave_bank(self):
        bank = generate_cube.cube()
        self.assertEqual(len(generate_cube.to_bin(bank)), 262144)
        for x in (0, 127):
            for y in (0, 127):
                for z in (0, 127):
                    frame = bank[7 if z else 0][(56 if y else 0) + (7 if x else 0)]
                    self.assertEqual(model.morph_samples(bank, (x, y, z, 7), 0, 256), frame)

    def test_flex_intervals(self):
        def step(value):
            return model.controls(dict(model.DEFAULTS, PTCH=value))["inc_a"]
        for value in range(4, 125):
            self.assertAlmostEqual(step(value) / step(64), 2 ** ((value - 64) / 60), delta=0.00002)
        self.assertAlmostEqual(step(124) / step(64), 2, delta=0.00002)
        self.assertAlmostEqual(step(69) / step(64), 2 ** (1 / 12), delta=0.00002)

    def test_moving_a_and_lost_first_b(self):
        waves = generate_cube.cube()
        stream, engine = model.Stream(), model.Engine()
        stream.reset(1)
        p = dict(model.DEFAULTS, LINK=3, BX=100, MIX=127)
        expected = [v << 8 for v in model.morph_samples(waves, (100, 0, 0, 7), 0, 256)]
        for b in range(160):
            p["X"] = b % 128
            r = model.record(model.controls(p), stream, waves, False)
            if b == 31:
                self.assertEqual(r[16] & 7, 6)
                continue
            engine.block(r)
            if engine.valid[1]:
                break
        self.assertTrue(engine.valid[1])
        self.assertEqual(engine.buf[1][engine.front[1]], expected)

    def test_voice_isolation(self):
        a, b = model.Stream(), model.Stream()
        a.reset(1)
        b.reset(2)
        ctl = model.controls(dict(model.DEFAULTS, LINK=3, BX=127))
        for target in (1, 2):
            for i in range(16):
                self.assertEqual(a.chunk(ctl)[:3], (target, i, i == 15))
        self.assertEqual(a.chunk(ctl)[:3], (0, 0, 0))
        self.assertEqual(b.chunk(ctl)[:3], (1, 0, False))
        a.reset(3)
        self.assertEqual(a.chunk(ctl)[:3], (1, 0, False))
        self.assertEqual(b.chunk(ctl)[:3], (1, 1, False))


if __name__ == "__main__":
    unittest.main()
