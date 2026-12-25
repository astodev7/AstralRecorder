"""Captura e injeção reais via pynput."""
import ctypes, os, sys
from pynput import keyboard, mouse

mc, kc = mouse.Controller(), keyboard.Controller()

def key_info(key):
    if isinstance(key, keyboard.Key): return {"id": key.name, "n": key.name}
    return {"id": f"vk{key.vk}" if key.vk is not None else str(key.char), "vk": key.vk, "c": key.char}

def output(ev):
    k = ev["k"]
    if k == "key":
        if "n" in ev: key = keyboard.Key[ev["n"]]
        elif ev["vk"] is not None: key = keyboard.KeyCode.from_vk(ev["vk"])
        else: key = keyboard.KeyCode.from_char(ev["c"])
        (kc.press if ev["down"] else kc.release)(key)
        return
    mc.position = (ev["x"], ev["y"])
    if k == "click": (mc.press if ev["down"] else mc.release)(mouse.Button[ev["b"]])
    elif k == "scroll": mc.scroll(ev["dx"], ev["dy"])

def own_window(ev):
    """True se o clique caiu numa janela do próprio Astral Recorder."""
    if sys.platform != "win32": return False
    from ctypes import wintypes
    u = ctypes.windll.user32
    u.WindowFromPoint.argtypes = [wintypes.POINT]; u.WindowFromPoint.restype = wintypes.HWND
    u.GetWindowThreadProcessId.argtypes = [wintypes.HWND, ctypes.POINTER(wintypes.DWORD)]
    pid = wintypes.DWORD()
    u.GetWindowThreadProcessId(u.WindowFromPoint(wintypes.POINT(ev["x"], ev["y"])), ctypes.byref(pid))
    return pid.value == os.getpid()

def listen(engine, selected):
    engine.ignore = own_window
    if sys.platform == "win32": ctypes.windll.winmm.timeBeginPeriod(1)  # temporização fina
    def key(k, down, injected=False):
        info = key_info(k)
        engine.feed(dict(info, k="key", down=down))
        if not injected: engine.hotkey(info["id"], down, selected)  # macro não aciona atalhos
    def click(x, y, b, down, injected=False):
        if b.name in ("left", "right", "middle"):
            engine.feed({"k": "click", "x": x, "y": y, "b": b.name, "down": down})
    ls = [keyboard.Listener(on_press=lambda k, i=False: key(k, True, i),
                            on_release=lambda k, i=False: key(k, False, i)),
          mouse.Listener(on_move=lambda x, y, i=False: engine.feed({"k": "move", "x": x, "y": y}),
                         on_click=click,
                         on_scroll=lambda x, y, dx, dy, i=False:
                             engine.feed({"k": "scroll", "x": x, "y": y, "dx": dx, "dy": dy}))]
    for l in ls: l.start()
    return ls
