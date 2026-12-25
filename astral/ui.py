import re, time
from PySide6.QtCore import QPropertyAnimation, QVariantAnimation
from PySide6.QtGui import QPainter, QColor, QIntValidator, QPixmap, QPolygon, QIcon
from PySide6.QtCore import Qt, QTimer, QAbstractTableModel, QPoint, QUrl
from PySide6.QtGui import QDesktopServices
from PySide6.QtWidgets import *
from .core import *
from . import APP, SHOWN, AUTHOR, TWITTER, DISCORD

LIGHT = {"#09080F": "#F6F4FB", "#15121F": "#FFFFFF", "#251B38": "#E9E3F7", "#362852": "#CFC3EC",
         "#D8D4E2": "#1F1930", "#5c626d": "#9A93AD", "#B69AFF": "#6B3FC0"}
HELP = """1. Clique em <b>Gravar</b> e faça as ações. Clique em <b>Parar e salvar</b> quando terminar.
2. Escolha a macro na <b>Biblioteca</b>, ajuste repetições e velocidade e clique em <b>Reproduzir</b>.
3. Repetições em <b>0</b> repetem sem parar. A tecla de interromper (ESC) para na hora.
4. Em <b>Hotkeys</b> você troca os atalhos; na Biblioteca dá para definir um atalho por macro.
5. A <b>Timeline</b> permite apagar eventos e mudar os intervalos.
Dica: não mude a resolução nem a posição das janelas entre gravar e reproduzir."""

def theme(name):
    if name != "light": return STYLE
    css = STYLE.replace("background:#251B38;color:#fff", "background:#E9E3F7;color:#1F1930")
    return re.sub("|".join(LIGHT), lambda m: LIGHT[m.group()], css)

def icon(shape, color="#8957E5"):
    """Ícones de transporte desenhados: iguais em qualquer fonte ou Windows."""
    pm = QPixmap(32, 32); pm.fill(Qt.transparent); p = QPainter(pm)
    p.setRenderHint(QPainter.Antialiasing); p.setPen(Qt.NoPen); p.setBrush(QColor(color))
    if shape == "rec": p.drawEllipse(7, 7, 18, 18)
    elif shape == "play": p.drawPolygon(QPolygon([QPoint(9, 6), QPoint(26, 16), QPoint(9, 26)]))
    elif shape == "pause": p.drawRect(8, 7, 6, 18); p.drawRect(18, 7, 6, 18)
    elif shape == "chat":  # símbolos genéricos para os contatos
        p.drawRoundedRect(4, 6, 24, 17, 6, 6); p.drawPolygon(QPolygon([QPoint(9, 21), QPoint(9, 29), QPoint(17, 22)]))
    elif shape == "at":
        f = p.font(); f.setPixelSize(28); f.setBold(True); p.setFont(f); p.setPen(QColor(color))
        p.drawText(pm.rect(), Qt.AlignCenter, "@")
    else: p.drawRoundedRect(8, 8, 16, 16, 3, 3)
    p.end(); return QIcon(pm)

STYLE = """
QWidget{background:#09080F;color:#D8D4E2;font-family:'Segoe UI';font-size:14px}
QListWidget,QTableView,QLineEdit,QComboBox{background:#15121F;border:1px solid #251B38;border-radius:6px;padding:5px}
QListWidget::item{padding:10px;border-radius:6px}
QListWidget::item:selected,QTableView::item:selected{background:#251B38;color:#fff}
QLineEdit:focus,QComboBox:focus{border-color:#8957E5}
QCheckBox::indicator{width:14px;height:14px;border:1px solid #B69AFF;border-radius:4px}
QCheckBox::indicator:checked{background:#8957E5}
QHeaderView::section{background:#251B38;border:0;padding:6px}
QPushButton[danger="true"]{color:#EF5B69}
QPushButton{background:#251B38;border:1px solid #362852;border-radius:8px;padding:9px 16px}
QPushButton:hover{border-color:#B69AFF}
QPushButton:disabled{color:#5c626d;border-color:#251B38}
QPushButton[on="true"]{background:#8957E5;border-color:#B69AFF;color:#fff}
QLabel#timer{font-size:64px;font-weight:300;color:#B69AFF}
QLabel#title{font-size:22px;font-weight:600}
QLabel{background:transparent}
QFrame#card{background:#15121F;border:1px solid #251B38;border-radius:12px}
QPushButton#brand{background:transparent;border:0;font-size:16px;font-weight:600;text-align:left}
QPushButton#brand:hover{color:#B69AFF}
QPushButton{min-height:20px}
QPushButton:pressed{background:#6b3fc0}
QProgressBar{background:#15121F;border:0;border-radius:4px;max-height:8px}
QProgressBar::chunk{background:#8957E5;border-radius:4px}
QLabel#toast{background:#15121F;border:1px solid #8957E5;border-radius:8px;padding:10px 16px}
"""
NAMES = {"record": "Iniciar gravação", "pause": "Pausar/continuar", "stop": "Parar gravação ou reprodução",
         "play": "Iniciar reprodução", "abort": "Interromper reprodução"}
KINDS = {"move": "Movimento", "click": "Clique", "scroll": "Rolagem", "key": "Tecla"}

def fmt(s): return f"{int(s//60):02d}:{s%60:05.2f}"

class Button(QPushButton):
    """Brilho suave no hover."""
    def __init__(self, text):
        super().__init__(text); self.glow = 0
        self.anim = QVariantAnimation(self, duration=140); self.anim.valueChanged.connect(self.shine)
    def shine(self, v): self.glow = v; self.update()
    def fade(self, to):
        self.anim.stop(); self.anim.setStartValue(self.glow); self.anim.setEndValue(to); self.anim.start()
    def enterEvent(self, e): self.fade(28); super().enterEvent(e)
    def leaveEvent(self, e): self.fade(0); super().leaveEvent(e)
    def paintEvent(self, e):
        super().paintEvent(e)
        if self.glow and self.isEnabled():
            p = QPainter(self); p.setRenderHint(QPainter.Antialiasing); p.setPen(Qt.NoPen)
            p.setBrush(QColor(182, 154, 255, self.glow)); p.drawRoundedRect(self.rect(), 8, 8)

def button(text, fn):
    b = Button(text); b.clicked.connect(lambda *_: fn()); return b

def row(*widgets):
    h = QHBoxLayout()
    for w in widgets: h.addWidget(w)
    return h

class Model(QAbstractTableModel):
    """Só desenha as linhas visíveis, mesmo com centenas de milhares de eventos."""
    HEAD = ["Ação", "Tempo (s)", "X", "Y", "Botão/tecla", "Intervalo (s)"]
    def __init__(self, changed): super().__init__(); self.ev, self.changed = [], changed
    def load(self, ev): self.beginResetModel(); self.ev = ev; self.endResetModel()
    def rowCount(self, *_): return len(self.ev)
    def columnCount(self, *_): return 6
    def headerData(self, i, o, role=Qt.DisplayRole):
        if role == Qt.DisplayRole: return self.HEAD[i] if o == Qt.Horizontal else i + 1
    def gap(self, r): return self.ev[r]["t"] - (self.ev[r-1]["t"] if r else 0)
    def data(self, ix, role=Qt.DisplayRole):
        if role not in (Qt.DisplayRole, Qt.EditRole, Qt.ToolTipRole): return
        r, c = ix.row(), ix.column(); e = self.ev[r]
        if role == Qt.ToolTipRole: return str(e)
        what = e.get("b") or e.get("n") or e.get("c") or e.get("id", "")
        if e["k"] == "scroll": what = f"dx {e['dx']}, dy {e['dy']}"
        if "down" in e: what += " ↓" if e["down"] else " ↑"
        return [KINDS[e["k"]], f"{e['t']:.4f}", e.get("x", ""), e.get("y", ""), what, f"{self.gap(r):.4f}"][c]
    def flags(self, ix):
        f = Qt.ItemIsEnabled | Qt.ItemIsSelectable
        return f | Qt.ItemIsEditable if ix.column() == 5 else f
    def setData(self, ix, value, role=Qt.EditRole):
        try: new = float(str(value).replace(",", "."))
        except ValueError: return False
        if not 0 <= new < 86400: return False
        delta = new - self.gap(ix.row())
        for e in self.ev[ix.row():]: e["t"] = round(e["t"] + delta, 4)
        self.layoutChanged.emit(); self.changed(); return True

class Mini(QWidget):
    """Controle flutuante; não rouba o foco da janela onde a macro atua."""
    def __init__(self, main):
        super().__init__(None, Qt.Tool | Qt.FramelessWindowHint | Qt.WindowStaysOnTopHint | Qt.WindowDoesNotAcceptFocus)
        self.setAttribute(Qt.WA_ShowWithoutActivating); self.setStyleSheet(STYLE); self.grip = None
        self.label = QLabel("00:00.00"); self.label.setMinimumWidth(150); self.label.setAlignment(Qt.AlignCenter)
        self.rec = button("Gravar", lambda: main.e.start("record")); self.rec.setIcon(icon("rec", "#EF5B69"))
        self.stop = button("Parar", main.e.stop); self.stop.setIcon(icon("stop", "#EF5B69"))
        self.setLayout(row(self.label, self.rec, self.stop, button("Abrir", lambda: (main.showNormal(), main.activateWindow()))))
        area = QApplication.primaryScreen().availableGeometry(); self.move(area.right() - 460, area.top() + 12)
    def mousePressEvent(self, ev): self.grip = ev.globalPosition().toPoint() - self.pos()
    def mouseMoveEvent(self, ev):
        if self.grip: self.move(ev.globalPosition().toPoint() - self.grip)

class Window(QMainWindow):
    def __init__(self, engine, store):
        super().__init__()
        self.e, self.store, self.macro, self.captured = engine, store, None, None
        self.setWindowTitle(f"{APP} {SHOWN}"); self.resize(940, 640)
        root = QWidget(); self.setCentralWidget(root); lay = QHBoxLayout(root)
        nav = QListWidget(); nav.setFixedWidth(170); stack = QStackedWidget()
        side = QVBoxLayout(); lay.setContentsMargins(16, 16, 16, 16); lay.setSpacing(16)
        brand = button(f"✦ {APP}", lambda: nav.setCurrentRow(0)); brand.setObjectName("brand")
        brand.setCursor(Qt.PointingHandCursor); brand.setToolTip("Ir para a tela de gravação")
        brand.setFixedWidth(170)
        side.addWidget(brand); side.addWidget(nav); lay.addLayout(side); lay.addWidget(stack, 1)
        for name, build in [("Gravação", self.dash), ("Biblioteca", self.library),
                            ("Timeline", self.timeline), ("Hotkeys", self.hotkeys),
                            ("Configurações", self.settings)]:
            scroll = name == "Configurações"
            page = QWidget(); box = QVBoxLayout(page); box.setSpacing(12); build(box); nav.addItem(name)
            if scroll:
                area = QScrollArea(); area.setWidgetResizable(True); area.setFrameShape(QFrame.NoFrame)
                area.setWidget(page); page = area
            stack.addWidget(page)
        def go(i):
            stack.setCurrentIndex(i); page = stack.widget(i)
            fx = QGraphicsOpacityEffect(page); page.setGraphicsEffect(fx)
            a = QPropertyAnimation(fx, b"opacity", self, duration=160); a.setStartValue(0.2); a.setEndValue(1.0)
            a.finished.connect(lambda: page.setGraphicsEffect(None)); a.start(QPropertyAnimation.DeleteWhenStopped)
            self.set_cfg("page", i)
        nav.currentRowChanged.connect(go); nav.setCurrentRow(self.e.cfg.get("page", 0))
        self.toast = QLabel(self); self.toast.setObjectName("toast"); self.toast.hide()
        self.toast.setAttribute(Qt.WA_TransparentForMouseEvents)
        self.hide_toast = QTimer(self, singleShot=True); self.hide_toast.timeout.connect(self.toast.hide)
        size = self.e.cfg.get("size")
        if size: self.resize(*size)
        self.last_state, self.saved_n, self.journal_of, self.saved_at = self.e.state, 0, None, 0.0
        self.played, self.last_tick = 0.0, time.monotonic()
        self.busy, self.auto_minimized, self.mini = False, False, Mini(self)
        self.apply_theme()
        if self.e.cfg["on_top"]: self.setWindowFlag(Qt.WindowStaysOnTopHint, True)
        recovered = self.store.recover()
        self.reload()
        last = recovered["id"] if recovered else self.e.cfg.get("last")
        self.select(next((m for m in self.macros if m["id"] == last), None)); self.refresh()
        if recovered: self.notify("Gravação interrompida recuperada")
        self.timer = QTimer(self); self.timer.timeout.connect(self.tick); self.timer.start(50)

    def label(self, box, text="", name=""):
        l = QLabel(text); l.setObjectName(name); l.setAlignment(Qt.AlignCenter); box.addWidget(l); return l

    def danger(self, b): b.setProperty("danger", True); return b

    def apply_theme(self):
        css = theme(self.e.cfg["theme"]); self.setStyleSheet(css)
        if hasattr(self, "mini"): self.mini.setStyleSheet(css)
    def stay_on_top(self, v):
        self.set_cfg("on_top", v); shown = self.isVisible(); self.setWindowFlag(Qt.WindowStaysOnTopHint, v)
        if shown: self.show()
    def copy_discord(self):
        QApplication.clipboard().setText(DISCORD); self.notify("Discord copiado", "#43C98B")

    def set_cfg(self, key, value): self.e.cfg[key] = value; self.store.save_config(self.e.cfg)

    def card(self, box):
        frame = QFrame(); frame.setObjectName("card"); inner = QVBoxLayout(frame)
        inner.setContentsMargins(20, 16, 20, 16); inner.setSpacing(12); box.addWidget(frame); return inner

    def dash(self, box):
        top = self.card(box)
        self.title = self.label(top, name="title"); self.status = self.label(top)
        self.clock = self.label(top, name="timer"); self.info = self.label(top)
        self.bar = QProgressBar(); self.bar.setTextVisible(False); top.addWidget(self.bar)
        self.rec = button("Gravar", lambda: self.e.start("record"))
        self.ply = button("Reproduzir", lambda: self.e.start("play", self.events(), self.macro and self.macro["id"]))
        self.pau = button("Pausar", self.e.pause); self.stp = button("Parar", self.e.stop)
        for b, shape, color in ((self.rec, "rec", "#EF5B69"), (self.ply, "play", "#8957E5"),
                                (self.pau, "pause", "#E8B85C"), (self.stp, "stop", "#EF5B69")):
            b.setIcon(icon(shape, color)); b.setMinimumHeight(58)
        box.addLayout(row(self.rec, self.ply, self.pau, self.stp))
        opts = self.card(box)
        speed = QComboBox()
        for v in (0.5, 0.75, 1.0, 1.25, 1.5, 2.0): speed.addItem(f"{v}x", v)
        speed.setCurrentIndex(max(speed.findData(self.e.cfg["speed"]), 0))
        speed.currentIndexChanged.connect(lambda _: self.set_cfg("speed", speed.currentData()))
        self.reps = QLineEdit(str(self.e.cfg["reps"])); self.reps.setFixedWidth(90)
        self.reps.setValidator(QIntValidator(0, 999999999, self.reps)); self.reps.setAlignment(Qt.AlignCenter)
        self.reps.textEdited.connect(lambda t: t.isdigit() and self.set_reps(int(t), False))
        self.reps.editingFinished.connect(lambda: self.set_reps(self.e.cfg["reps"]))
        self.reps.installEventFilter(self)
        minus = button("−", lambda: self.set_reps(self.e.cfg["reps"] - 1))
        plus = button("+", lambda: self.set_reps(self.e.cfg["reps"] + 1))
        minus.setFixedWidth(44); plus.setFixedWidth(44); self.infinite = QLabel()
        gap = QDoubleSpinBox(); gap.setRange(0, 86400); gap.setSuffix(" s")
        gap.setValue(self.e.cfg["gap"]); gap.valueChanged.connect(lambda v: self.set_cfg("gap", v))
        self.options = [speed, minus, self.reps, plus, gap]
        counter = row(QLabel("Repetições"), minus, self.reps, plus, self.infinite); counter.addStretch()
        opts.addLayout(counter); opts.addWidget(QLabel("0 = ∞ (repete sem parar)"))
        timing = row(QLabel("Velocidade"), speed, QLabel("Intervalo entre repetições"), gap); timing.addStretch()
        opts.addLayout(timing)
        box.addStretch(); self.shortcuts = self.label(box); self.set_reps(self.e.cfg["reps"])

    def hint(self, action):
        v = self.e.cfg["keys"][action]
        return f"  ({v['key'].upper()})" if v["on"] else ""

    def set_reps(self, n, write=True):
        n = max(0, min(n, 999999999))
        if write: self.reps.setText(str(n))
        self.infinite.setText("∞ INFINITO" if n == 0 else "vez" if n == 1 else "vezes")
        self.set_cfg("reps", n)
    def eventFilter(self, obj, ev):  # campo vazio volta ao valor em uso
        if obj is self.reps and ev.type() == ev.Type.FocusOut: self.set_reps(self.e.cfg["reps"])
        return super().eventFilter(obj, ev)
    def notify(self, text, color="#8957E5"):
        if not self.e.cfg["notify"] and text.startswith(("Gravação", "Reprodução")): return
        self.toast.setStyleSheet(f"border-color:{color}")
        self.toast.setText(text); self.toast.adjustSize()
        self.toast.move(self.width() - self.toast.width() - 20, 16); self.toast.show(); self.toast.raise_()
        self.hide_toast.start(2500)

    def library(self, box):
        self.search = QLineEdit(placeholderText="Pesquisar pelo nome")
        self.search.textChanged.connect(lambda _: self.refresh())
        self.list = QListWidget(); self.list.currentItemChanged.connect(self.pick)
        box.addWidget(self.search); box.addWidget(self.list)
        box.addLayout(row(button("Nova", self.new), button("Salvar", self.save),
                          button("Renomear", self.rename), button("Duplicar", self.duplicate),
                          self.danger(button("Excluir", self.delete))))
        box.addLayout(row(button("Importar", self.import_macro), button("Exportar", self.export_macro),
                          button("Definir atalho", self.macro_hotkey)))
        box.addWidget(QLabel("Clique numa macro para carregá-la. Gravações são salvas ao parar."))

    def timeline(self, box):
        self.model = Model(self.save); self.table = QTableView(); self.table.setModel(self.model)
        self.table.setSelectionBehavior(QAbstractItemView.SelectRows)
        self.table.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        box.addWidget(self.table); box.addWidget(self.danger(button("Excluir eventos selecionados", self.remove_events)))

    def hotkeys(self, box):
        self.hk = {}
        for a, name in NAMES.items():
            key = button("", lambda a=a: self.listen_key(a)); on = QCheckBox("Ativo"); led = QLabel()
            on.setChecked(self.e.cfg["keys"][a]["on"]); on.toggled.connect(lambda v, a=a: self.toggle(a, v))
            box.addLayout(row(QLabel(name), key, on, led)); self.hk[a] = (key, on, led)
        box.addWidget(button("Restaurar padrões", self.restore)); box.addStretch(); self.paint_keys()

    def settings(self, box):
        look = QComboBox(); look.addItem("Escuro", "dark"); look.addItem("Claro", "light")
        look.setCurrentIndex(max(look.findData(self.e.cfg["theme"]), 0))
        look.currentIndexChanged.connect(lambda _: (self.set_cfg("theme", look.currentData()), self.apply_theme()))
        seconds = QSpinBox(); seconds.setRange(1, 10); seconds.setSuffix(" s"); seconds.setValue(self.e.cfg["seconds"])
        seconds.valueChanged.connect(lambda v: self.set_cfg("seconds", v))
        line = row(QLabel("Tema"), look, QLabel("Duração da contagem"), seconds); line.addStretch(); box.addLayout(line)
        top = QCheckBox("Manter a janela sempre visível"); top.setChecked(self.e.cfg["on_top"])
        top.toggled.connect(self.stay_on_top); box.addWidget(top)
        note = QCheckBox("Mostrar avisos de gravação e reprodução"); note.setChecked(self.e.cfg["notify"])
        note.toggled.connect(lambda v: self.set_cfg("notify", v)); box.addWidget(note)
        c = QCheckBox("Reduzir movimentos redundantes do mouse"); c.setChecked(self.e.cfg["reduce"])
        c.toggled.connect(lambda v: self.set_cfg("reduce", v)); box.addWidget(c)
        for key, text in [("min_px", "Movimento mínimo (px)"), ("min_ms", "Intervalo mínimo entre movimentos (ms)")]:
            s = QSpinBox(); s.setRange(0, 100); s.setValue(self.e.cfg[key])
            s.valueChanged.connect(lambda v, k=key: self.set_cfg(k, v)); box.addLayout(row(QLabel(text), s))
        for key, text in [("countdown", "Contagem regressiva antes de gravar ou reproduzir"),
                          ("minimize", "Minimizar ao gravar ou reproduzir"),
                          ("mini", "Mostrar o mini controle flutuante")]:
            c = QCheckBox(text); c.setChecked(self.e.cfg[key])
            c.toggled.connect(lambda v, k=key: self.set_cfg(k, v)); box.addWidget(c)
        path = QLineEdit(str(self.store.root)); path.setReadOnly(True)
        box.addWidget(QLabel("Pasta dos dados")); box.addWidget(path)
        box.addWidget(button("Abrir pasta dos dados", lambda: QDesktopServices.openUrl(QUrl.fromLocalFile(str(self.store.root)))))
        guide = self.card(box); self.label(guide, "Como usar", "title")
        text = QLabel(HELP.replace("\n", "<br>")); text.setWordWrap(True); guide.addWidget(text)
        about = self.card(box)
        self.label(about, f"✦ {APP}", "title"); self.label(about, f"Versão {SHOWN[1:]}")
        self.label(about, f"Feito por {AUTHOR}")
        x = button("@asstodev no X (Twitter)", lambda: QDesktopServices.openUrl(QUrl(TWITTER)))
        x.setIcon(icon("at")); x.setCursor(Qt.PointingHandCursor); x.setToolTip(TWITTER)
        chat = button(f"Discord: {DISCORD}  (copiar)", self.copy_discord); chat.setIcon(icon("chat"))
        about.addWidget(x); about.addWidget(chat)
        self.label(about, "Me chame no Discord para dúvidas, recomendações, sugestões ou relatar erros.")
        box.addStretch()

    # hotkeys
    def paint_keys(self):
        for a, (key, on, led) in self.hk.items():
            v = self.e.cfg["keys"][a]; key.setText(v["key"].upper())
            led.setText("● ativo" if v["on"] else "○ inativo")
            led.setStyleSheet("color:#43C98B" if v["on"] else "color:#8a8599")
        abort = self.e.cfg["keys"]["abort"]
        self.shortcuts.setText(f"{abort['key'].upper()} interrompe a reprodução na hora" if abort["on"] else "")
    def toggle(self, a, v): self.e.cfg["keys"][a]["on"] = v; self.store.save_config(self.e.cfg); self.paint_keys()
    def listen_key(self, a):
        self.hk[a][0].setText("Pressione uma tecla…")
        self.e.capture = lambda k: setattr(self, "captured", (a, k))  # thread do listener
    def restore(self):
        self.e.cfg["keys"] = {a: dict(v) for a, v in DEFAULT_KEYS.items()}
        for a, (_, on, _) in self.hk.items(): on.setChecked(True)
        self.store.save_config(self.e.cfg); self.paint_keys()

    # biblioteca
    def events(self): return self.macro["events"] if self.macro else []
    def reload(self):
        self.macros = self.store.list()  # lê o disco só quando muda
        self.e.macro_keys = {m["hotkey"]: (m["id"], m["events"]) for m in self.macros if m.get("hotkey")}
    def refresh(self):
        keep = self.macro["id"] if self.macro else None
        self.list.blockSignals(True); self.list.clear()
        for m in self.macros:
            if self.search.text().lower() not in m["name"].lower(): continue
            dur = m["events"][-1]["t"] if m["events"] else 0
            it = QListWidgetItem(f"{m['name']}\n{fmt(dur)}, {len(m['events'])} eventos, criada em {m['created']}" + (f", atalho {m['hotkey'].upper()}" if m.get("hotkey") else ""))
            it.setData(Qt.UserRole, m["id"]); self.list.addItem(it)
            if m["id"] == keep: self.list.setCurrentItem(it)
        self.list.blockSignals(False)
        self.select(next((m for m in self.macros if m["id"] == keep), None))
    def select(self, m):
        self.macro = m; self.model.load(self.events())
        if m: self.set_cfg("last", m["id"])
    def pick(self, item, _=None):
        if item and self.e.idle():
            self.select(next(m for m in self.macros if m["id"] == item.data(Qt.UserRole)))
            self.e.position = 0.0
    def write(self, name, events, mid=None, created=None, hotkey=None):
        try:
            self.macro = self.store.save(name, events, mid, created, hotkey); self.set_cfg("last", self.macro["id"])
            self.reload(); self.refresh(); return True
        except OSError as ex: QMessageBox.warning(self, "Não foi possível salvar", str(ex))
    def new(self):
        if self.e.idle(): self.write("Nova macro", [])
    def save(self):
        m = self.macro
        if m and self.e.idle(): self.write(m["name"], m["events"], m["id"], m["created"], m.get("hotkey"))
    def rename(self):
        if not self.macro or not self.e.idle(): return
        name, ok = QInputDialog.getText(self, "Renomear", "Nome", text=self.macro["name"])
        if ok and name.strip(): self.macro["name"] = name.strip(); self.save()
    def duplicate(self):
        if self.macro and self.e.idle(): self.write(self.macro["name"] + " (cópia)", self.macro["events"])
    def delete(self):
        if self.macro and self.e.idle() and QMessageBox.question(
                self, "Excluir", f"Excluir “{self.macro['name']}”?", QMessageBox.Yes | QMessageBox.No, QMessageBox.No) == QMessageBox.Yes:
            self.store.delete(self.macro); self.macro = None; self.reload(); self.refresh()
    def import_macro(self):
        if not self.e.idle(): return
        path, _ = QFileDialog.getOpenFileName(self, "Importar macro", "", "Macro (*.astral)")
        if not path: return
        try: m = self.store.import_file(path)
        except (ValueError, OSError) as ex: QMessageBox.warning(self, "Importar", str(ex)); return
        self.reload(); self.select(next(x for x in self.macros if x["id"] == m["id"])); self.refresh()
        QMessageBox.information(self, "Importada", "Macros digitam e clicam por você. Só reproduza arquivos de quem você confia.")
    def export_macro(self):
        if not self.macro: return self.notify("Selecione uma macro", "#E8B85C")
        path, _ = QFileDialog.getSaveFileName(self, "Exportar macro", self.macro["name"] + ".astral", "Macro (*.astral)")
        if not path: return
        try: self.store.export(self.macro, path); self.notify("Macro exportada", "#43C98B")
        except OSError as ex: QMessageBox.warning(self, "Exportar", str(ex))
    def macro_hotkey(self):
        if not self.macro or not self.e.idle(): return self.notify("Selecione uma macro", "#E8B85C")
        mid = self.macro["id"]
        self.notify("Pressione de F1 a F24. ESC remove o atalho.")
        self.e.capture = lambda k: setattr(self, "captured", (("macro", mid), k))

    def remove_events(self):
        rows = {i.row() for i in self.table.selectionModel().selectedRows()}
        if rows and self.e.idle():
            self.macro["events"] = [e for i, e in enumerate(self.events()) if i not in rows]; self.save()

    def tick(self):
        e = self.e
        e.poll()
        busy = bool(e.pending) or not e.idle()
        wait = 50 if busy else 200  # parado, acorda 4x menos
        if hasattr(self, "timer") and self.timer.interval() != wait: self.timer.setInterval(wait)
        if busy != self.busy:
            self.busy = busy
            if busy and e.cfg["minimize"] and not self.isMinimized():
                self.auto_minimized = True; self.showMinimized()
            elif not busy and self.auto_minimized:
                self.auto_minimized = False; self.showNormal()
        if e.dirty:
            e.dirty = False
            if not e.events: self.notify("Nada foi gravado", "#E8B85C")
            elif self.write("Macro " + time.strftime("%d-%m %H-%M-%S"), e.events):
                self.store.clear_journal(); self.journal_of = None; self.notify("Gravação salva", "#43C98B")
        now = time.monotonic()
        if e.state == PLAY: self.played += now - self.last_tick
        self.last_tick = now
        if e.state in (REC, REC_PAUSED) and e.events:
            if self.journal_of is not e.events:
                self.store.recover(); self.journal_of, self.saved_n = e.events, 0
            if now - self.saved_at >= 1:
                n = len(e.events)
                try: self.store.journal(e.events[:n], self.saved_n); self.saved_n = n
                except OSError: self.notify("Falha no salvamento automático", "#EF5B69")
                self.saved_at = now
        if e.state != self.last_state:
            old, self.last_state = self.last_state, e.state
            if e.state == REC and old in (IDLE, STOPPED): self.notify("Gravação iniciada")
            elif e.state == PLAY and old in (IDLE, STOPPED):
                self.played = 0.0; self.notify("Reprodução iniciada")
                m = next((m for m in self.macros if m["id"] == e.play_id), None)
                if m and m is not self.macro: self.select(m); self.refresh()
            elif e.state == STOPPED and old in (PLAY, PLAY_PAUSED):
                self.notify(*(("Reprodução concluída", "#43C98B") if e.completed else ("Reprodução interrompida", "#E8B85C")))
        if self.captured:
            (a, k), self.captured = self.captured, None
            if isinstance(a, tuple):
                m = next((m for m in self.macros if m["id"] == a[1]), None)
                error = None if k == "esc" else macro_key_error(e.cfg, self.macros, a[1], k)
                if error: QMessageBox.warning(self, "Atalho da macro", error)
                elif m: self.write(m["name"], m["events"], m["id"], m["created"], None if k == "esc" else k)
            else:
                other = e.assign(a, k)
                if other: QMessageBox.warning(self, "Conflito", f"{k.upper()} já é usada em “{NAMES.get(other, 'uma macro')}”.")
                self.store.save_config(e.cfg); self.paint_keys()
        recording = e.state in (REC, REC_PAUSED); playing = e.state in (PLAY, PLAY_PAUSED)
        ev = e.events if recording else self.events()
        self.title.setText(self.macro["name"] if self.macro and not recording else
                           "Nova gravação" if recording else "Nenhuma macro selecionada")
        total = e.total
        if playing and not total: self.bar.setRange(0, 0 if e.state == PLAY else 1); self.bar.setValue(0)
        else:
            self.bar.setRange(0, 1000)
            part = 0 if e.waiting or not e.length else min(e.position / e.length, 1)
            if playing: self.bar.setValue(int(1000 * (e.rep - 1 + (1 if e.waiting else part)) / total))
            else: self.bar.setValue(1000 if e.completed and not recording else 0)
        for w in self.options: w.setEnabled(e.idle())
        extra = f"  |  repetição {e.rep} de {total or '∞ INFINITO'}" if playing else ""
        dot = "● " if e.state in (REC, PLAY) and int(time.time()*2) % 2 else ""
        self.status.setText(e.error or dot + e.state + extra)
        duration = e.elapsed() if recording else (ev[-1]["t"] if ev else 0)
        self.clock.setText(fmt(e.elapsed() if recording else self.played if playing else 0))
        self.info.setText(f"{len(ev)} eventos, duração {fmt(duration)}")
        self.rec.setEnabled(e.idle()); self.ply.setEnabled(e.idle() and bool(self.events()))
        self.pau.setEnabled(not e.idle()); self.stp.setEnabled(not e.idle())
        paused = e.state in (REC_PAUSED, PLAY_PAUSED)
        label = ("Continuar" if paused else "Pausar") + self.hint("pause")
        if self.pau.text() != label:
            self.pau.setText(label); self.pau.setIcon(icon("play" if paused else "pause", "#E8B85C"))
        self.rec.setText("Gravar" + self.hint("record")); self.ply.setText("Reproduzir" + self.hint("play"))
        self.stp.setText(("Parar e salvar" if recording else "Parar") + self.hint("stop"))
        self.bar.setVisible(playing or (e.completed and not recording))
        if not self.macro and e.idle():
            self.title.setText("Pronto para gravar"); self.status.setText(e.error or "Clique em Gravar para começar")
        color = "#EF5B69" if e.error or recording else "#E8B85C" if paused else "#B69AFF" if playing else ""
        if paused: color = "#E8B85C"
        if self.status.property("c") != color:
            self.status.setProperty("c", color); self.status.setStyleSheet(f"color:{color}" if color else "")
        for b, on in ((self.rec, recording), (self.ply, playing)):
            if b.property("on") != on:
                b.setProperty("on", on); b.style().unpolish(b); b.style().polish(b)
        for w in (self.list, self.table): w.setEnabled(e.idle())
        if e.pending:
            left = max(1, int(e.pending[3] - e.clock() + 0.99))
            self.status.setText(f"Começando em {left}…")
            self.rec.setEnabled(False); self.ply.setEnabled(False); self.stp.setEnabled(True)
        show = e.cfg["mini"] and (busy or self.isMinimized())
        if show != self.mini.isVisible(): self.mini.setVisible(show)
        if show:
            rep = f"  {e.rep}/{e.total or '∞'}" if playing else ""
            self.mini.label.setText(self.status.text() if e.pending else
                                    fmt(e.elapsed() if recording else self.played if playing else 0) + rep)
            self.mini.rec.setEnabled(not busy); self.mini.stop.setEnabled(busy)

    def closeEvent(self, ev):
        self.timer.stop(); self.e.stop()
        if self.e.thread: self.e.thread.join(2)
        self.set_cfg("size", [self.width(), self.height()]); self.auto_minimized = False; self.tick(); self.mini.close(); ev.accept()
