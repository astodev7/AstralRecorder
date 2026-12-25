import tempfile, time, unittest
from pathlib import Path
from astral.core import *

class T(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory(); self.s = Storage(self.tmp.name); self.out = []
        self.e = Engine(self.s.config(), lambda ev: self.out.append((time.monotonic(), ev))); self.e.cfg["countdown"] = False
    def tearDown(self): self.e.stop(); self.tmp.cleanup()
    def key(self, down, t=0.0, i="vk65"): return {"k": "key", "id": i, "vk": 65, "c": "a", "down": down, "t": t}
    def done(self): self.e.thread.join(5); self.assertFalse(self.e.thread.is_alive())

    def test_record_types_time_pause(self):
        now = [0.0]; e = Engine(self.s.config(), None, lambda: now[0]); e.cfg["countdown"] = False
        self.assertTrue(e.record()); self.assertFalse(e.record()); self.assertFalse(e.play([self.key(True)]))
        for t, ev in [(1, {"k": "move", "x": 0, "y": 0}), (2, {"k": "click", "x": 0, "y": 0, "b": "left", "down": True}),
                      (3, {"k": "scroll", "x": 0, "y": 0, "dx": 0, "dy": -1}), (4, self.key(True))]:
            now[0] = t; e.feed(ev)
        e.pause(); now[0] = 10; e.feed(self.key(True)); e.pause(); now[0] = 11
        e.feed({"k": "move", "x": 50, "y": 0}); e.feed({"k": "move", "x": 51, "y": 0})
        e.feed(self.key(True, i="f6")); e.stop()
        self.assertEqual([x["t"] for x in e.events], [1, 2, 3, 4, 4, 4, 5])
        self.assertEqual(sum(x.get("down") is False for x in e.events), 2)

    def test_interval_and_speed(self):
        for speed in (1.0, 2.0):
            self.out.clear(); self.e.cfg["speed"] = speed
            self.e.play([self.key(True, 0), self.key(False, 0.4)]); self.done()
            self.assertAlmostEqual(self.out[1][0] - self.out[0][0], 0.4 / speed, delta=0.05)

    def test_reps_and_gap(self):
        self.e.cfg.update(reps=3, gap=0.2); self.e.play([self.key(True), self.key(False)]); self.done()
        self.assertEqual(len(self.out), 6)
        self.assertAlmostEqual(self.out[2][0] - self.out[1][0], 0.2, delta=0.05)

    def test_infinite_until_stop(self):
        self.e.cfg["reps"] = 0; self.e.play([self.key(True), self.key(False)]); time.sleep(0.3)
        self.assertEqual(self.e.state, PLAY); self.assertGreater(self.e.rep, 5); self.e.stop(); self.done()

    def test_pause_resume_and_abort_releases(self):
        self.e.play([self.key(True, 0), self.key(False, 0.3)]); time.sleep(0.05); self.e.pause()
        time.sleep(0.4); self.assertEqual([x["down"] for _, x in self.out], [True, False])
        self.e.pause(); time.sleep(0.05); self.assertTrue(self.out[-1][1]["down"])
        self.e.hotkey("esc", True); self.done()
        self.assertFalse(self.out[-1][1]["down"]); self.assertEqual(self.e.state, STOPPED)

    def test_hotkeys(self):
        self.e.hotkey("f6", True); self.assertEqual(self.e.state, REC)
        self.e.hotkey("f7", True); self.assertEqual(self.e.state, REC_PAUSED)
        self.e.hotkey("f8", True); self.assertEqual(self.e.state, STOPPED)
        self.e.cfg["keys"]["record"]["on"] = False; self.e.hot_down.clear()
        self.e.hotkey("f6", True); self.assertEqual(self.e.state, STOPPED)
        self.assertTrue(self.e.record())  # botão independe do atalho
        self.assertEqual(self.e.assign("play", "f8"), "stop")

    def test_storage_config_corruption_and_large(self):
        ev = [{"k": "move", "x": i, "y": i, "t": i / 100} for i in range(180000)]
        self.s.save("longa", ev); (self.s.dir / "ruim.json").write_text("{quebrado")
        self.assertEqual([len(m["events"]) for m in self.s.list()], [180000])
        c = self.s.config(); c["reps"] = 0; self.s.save_config(c); self.assertEqual(self.s.config()["reps"], 0)

    def test_recovery(self):
        ev = [self.key(True)]; self.s.journal(ev, 0); ev.append({"k": "move", "x": 1, "y": 1, "t": 1})
        self.s.journal(ev, 1)
        with open(self.s.root / "recovery.jsonl", "a") as f: f.write('{"k":')
        m = self.s.recover(); self.assertEqual(len(m["events"]), 3); self.assertFalse(m["events"][-1]["down"])
        self.assertIsNone(self.s.recover())

    def test_migration(self):
        base = Path(self.tmp.name); old = Storage(base / "NovaMacro")
        old.save("antiga", [self.key(True)]); cfg = old.config(); cfg["reps"] = 7; old.save_config(cfg)
        self.assertTrue(migrate(old.root, base / "AstralRecorder"))
        new = Storage(base / "AstralRecorder")
        self.assertEqual((new.list()[0]["name"], new.config()["reps"], len(old.list())), ("antiga", 7, 1))
        new.delete(new.list()[0]); self.assertFalse(migrate(old.root, new.root)); self.assertEqual(new.list(), [])

    def test_countdown_macro_key_and_import(self):
        now = [0.0]; e = Engine(self.s.config(), lambda ev: None, lambda: now[0])
        e.hotkey("f6", True); e.poll(); self.assertEqual(e.state, IDLE)
        now[0] = 3.1; e.poll(); self.assertEqual(e.state, REC); e.stop()
        e.start("record"); e.hotkey("esc", True); now[0] = 9; e.poll(); self.assertEqual(e.state, STOPPED)
        e.cfg["countdown"] = False; e.macro_keys = {"f10": ("x", [self.key(True)])}
        self.assertEqual(e.assign("play", "f10"), "macro")
        e.hotkey("f10", True); self.assertEqual(e.play_id, "x"); e.thread.join(2)
        self.assertIsNone(macro_key_error(e.cfg, [], "x", "f11"))
        for bad in ("vk65", "f9"): self.assertTrue(macro_key_error(e.cfg, [], "x", bad))
        m = self.s.save("a", [self.key(True)], hotkey="f10"); path = Path(self.tmp.name) / "a.astral"
        self.s.export(m, path); n = self.s.import_file(path)
        self.assertEqual((n["events"], n.get("hotkey")), (m["events"], None)); self.assertNotEqual(n["id"], m["id"])
        path.write_text('{"version":1,"name":"x","events":[{"k":"exec","t":0}]}')
        with self.assertRaises(ValueError): self.s.import_file(path)

unittest.main(verbosity=2)
