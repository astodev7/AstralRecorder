"""Motor sem dependências: armazenamento, estados, gravação, reprodução e hotkeys."""
import json, os, shutil, threading, time, uuid
from pathlib import Path

IDLE, REC, REC_PAUSED, PLAY, PLAY_PAUSED, STOPPED = (
    "AGUARDANDO", "GRAVANDO", "GRAVAÇÃO PAUSADA", "REPRODUZINDO", "REPRODUÇÃO PAUSADA", "FINALIZADO")
DEFAULT_KEYS = {a: {"key": k, "on": True} for a, k in
                [("record", "f6"), ("pause", "f7"), ("stop", "f8"), ("play", "f9"), ("abort", "esc")]}
DEFAULTS = {"speed": 1.0, "reps": 1, "gap": 0.0, "reduce": True, "min_px": 2, "min_ms": 8,
            "countdown": True, "minimize": True, "mini": True,
            "theme": "dark", "seconds": 3, "notify": True, "on_top": False}

def write_json(path, data):
    tmp = path.with_suffix(".tmp")
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, separators=(",", ":"))
        f.flush(); os.fsync(f.fileno())
    os.replace(tmp, path)  # troca atômica: nunca deixa JSON pela metade

def migrate(old, new):
    """Copia os dados da NovaMacro uma única vez; a pasta antiga fica intacta."""
    old, new = Path(old), Path(new)
    if not old.is_dir() or (new / "macros").exists(): return False
    tmp = new.with_name(new.name + ".migrando")
    shutil.rmtree(tmp, ignore_errors=True)
    shutil.copytree(old, tmp, ignore=shutil.ignore_patterns("*.lock", "*.tmp"))
    (tmp / "macros").mkdir(exist_ok=True)
    new.mkdir(parents=True, exist_ok=True)
    for item in sorted(tmp.iterdir(), key=lambda p: p.name == "macros"): os.replace(item, new / item.name)
    tmp.rmdir()
    return True

class Storage:
    def __init__(self, root):
        self.root = Path(root); self.dir = self.root / "macros"
        self.dir.mkdir(parents=True, exist_ok=True)

    def config(self):
        cfg = dict(DEFAULTS, keys={a: dict(v) for a, v in DEFAULT_KEYS.items()})
        try:
            saved = json.loads((self.root / "config.json").read_text("utf-8"))
            for a, v in saved.pop("keys", {}).items():
                if a in cfg["keys"]: cfg["keys"][a].update(v)
            cfg.update(saved)
            cfg["reps"] = max(0, int(cfg["reps"]))
        except (OSError, ValueError, AttributeError, TypeError): pass
        return cfg

    def save_config(self, cfg): write_json(self.root / "config.json", cfg)

    def save(self, name, events, mid=None, created=None, hotkey=None):
        m = {"version": 1, "id": mid or uuid.uuid4().hex, "name": name,
             "created": created or time.strftime("%Y-%m-%d %H:%M"), "events": events}
        if hotkey: m["hotkey"] = hotkey
        write_json(self.dir / (m["id"] + ".json"), m)
        return m

    def journal(self, events, start):
        """Acrescenta só os eventos novos; custo não cresce com a gravação."""
        with open(self.root / "recovery.jsonl", "a" if start else "w", encoding="utf-8") as f:
            f.writelines(json.dumps(e) + "\n" for e in events[start:])

    def clear_journal(self): (self.root / "recovery.jsonl").unlink(missing_ok=True)

    def recover(self):
        events, down = [], {}
        try:
            for line in (self.root / "recovery.jsonl").read_text("utf-8").splitlines():
                e = json.loads(line); events.append(e)
                if e["k"] in ("key", "click"):
                    ident = (e["k"], e.get("id") or e.get("b"))
                    if e["down"]: down[ident] = e
                    else: down.pop(ident, None)
        except (OSError, ValueError, KeyError): pass  # última linha pode estar cortada
        if not events: return None
        events += [dict(e, down=False, t=events[-1]["t"]) for e in down.values()]
        m = self.save("Recuperada " + time.strftime("%d-%m %H-%M-%S"), events)
        self.clear_journal()
        return m

    def export(self, macro, path):
        write_json(Path(path), {k: v for k, v in macro.items() if k not in ("id", "hotkey")})

    def import_file(self, path):
        """Arquivo de fora: valida cada campo antes de aceitar."""
        try:
            m = json.loads(Path(path).read_text("utf-8")); last = 0
            assert m["version"] == 1 and isinstance(m["name"], str)
            for e in m["events"]:
                assert last <= e["t"] < 1e7; last = e["t"]; k = e["k"]
                if k == "key":
                    assert type(e["down"]) is bool and isinstance(e["id"], str)
                    assert isinstance(e.get("n"), str) or type(e.get("vk")) is int or isinstance(e.get("c"), str)
                else:
                    assert k in ("move", "click", "scroll") and type(e["x"]) is int and type(e["y"]) is int
                    if k == "click": assert e["b"] in ("left", "right", "middle") and type(e["down"]) is bool
                    if k == "scroll": assert type(e["dx"]) is int and type(e["dy"]) is int
        except Exception: raise ValueError("Este arquivo não é uma macro válida.")
        return self.save(m["name"][:100], m["events"])

    def list(self):
        out = []
        for p in self.dir.glob("*.json"):
            try:
                m = json.loads(p.read_text("utf-8"))
                assert m["version"] == 1 and m["id"] == p.stem
                m["name"], m["created"], m["events"]
                out.append(m)
            except Exception: continue  # arquivo inválido é ignorado, não apagado
        return sorted(out, key=lambda m: m["created"], reverse=True)

    def delete(self, m): (self.dir / (m["id"] + ".json")).unlink(missing_ok=True)

class Engine:
    def __init__(self, cfg, output, clock=time.monotonic):
        self.cfg, self.output, self.clock = cfg, output, clock
        self.lock = threading.RLock()
        self.state, self.events, self.error = IDLE, [], ""
        self.down, self.held = {}, {}      # pressionados na gravação / reprodução
        self.rep, self.position, self.dirty = 0, 0.0, False
        self.stop_flag, self.thread, self.capture = threading.Event(), None, None
        self.hot_down = set()
        self.pending, self.macro_keys, self.play_id = None, {}, None
        self.ignore = lambda ev: False
        self.total, self.length, self.waiting, self.completed = 1, 0.0, False, False

    def idle(self): return self.state in (IDLE, STOPPED)

    # ---------- contagem regressiva ----------
    def start(self, kind, events=None, mid=None):
        """Entrada única de botões e atalhos para gravar ou reproduzir."""
        with self.lock:
            if self.pending or not self.idle() or (kind == "play" and not events): return False
            self.pending = (kind, list(events or []), mid, self.clock() + (self.cfg["seconds"] if self.cfg["countdown"] else 0))
            self.error = ""
            if not self.cfg["countdown"]: self.poll()
            return True

    def poll(self):
        with self.lock:
            if not self.pending or self.clock() < self.pending[3]: return
            kind, events, mid, _ = self.pending; self.pending = None
            if kind == "record": self.record()
            else: self.play_id = mid; self.play(events)

    # ---------- gravação ----------
    def record(self):
        with self.lock:
            if not self.idle() or (self.thread and self.thread.is_alive()): return False
            self.events, self.down, self.error = [], {}, ""
            self.t0, self.offset, self.state = self.clock(), 0.0, REC
            return True

    def elapsed(self):
        if self.state == REC: return self.clock() - self.t0 - self.offset
        if self.state == REC_PAUSED: return self.paused_at - self.t0 - self.offset
        return self.position

    def feed(self, ev):
        """ev: {'k': 'move'|'click'|'scroll'|'key', ...}"""
        with self.lock:
            if self.state != REC: return
            k = ev["k"]
            if k == "key" and ev["id"] in self.active_keys(): return
            if k in ("click", "scroll") and self.ignore(ev): return
            t = round(self.clock() - self.t0 - self.offset, 4)
            if k == "move" and self.events and self.events[-1]["k"] == "move":
                last = self.events[-1]
                dist = max(abs(ev["x"] - last["x"]), abs(ev["y"] - last["y"]))
                if dist == 0: return
                if self.cfg["reduce"] and (dist < self.cfg["min_px"] or
                                           (t - last["t"]) * 1000 < self.cfg["min_ms"]): return
            if k in ("key", "click"):
                ident = (k, ev.get("id") or ev.get("b"))
                if ev["down"]: self.down[ident] = ev
                elif self.down.pop(ident, None) is None: return  # soltura órfã
            self.events.append(dict(ev, t=t))

    def _close_presses(self):
        t = round(self.elapsed(), 4)
        self.events += [dict(e, down=False, t=t) for e in self.down.values()]
        self.down = {}

    # ---------- reprodução ----------
    def play(self, events):
        with self.lock:
            if not self.idle() or not events or (self.thread and self.thread.is_alive()): return False
            self.stop_flag.clear()
            self.total, self.completed, self.waiting = max(0, int(self.cfg["reps"])), False, False
            self.speed = self.cfg["speed"]; self.length = events[-1]["t"] / self.speed
            self.state, self.rep, self.position, self.error = PLAY, 1, 0.0, ""
            self.thread = threading.Thread(target=self._run, args=(list(events),), daemon=True)
            self.thread.start()
            return True

    def _release(self):
        for ev in list(self.held.values()):
            try: self.output(dict(ev, down=False))
            except Exception as e: self.error = str(e)

    def _wait(self, target):
        while not self.stop_flag.is_set():
            if self.state == PLAY_PAUSED:
                began = self.clock()
                while self.state == PLAY_PAUSED and not self.stop_flag.is_set():
                    self.stop_flag.wait(0.01)
                self.offset += self.clock() - began
                with self.lock:
                    if not self.stop_flag.is_set():
                        for ev in self.held.values(): self.output(ev)  # retoma arrasto/modificador
                continue
            now = self.clock() - self.start - self.offset
            self.position = max(0.0, min(now, target))
            if now >= target: return True
            self.stop_flag.wait(min(target - now, 0.01))
        return False

    def _run(self, events):
        try:
            total = self.total  # 0 = infinito
            while True:
                self.start, self.offset, self.position, self.waiting = self.clock(), 0.0, 0.0, False
                for ev in events:
                    while True:
                        if not self._wait(ev["t"] / self.speed): return
                        with self.lock:
                            if self.stop_flag.is_set(): return
                            if self.state == PLAY_PAUSED: continue  # pausou no último instante
                            self.output(ev)
                            if ev["k"] in ("key", "click"):
                                ident = (ev["k"], ev.get("id") or ev.get("b"))
                                if ev["down"]: self.held[ident] = ev
                                else: self.held.pop(ident, None)
                        break
                with self.lock: self._release(); self.held.clear()
                if total and self.rep >= total: self.completed = True; return
                # intervalo entre repetições (mínimo evita laço sem pausa)
                self.start, self.offset, self.waiting = self.clock(), 0.0, True
                if not self._wait(max(self.cfg["gap"], 0.01)): return
                self.rep += 1
        except Exception as e:
            self.error = f"Falha na reprodução: {e}"
        finally:
            with self.lock:
                self._release(); self.held.clear()
                self.state = STOPPED

    # ---------- controles ----------
    def pause(self):
        with self.lock:
            if self.state == REC:
                self._close_presses(); self.paused_at = self.clock(); self.state = REC_PAUSED
            elif self.state == REC_PAUSED:
                self.offset += self.clock() - self.paused_at; self.state = REC
            elif self.state == PLAY:
                self.state = PLAY_PAUSED; self._release()
            elif self.state == PLAY_PAUSED:
                self.state = PLAY

    def stop(self):
        with self.lock:
            self.pending = None
            if self.state in (REC, REC_PAUSED):
                self._close_presses(); self.position = self.elapsed()
                self.state, self.dirty = STOPPED, True
            elif self.state in (PLAY, PLAY_PAUSED):
                self.stop_flag.set(); self._release(); self.held.clear()
                self.state = STOPPED

    # ---------- hotkeys ----------
    def active_keys(self):
        return {v["key"] for a, v in self.cfg["keys"].items() if v["on"] and a != "abort"} | set(self.macro_keys)

    def assign(self, action, key):
        for a, v in self.cfg["keys"].items():
            if a != action and v["key"] == key: return a  # conflito
        if key in self.macro_keys: return "macro"
        self.cfg["keys"][action]["key"] = key

    def hotkey(self, key, down, selected=lambda: []):
        if not down: self.hot_down.discard(key); return
        if key in self.hot_down: return  # repetição automática
        self.hot_down.add(key)
        if self.capture:
            cb, self.capture = self.capture, None; cb(key); return
        for a, v in self.cfg["keys"].items():
            if v["on"] and v["key"] == key:
                if a == "record": self.start("record")
                elif a == "pause": self.pause()
                elif a == "play": self.start("play", selected())
                elif a == "stop" or self.pending or self.state in (PLAY, PLAY_PAUSED): self.stop()
                return
        if key in self.macro_keys:
            mid, events = self.macro_keys[key]; self.start("play", events, mid)

FKEYS = {f"f{i}" for i in range(1, 25)}
def macro_key_error(cfg, macros, mid, key):
    """None se a tecla pode ser atalho desta macro."""
    if key not in FKEYS: return "Use uma tecla de F1 a F24, para não disparar enquanto você digita."
    if any(v["key"] == key for v in cfg["keys"].values()): return "Essa tecla já é um atalho do aplicativo."
    if any(m.get("hotkey") == key and m["id"] != mid for m in macros): return "Essa tecla já é de outra macro."
