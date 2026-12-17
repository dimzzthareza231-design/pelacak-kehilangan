"""Membuka OSIRIS (osirisai.live, sumber terbuka MIT) dalam jendela tersendiri lewat WebView2."""
import os
import subprocess
import sys
from pathlib import Path

import inti

SITUS = "https://osirisai.live/"
TAMPILAN = {
    "cctv": ("Peta CCTV", SITUS + "?layers=cctv"),
    "lengkap": ("Peta lengkap", SITUS),
}


def luncurkan(kunci):
    """Jalankan jendela OSIRIS sebagai proses terpisah supaya aplikasi utama tetap ringan."""
    if kunci not in TAMPILAN:
        raise ValueError("Tampilan OSIRIS tidak dikenal.")
    # Tanpa reset ini, .exe satu berkas memakai folder sementara milik proses induknya.
    env = {**os.environ, "PYINSTALLER_RESET_ENVIRONMENT": "1"}
    program = [sys.executable] if getattr(sys, "frozen", False) else [sys.executable, str(Path(__file__).with_name("mulai.py"))]
    return subprocess.Popen([*program, "--osiris", kunci], env=env)


def jendela(kunci):
    """Dipanggil di proses terpisah. Kembali ke browser bila WebView2 tidak tersedia."""
    judul, url = TAMPILAN.get(kunci, TAMPILAN["cctv"])
    try:
        import webview
        simpanan = inti.folder_data() / "osiris"
        simpanan.mkdir(parents=True, exist_ok=True)
        webview.create_window(f"OSIRIS: {judul}", url, width=1280, height=820, min_size=(800, 600),
                              background_color="#0b0f14")
        webview.start(gui="edgechromium", private_mode=False, storage_path=str(simpanan))
    except Exception:
        import traceback
        import webbrowser
        # Peta tetap terbuka di browser, tetapi sebabnya dicatat agar kerusakan tidak tersembunyi.
        inti.folder_data().mkdir(parents=True, exist_ok=True)
        (inti.folder_data() / "galat-osiris.txt").write_text(traceback.format_exc(), encoding="utf-8")
        webbrowser.open(url)
    return 0
