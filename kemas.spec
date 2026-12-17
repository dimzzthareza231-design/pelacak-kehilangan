# Resep PyInstaller: satu berkas, tanpa komponen yang tidak dipakai aplikasi.
# Pakai: pyinstaller kemas.spec
import os
import re

BUANG = re.compile(
    r"opengl32sw\.dll$|Qt6Network\.dll$|[\\/]translations[\\/]|_avif\.|_imaging(tk|cms|math)\."
    r"|plugins[\\/]generic|q(minimal|offscreen)\.dll$|q(tiff|webp|icns|tga|wbmp|gif|svg|svgicon)\.dll$"
    r"|qmodernwindowsstyle|Lorem ipsum|Python\.Runtime\.xml$"
    r"|pywebview-android", re.I)  # folder webview/lib/runtimes wajib lengkap: pywebview memeriksa semuanya saat mulai

a = Analysis(
    [os.environ.get("KEMAS_MASUK", "mulai.py")],
    pathex=[SPECPATH],
    excludes=["setuptools", "pkg_resources", "pydoc_data", "tkinter", "unittest", "PIL.AvifImagePlugin", "PIL.ImageTk",
              "PIL.ImageCms", "PIL.ImageMath", "lib2to3", "xmlrpc", "numpy"],
    optimize=1,
)
a.binaries = [b for b in a.binaries if not BUANG.search(b[0])]
a.datas = [d for d in a.datas if not BUANG.search(d[0])]
pyz = PYZ(a.pure)

# Keterangan yang tampil di Properties > Details.
from PyInstaller.utils.win32.versioninfo import (FixedFileInfo, StringFileInfo, StringStruct, StringTable, VarFileInfo,
                                                 VarStruct, VSVersionInfo)
VERSI = re.search(r'VERSI = "([\d.]+)"', open(os.path.join(SPECPATH, "versi.py"), encoding="utf-8").read())[1]
nomor = tuple(int(x) for x in VERSI.split(".")) + (0,)
info = VSVersionInfo(ffi=FixedFileInfo(filevers=nomor, prodvers=nomor), kids=[
    StringFileInfo([StringTable("042104B0", [StringStruct(k, v) for k, v in (
        ("ProductName", "Pelacak Kehilangan"), ("FileDescription", "Pelacak Kehilangan"), ("FileVersion", VERSI),
        ("ProductVersion", VERSI), ("LegalCopyright", "GPL-3.0"), ("OriginalFilename", "PelacakKehilangan.exe"))])]),
    VarFileInfo([VarStruct("Translation", [0x0421, 1200])])])
ikon = "ikon.ico"
if os.environ.get("KEMAS_FOLDER"):
    exe = EXE(pyz, a.scripts, name="PelacakKehilangan", console=False, icon=ikon, version=info, exclude_binaries=True)
    COLLECT(exe, a.binaries, a.datas, name="PelacakKehilangan")
else:
    exe = EXE(pyz, a.scripts, a.binaries, a.datas, name="PelacakKehilangan", console=False, icon=ikon, version=info)
