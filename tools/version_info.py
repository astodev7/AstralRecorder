"""Gera version_info.txt a partir de astral/__init__.py (única fonte da versão)."""
import sys; sys.path.insert(0, ".")
from astral import APP, VERSION, AUTHOR
n = tuple(map(int, VERSION.split("."))) + (0,)
info = {"CompanyName": AUTHOR, "ProductName": APP, "FileDescription": APP,
        "OriginalFilename": "AstralRecorder.exe", "FileVersion": VERSION, "ProductVersion": VERSION}
strings = ",".join(f"StringStruct({k!r},{v!r})" for k, v in info.items())
open("version_info.txt", "w", encoding="utf-8").write(
    f"VSVersionInfo(ffi=FixedFileInfo(filevers={n}, prodvers={n}), kids=[StringFileInfo([StringTable('041604B0',[{strings}])]),"
    "VarFileInfo([VarStruct('Translation',[1046,1200])])])")
