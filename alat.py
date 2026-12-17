"""Memasang dan menjalankan alat OSINT pihak ketiga di folder data aplikasi.

Modul jaringan dan arsip diimpor di dalam fungsi supaya aplikasi cepat terbuka.
"""
import os
import re
import shutil
import subprocess
import sys
import threading
from pathlib import Path

import inti
import jelajah

# Versi dan checksum dikunci ke rilis resmi yang sudah diuji dengan aplikasi ini.
ALAT = {
    "Sherlock": {"untuk": "Username", "pip": "sherlock-project==0.16.2", "exe": "sherlock.exe", "lama": "1–3 menit",
                 "ket": "Mencari username di ratusan situs."},
    "Maigret": {"untuk": "Username", "pip": "maigret==0.6.7", "exe": "maigret.exe", "lama": "1–5 menit",
                "ket": "Mencari username dan merangkum profil publiknya dalam laporan HTML."},
    "Holehe": {"untuk": "Email", "pip": "holehe==1.61", "exe": "holehe.exe", "lama": "kurang dari 1 menit",
               "ket": "Mengecek di layanan mana email terdaftar."},
    "Ignorant": {"untuk": "Nomor HP", "pip": "ignorant==1.2", "exe": "ignorant.exe", "lama": "kurang dari 1 menit",
                 "ket": "Mengecek nomor di Amazon, Instagram, dan Snapchat. Alat lama, sering keliru."},
    "PhoneInfoga": {"untuk": "Nomor HP", "exe": "phoneinfoga.exe", "lama": "kurang dari 1 menit",
                    "url": "https://github.com/sundowndev/phoneinfoga/releases/download/v2.11.0/phoneinfoga_Windows_x86_64.tar.gz",
                    "sha256": "86cb62fb67221201feb414a21b2b2c3e18017884c581a826e8c4bf92ba3b8531",
                    "ket": "Memeriksa format nomor dan menyiapkan pencarian Google."},
    # Versi kecilnya tidak dikunci: mesin pencari sering berubah dan paket ini diperbarui mengikutinya.
    "Penjelajah": {"untuk": "Internet", "pip": "ddgs>=9.16.1,<10", "exe": "python.exe", "lama": "1–6 menit",
                   "ket": "Meneruskan satu pencarian ke beberapa mesin pencari."},
    "ExifTool": {"untuk": "Foto", "exe": "exiftool.exe", "lama": "beberapa detik",
                 "url": "https://sourceforge.net/projects/exiftool/files/exiftool-13.68_64.zip/download",
                 "sha256": "5a8826d52ecbf52147ad97326b00b35e00168b83fa068931f11be3984295b7bf",
                 "ket": "Membaca seluruh metadata foto, video, dan dokumen."},
}

# Situs dewasa tidak berguna untuk mencari barang dan hanya membuka privasi orang.
SARING = re.compile(r"xnxx|xvideos|porn|redtube|xhamster|onlyfans|chaturbate|adult|sex", re.I)
BISING = re.compile(r"BTC Donations|Twitter : @palenath|Github : https|Support Maigret|Donate on|it/s\]|^\s*\d+%\|"
                    # Galat satu situs di dalam Maigret; pemindaian tetap lanjut.
                    r"|executors\.py|^Traceback \(|^  File \"|^    \S|^KeyError: |^  [+|]|^\s*[\^~]+$")
TANPA_JENDELA = getattr(subprocess, "CREATE_NO_WINDOW", 0)


class Dibatalkan(Exception):
    pass


def folder(nama=""):
    return inti.folder_data() / "alat" / nama.lower()


def lokasi(nama):
    """Jalur program bila sudah terpasang, selain itu None."""
    a = ALAT[nama]
    p = folder(nama) / ("Scripts" if "pip" in a else "") / a["exe"]
    if p.exists() and (nama != "Penjelajah" or (folder(nama) / "Lib" / "site-packages" / "ddgs").is_dir()):
        return p
    luar = shutil.which(a["exe"]) if "pip" not in a else None
    return Path(luar) if luar else None


def perintah(nama, nilai, hasil):
    """Susun argumen. Nilai selalu satu argumen utuh dan tidak boleh menyerupai opsi."""
    if not nilai or nilai.startswith("-"):
        raise ValueError("Isian tidak boleh diawali tanda strip.")
    p = str(lokasi(nama))
    return {
        "Sherlock": lambda: [p, "--print-found", "--no-color", "--timeout", "10", nilai],
        "Maigret": lambda: [p, nilai, "--top-sites", "500", "--timeout", "10", "--no-color", "--no-progressbar",
                            "--no-recursion", "--html", "--folderoutput", str(hasil)],
        # -NP wajib: tanpa itu Holehe memicu pemulihan kata sandi yang bisa sampai ke pemilik akun.
        "Holehe": lambda: [p, "-NP", "--only-used", "--no-color", "--no-clear", nilai],
        "Ignorant": lambda: [p, "--no-color", "--no-clear", "62", nilai[1:]],
        "PhoneInfoga": lambda: [p, "scan", "-n", "+62" + nilai[1:]],
        "Penjelajah": lambda: [p, "-c", jelajah.SKRIP, nilai],
        "ExifTool": lambda: [p, "-charset", "filename=utf8", "-c", "%.6f", nilai],
    }[nama]()


def bersihkan(baris):
    baris = re.sub(r"\x1b\[[0-9;?]*[A-Za-z]", "", baris).split("\r")[-1].rstrip()
    return None if SARING.search(baris) or BISING.search(baris) else baris


class Pekerja:
    """Satu pekerjaan latar. `lapor` menerima satu baris teks dan dipanggil dari thread kerja."""

    def __init__(self, lapor):
        self.lapor, self.proses, self.batal = lapor, None, threading.Event()

    def hentikan(self):
        self.batal.set()
        p = self.proses
        if p and p.poll() is None:
            # Program dari venv punya proses anak, jadi seluruh pohonnya harus dihentikan.
            subprocess.run(["taskkill", "/T", "/F", "/PID", str(p.pid)], capture_output=True, creationflags=TANPA_JENDELA)

    def _jalankan(self, argumen, cwd):
        if self.batal.is_set():
            raise Dibatalkan
        env = {k: v for k, v in os.environ.items() if not k.startswith(("_PYI", "_MEI", "PYTHONHOME", "PYTHONPATH"))}
        env.update(PYTHONUTF8="1", PYTHONUNBUFFERED="1", NO_COLOR="1")
        if getattr(sys, "frozen", False):
            # PyInstaller mengarahkan pencarian DLL ke foldernya sendiri; anak proses tidak boleh mewarisinya.
            import ctypes
            ctypes.windll.kernel32.SetDllDirectoryW(None)
        self.proses = subprocess.Popen(argumen, cwd=cwd, env=env, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE,
                                       stderr=subprocess.STDOUT, text=True, encoding="utf-8", errors="replace",
                                       creationflags=TANPA_JENDELA)
        if self.batal.is_set():
            self.hentikan()
        with self.proses.stdout as keluaran:
            for baris in keluaran:
                rapi = bersihkan(baris)
                if rapi is not None:
                    self.lapor(rapi)
        kode = self.proses.wait()
        if self.batal.is_set():
            raise Dibatalkan
        return kode

    def telusuri(self, nama, nilai, hasil):
        hasil.mkdir(parents=True, exist_ok=True)
        return self._jalankan(perintah(nama, nilai, hasil), hasil)

    def pasang(self, nama):
        a, tujuan = ALAT[nama], folder(nama)
        shutil.rmtree(tujuan, ignore_errors=True)
        tujuan.mkdir(parents=True, exist_ok=True)
        try:
            (self._pasang_pip if "pip" in a else self._pasang_unduhan)(a, tujuan)
            if not lokasi(nama):
                raise RuntimeError("Program tidak ditemukan setelah pemasangan.")
        except BaseException:
            shutil.rmtree(tujuan, ignore_errors=True)
            raise

    def _pasang_pip(self, a, tujuan):
        py = cari_python()
        if not py:
            raise RuntimeError("Butuh Python 3.10 atau lebih baru. Pasang dari python.org, lalu coba lagi.")
        self.lapor("Menyiapkan ruang terpisah untuk alat ini…")
        if self._jalankan([*py, "-m", "venv", str(tujuan)], tujuan):
            raise RuntimeError("Ruang Python gagal dibuat.")
        self.lapor(f"Mengunduh {a['pip']} dari PyPI. Bisa beberapa menit…")
        if self._jalankan([str(tujuan / "Scripts" / "python.exe"), "-m", "pip", "install", "-q",
                           "--disable-pip-version-check", a["pip"]], tujuan):
            raise RuntimeError("Pemasangan gagal. Periksa koneksi internet, lalu coba lagi.")

    def _unduh(self, url, arsip):
        """Unduh ke berkas, melanjutkan dari bagian yang sudah ada bila server mendukung."""
        import urllib.error
        import urllib.request
        ada = arsip.stat().st_size if arsip.exists() else 0
        kepala = {"User-Agent": "Wget/1.21", **({"Range": f"bytes={ada}-"} if ada else {})}
        try:
            r = urllib.request.urlopen(urllib.request.Request(url, headers=kepala), timeout=30)
        except urllib.error.HTTPError as e:
            if e.code == 416:  # berkas sudah lengkap
                return
            raise
        with r, arsip.open("ab" if getattr(r, "status", None) == 206 else "wb") as f:
            panjang, masuk = int(r.headers.get("Content-Length") or 0), 0
            while potong := r.read(1 << 16):
                if self.batal.is_set():
                    raise Dibatalkan
                f.write(potong)
                masuk += len(potong)
        if masuk < panjang:
            raise ConnectionError("unduhan tidak lengkap")

    def _pasang_unduhan(self, a, tujuan):
        import hashlib
        import http.client
        import tarfile
        import zipfile
        arsip = tujuan / "unduhan.tmp"
        self.lapor(f"Mengunduh dari {a['url'].split('/')[2]}…")
        for sisa in range(4, -1, -1):
            try:
                self._unduh(a["url"], arsip)
                break
            except (OSError, http.client.HTTPException):
                if not sisa:
                    raise RuntimeError("Koneksi terputus terus. Coba lagi saat internet lebih stabil.") from None
                self.lapor("Koneksi terputus, melanjutkan unduhan…")
        with arsip.open("rb") as f:
            sidik = hashlib.file_digest(f, "sha256")
        if sidik.hexdigest() != a["sha256"]:
            raise RuntimeError("Checksum unduhan tidak cocok dengan rilis resmi, jadi berkasnya dibuang.")
        self.lapor("Checksum cocok. Membuka arsip…")
        if zipfile.is_zipfile(arsip):
            with zipfile.ZipFile(arsip) as z:
                z.extractall(tujuan)
        else:
            with tarfile.open(arsip) as t:
                t.extractall(tujuan, filter="data")
        arsip.unlink()
        # ExifTool dikemas sebagai exiftool-x_64/exiftool(-k).exe bersama folder exiftool_files.
        for k in list(tujuan.glob("*/exiftool(-k).exe")):
            asal = k.parent
            for isi in list(asal.iterdir()):
                isi.rename(tujuan / ("exiftool.exe" if isi == k else isi.name))
            asal.rmdir()


def cari_python():
    for calon in (["py", "-3"], ["python"], ["python3"]):
        try:
            r = subprocess.run([*calon, "-c", "import sys,venv;print(sys.version_info>=(3,10))"], capture_output=True,
                               text=True, timeout=20, creationflags=TANPA_JENDELA)
        except (OSError, subprocess.TimeoutExpired):
            continue
        if r.stdout.strip() == "True":
            return calon
    return None
