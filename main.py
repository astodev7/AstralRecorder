import os, sys, traceback
from pathlib import Path
from PySide6.QtCore import QLockFile
from PySide6.QtGui import QIcon
from PySide6.QtWidgets import QApplication, QMessageBox
from astral.core import Engine, Storage, migrate
from astral import APP, VERSION, AUTHOR
from astral.ui import Window
from astral import win_io

def main():
    if sys.platform == "win32":  # ícone próprio na barra de tarefas
        import ctypes; ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID("Astro.AstralRecorder")
    app = QApplication(sys.argv)
    app.setApplicationName(APP); app.setApplicationVersion(VERSION); app.setOrganizationName(AUTHOR)
    base = Path(getattr(sys, "_MEIPASS", Path(__file__).parent))
    app.setWindowIcon(QIcon(str(base / "assets" / "icon.ico")))
    data = Path(os.getenv("APPDATA", Path.home()))
    old, root = data / "NovaMacro", data / "AstralRecorder"
    if old.is_dir():  # a versão antiga não pode estar aberta junto (atalhos duplicados)
        old_lock = QLockFile(str(old / "app.lock")); old_lock.setStaleLockTime(0)
        if not old_lock.tryLock(100):
            QMessageBox.information(None, APP, "Feche a versão antiga antes de abrir."); return
    try: migrate(old, root)
    except OSError as ex:
        QMessageBox.critical(None, APP, f"Não foi possível copiar os dados antigos: {ex}"); return
    store = Storage(root)
    lock = QLockFile(str(root / "app.lock")); lock.setStaleLockTime(0)
    if not lock.tryLock(100):
        QMessageBox.information(None, APP, "O Astral Recorder já está aberto."); return
    def hook(t, v, tb):
        with open(root / "erros.log", "a", encoding="utf-8") as f: traceback.print_exception(t, v, tb, file=f)
        QMessageBox.critical(None, APP, str(v))
    sys.excepthook = hook
    engine = Engine(store.config(), win_io.output)
    win = Window(engine, store)
    listeners = win_io.listen(engine, win.events)
    win.show()
    code = app.exec()
    engine.stop()
    for l in listeners: l.stop(); l.join(1)
    if engine.thread: engine.thread.join(2)
    sys.exit(code)

if __name__ == "__main__": main()
