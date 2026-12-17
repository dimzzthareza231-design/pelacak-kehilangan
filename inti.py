"""Logika dan penyimpanan Pelacak Kehilangan (tanpa tampilan)."""
import hashlib
import html
import json
import os
import re
import shutil
import sqlite3
from datetime import datetime
from pathlib import Path
from urllib.parse import quote, quote_plus

OPERATOR = {
    "Telkomsel": "0811 0812 0813 0821 0822 0823 0851 0852 0853",
    "Indosat (IM3)": "0814 0815 0816 0855 0856 0857 0858",
    "XL": "0817 0818 0819 0859 0877 0878",
    "AXIS": "0831 0832 0833 0838",
    "Tri (3)": "0895 0896 0897 0898 0899",
    "Smartfren": "0881 0882 0883 0884 0885 0886 0887 0888 0889",
}
PREFIKS = {p: nama for nama, daftar in OPERATOR.items() for p in daftar.split()}

TANDA_CURIGA = [
    "tanpa surat", "tanpa bpkb", "tanpa stnk", "no bpkb", "stnk only", "stnk aja",
    "stnk saja", "surat hilang", "bpkb hilang", "bodong", "kosongan", "no surat",
    "batangan", "lupa pola", "terkunci icloud", "icloud lock",
]


# ---------- Pemeriksaan nomor ----------

def normal_telepon(teks):
    """Ubah nomor seluler Indonesia ke bentuk 08xx. ValueError bila tidak valid."""
    n = re.sub(r"[\s\-().]", "", teks or "")
    if n.startswith("+62"):
        n = "0" + n[3:]
    elif n.startswith("62"):
        n = "0" + n[2:]
    elif n.startswith("8"):
        n = "0" + n
    if not re.fullmatch(r"08\d{8,11}", n):
        raise ValueError("Nomor HP harus diawali 08 atau +62 dan terdiri dari 10–13 angka.")
    return n


def operator(nomor):
    return PREFIKS.get(nomor[:4], "Tidak dikenal")


def normal_imei(teks):
    n = re.sub(r"[\s\-/]", "", teks or "")
    if not re.fullmatch(r"\d{15}", n):
        raise ValueError("IMEI harus 15 angka. Lihat di dus HP atau akun Google/Apple Anda.")
    total = 0
    for i, c in enumerate(n):
        d = int(c) * (2 if i % 2 else 1)
        total += d - 9 if d > 9 else d
    if total % 10:
        raise ValueError("IMEI tidak lolos pemeriksaan digit. Mungkin ada angka yang salah ketik.")
    return n


def normal_plat(teks):
    m = re.fullmatch(r"([A-Z]{1,2})[\s.\-]*(\d{1,4})[\s.\-]*([A-Z]{0,3})", (teks or "").strip().upper())
    if not m:
        raise ValueError("Format plat tidak dikenali. Contoh: B 1234 XYZ.")
    return " ".join(b for b in m.groups() if b)


def normal_seri(teks):
    """Nomor rangka, nomor mesin, atau nomor seri."""
    n = re.sub(r"[\s\-]", "", teks or "").upper()
    if not re.fullmatch(r"[A-Z0-9]{5,25}", n):
        raise ValueError("Nomor hanya boleh berisi 5–25 huruf dan angka.")
    return n


def baca_rupiah(teks):
    """'15.000.000', '15jt', '1,5 juta', '500rb' -> angka rupiah."""
    t = re.sub(r"rp\.?|\s", "", (teks or "").lower())
    if not t:
        return 0
    m = re.fullmatch(r"(\d+(?:[.,]\d+)?)(jt|juta|rb|ribu)", t)
    if m:
        kali = 1_000_000 if m[2].startswith("j") else 1_000
        return round(float(m[1].replace(",", ".")) * kali)
    if re.fullmatch(r"\d+|\d{1,3}([.,]\d{3})+", t):
        return int(re.sub(r"[.,]", "", t))
    raise ValueError("Nilai tidak dikenali. Contoh: 15.000.000 atau 15jt.")


def rupiah(n):
    return "Rp" + f"{int(n or 0):,}".replace(",", ".")


# ---------- Pencarian dan pencocokan iklan ----------

def tautan_cari(barang, kota=""):
    """Daftar (label, url) pencarian. Nomor identitas dicari persis lewat Google."""
    nama = " ".join(x for x in (barang.get("nama"), barang.get("warna")) if x)
    lokal = f"{nama} {kota}".strip()
    hasil = [
        ("OLX", "https://www.olx.co.id/items/q-" + quote(re.sub(r"\s+", "-", barang.get("nama", "").strip()))),
        ("Facebook Marketplace", "https://www.facebook.com/marketplace/search/?query=" + quote_plus(nama)),
        ("Tokopedia", "https://www.tokopedia.com/search?condition=2&q=" + quote_plus(nama)),
        ("Google: barang bekas", "https://www.google.com/search?q=" + quote_plus(f"jual {lokal} bekas")),
        ("Google Gambar", "https://www.google.com/search?tbm=isch&q=" + quote_plus(f"jual {lokal} bekas")),
    ]
    for kunci, label in (("plat", "plat"), ("rangka", "nomor rangka"), ("mesin", "nomor mesin")):
        if barang.get(kunci):
            hasil.append((f"Google: {label} persis",
                          "https://www.google.com/search?q=" + quote_plus(f'"{barang[kunci]}"')))
    return hasil


def _pola(nomor):
    huruf = re.sub(r"[^A-Z0-9]", "", nomor.upper())
    return r"(?<![A-Z0-9])" + r"[\s.\-]*".join(huruf) + r"(?![A-Z0-9])"


def cocokkan_iklan(teks, barang, harga=0):
    """Bandingkan teks iklan dengan satu barang. Mengembalikan (tingkat, alasan)."""
    besar, alasan, kuat = teks.upper(), [], False
    for kunci, label in (("plat", "Plat"), ("rangka", "Nomor rangka"),
                         ("mesin", "Nomor mesin"), ("imei", "IMEI"), ("seri", "Nomor seri")):
        if barang.get(kunci) and re.search(_pola(barang[kunci]), besar):
            alasan.append(f"{label} sama persis: {barang[kunci]}")
            kuat = True
    kata_iklan = set(re.findall(r"[A-Z0-9]+", besar))
    kata_nama = set(re.findall(r"[A-Z0-9]+", barang.get("nama", "").upper()))
    kena = kata_nama & kata_iklan
    mirip = bool(kata_nama) and len(kena) / len(kata_nama) >= 0.6
    if kena:
        alasan.append(f"Kata nama yang cocok: {', '.join(sorted(kena))}")
    skor = 2 if mirip else 0
    warna = set(re.findall(r"[A-Z]+", barang.get("warna", "").upper())) & kata_iklan
    if warna:
        skor += 1
        alasan.append(f"Warna cocok: {', '.join(sorted(warna))}")
    for t in TANDA_CURIGA:
        if re.search(rf"\b{re.escape(t)}\b", teks.lower()):
            skor += 1
            alasan.append(f"Tanda mencurigakan: “{t}”")
            break
    nilai = barang.get("nilai") or 0
    if harga and nilai and harga < nilai * 0.5:
        skor += 1
        alasan.append(f"Harga {rupiah(harga)} di bawah separuh nilai barang")
    if kuat:
        return "Sangat kuat", alasan
    if mirip and skor >= 3:
        return "Perlu dicek", alasan
    return "Lemah", alasan


# ---------- Penyimpanan ----------

def folder_data():
    return Path(os.environ.get("PELACAK_DATA") or Path.home() / "PelacakKehilangan")


class DataRusak(Exception):
    pass


def folder_salinan(folder=None):
    return Path(folder or folder_data()) / "salinan otomatis"


def daftar_salinan(folder=None):
    """Salinan harian, terbaru lebih dulu."""
    return sorted(folder_salinan(folder).glob("data ????-??-??.db"), reverse=True)


def pakai_salinan(berkas):
    """Jadikan salinan harian sebagai data utama. Dipanggil setelah data rusak disisihkan."""
    shutil.copy2(berkas, folder_data() / "data.db")


def sisihkan_data_rusak():
    """Ganti nama data.db yang rusak supaya data baru bisa dibuat tanpa menghapus apa pun."""
    asal = folder_data() / "data.db"
    return asal.rename(asal.with_name(f"data-rusak {datetime.now():%Y-%m-%d %H%M%S}.db"))


class Gudang:
    """Catatan tersimpan sebagai JSON per jenis di satu berkas SQLite."""

    def __init__(self, folder=None):
        self.folder = Path(folder or folder_data())
        self.bukti = self.folder / "bukti"
        self.bukti.mkdir(parents=True, exist_ok=True)
        self.db = sqlite3.connect(self.folder / "data.db")
        try:
            self._siapkan()
        except sqlite3.DatabaseError as e:
            self.db.close()
            if isinstance(e, sqlite3.OperationalError):  # terkunci atau tidak bisa ditulis, bukan rusak
                raise
            raise DataRusak(str(e)) from e

    def _siapkan(self):
        self.db.execute("CREATE TABLE IF NOT EXISTS catatan("
                        "id INTEGER PRIMARY KEY, jenis TEXT NOT NULL, isi TEXT NOT NULL)")
        self.db.execute("CREATE TABLE IF NOT EXISTS temuan("
                        "kunci TEXT PRIMARY KEY, pertama TEXT NOT NULL, abaikan INTEGER NOT NULL DEFAULT 0)")
        self.db.execute("CREATE TABLE IF NOT EXISTS setelan(kunci TEXT PRIMARY KEY, nilai TEXT NOT NULL)")
        self.db.commit()

    def daftar(self, jenis):
        baris = self.db.execute("SELECT id, isi FROM catatan WHERE jenis=? ORDER BY id", (jenis,))
        return [{**json.loads(isi), "id": i} for i, isi in baris]

    def simpan(self, jenis, data):
        isi = json.dumps({k: v for k, v in data.items() if k != "id"}, ensure_ascii=False)
        with self.db:
            if data.get("id"):
                self.db.execute("UPDATE catatan SET isi=? WHERE id=? AND jenis=?", (isi, data["id"], jenis))
                return data["id"]
            return self.db.execute("INSERT INTO catatan(jenis, isi) VALUES(?,?)", (jenis, isi)).lastrowid

    def hapus(self, jenis, id_):
        with self.db:
            self.db.execute("DELETE FROM catatan WHERE id=? AND jenis=?", (id_, jenis))

    def kenal(self):
        """Hasil pencarian internet yang pernah terlihat: {kunci: diabaikan}."""
        return {k: bool(a) for k, a in self.db.execute("SELECT kunci, abaikan FROM temuan")}

    def ingat(self, kunci):
        with self.db:
            self.db.executemany("INSERT OR IGNORE INTO temuan(kunci, pertama) VALUES(?, ?)",
                                [(k, f"{datetime.now():%Y-%m-%d %H:%M}") for k in kunci])

    def abaikan(self, kunci, ya):
        self.ingat(kunci)
        with self.db:
            self.db.executemany("UPDATE temuan SET abaikan=? WHERE kunci=?", [(int(ya), k) for k in kunci])

    def ambil(self, kunci, bawaan=None):
        r = self.db.execute("SELECT nilai FROM setelan WHERE kunci=?", (kunci,)).fetchone()
        return json.loads(r[0]) if r else bawaan

    def atur(self, kunci, nilai):
        with self.db:
            self.db.execute("INSERT OR REPLACE INTO setelan VALUES(?,?)",
                            (kunci, json.dumps(nilai, ensure_ascii=False)))

    def lampirkan(self, asal):
        """Salin berkas bukti dan catat SHA-256 agar perubahan bisa terdeteksi."""
        asal = Path(asal)
        with asal.open("rb") as f:
            sidik = hashlib.file_digest(f, "sha256").hexdigest()
        nama = f"{sidik[:12]}_{asal.stem[:80]}{asal.suffix[:12]}"  # nama panjang bisa melewati batas Windows
        if not (self.bukti / nama).exists():
            shutil.copy2(asal, self.bukti / nama)
        return {"nama": asal.name, "berkas": nama, "sha256": sidik}

    def cadangkan(self, tujuan):
        import zipfile
        sementara = self.folder / "cadangan.tmp"
        salinan = sqlite3.connect(sementara)
        try:
            self.db.backup(salinan)
        finally:
            salinan.close()
        try:
            with zipfile.ZipFile(tujuan, "w", zipfile.ZIP_DEFLATED) as z:
                z.write(sementara, "data.db")
                for f in self.bukti.iterdir():
                    # Foto, video, dan PDF sudah terkompres; mengompres ulang hanya memperlambat.
                    z.write(f, f"bukti/{f.name}", zipfile.ZIP_STORED)
        finally:
            sementara.unlink()

    def salin_otomatis(self, simpan=7):
        """Salinan data harian, tanpa berkas bukti, disimpan beberapa hari terakhir. Data kosong tidak disalin."""
        if not self.db.execute("SELECT 1 FROM catatan LIMIT 1").fetchone():
            return None
        tujuan = folder_salinan(self.folder)
        tujuan.mkdir(exist_ok=True)
        berkas = tujuan / f"data {datetime.now():%Y-%m-%d}.db"
        if not berkas.exists():
            sementara = berkas.with_suffix(".tmp")
            salinan = sqlite3.connect(sementara)
            try:
                self.db.backup(salinan)
            finally:
                salinan.close()
            sementara.replace(berkas)
            for lama in daftar_salinan(self.folder)[simpan:]:
                lama.unlink()
        return berkas

    def keadaan_lampiran(self, lampiran):
        """'utuh', 'berubah', atau 'hilang', dengan mencocokkan sidik saat berkas dilampirkan."""
        try:
            with (self.bukti / lampiran["berkas"]).open("rb") as f:
                return "utuh" if hashlib.file_digest(f, "sha256").hexdigest() == lampiran["sha256"] else "berubah"
        except OSError:
            return "hilang"

    def pulihkan(self, sumber):
        """Ganti seluruh data dengan isi cadangan. Data saat ini dicadangkan dulu; mengembalikan letaknya."""
        import zipfile
        sementara = self.folder / "pulih.tmp"
        try:
            with zipfile.ZipFile(sumber) as z:
                if "data.db" not in z.namelist() or z.testzip():
                    raise ValueError("Berkas ini bukan cadangan Pelacak Kehilangan, atau isinya rusak.")
                sementara.write_bytes(z.read("data.db"))
                lama = sqlite3.connect(sementara)
                try:
                    lama.execute("SELECT id, jenis, isi FROM catatan LIMIT 1")
                    lama.execute("SELECT kunci, nilai FROM setelan LIMIT 1")
                    pengaman = self.folder / f"Sebelum pemulihan {datetime.now():%Y-%m-%d %H%M%S}.zip"
                    self.cadangkan(pengaman)
                    for info in z.infolist():
                        nama = Path(info.filename).name  # hanya nama berkasnya, supaya arsip tidak bisa menulis ke folder lain
                        if info.filename.startswith("bukti/") and nama and not (self.bukti / nama).exists():
                            (self.bukti / nama).write_bytes(z.read(info))
                    lama.backup(self.db)
                finally:
                    lama.close()
        except (zipfile.BadZipFile, sqlite3.DatabaseError):
            raise ValueError("Berkas ini bukan cadangan Pelacak Kehilangan, atau isinya rusak.") from None
        finally:
            sementara.unlink(missing_ok=True)
        self._siapkan()  # cadangan dari versi lama belum punya tabel terbaru
        return pengaman

    def tutup(self):
        self.db.close()


# ---------- Dokumen ----------

GAYA = """<style>body{font-family:'Segoe UI',sans-serif;font-size:10pt;color:#111}
h1{font-size:18pt} h2{font-size:13pt} td,th{padding:4px;text-align:left}</style>"""

LABEL_BARANG = [("jenis", "Jenis"), ("plat", "Plat nomor"), ("rangka", "Nomor rangka"),
                ("mesin", "Nomor mesin"), ("imei", "IMEI"), ("seri", "Nomor seri"),
                ("warna", "Warna"), ("ciri", "Ciri khusus")]


def _aman(t):
    return html.escape(str(t or "")).replace("\n", "<br>")


def _tabel(baris):
    isi = "".join(f"<tr><td width='32%'><b>{_aman(a)}</b></td><td>{_aman(b)}</td></tr>" for a, b in baris if b)
    return f"<table width='100%' border='1' cellspacing='0' cellpadding='4'>{isi}</table>"


GAMBAR = (".jpg", ".jpeg", ".png", ".bmp")
KETERANGAN = {"utuh": "utuh sejak dilampirkan", "berubah": "PERHATIAN: isinya berubah sejak dilampirkan", "hilang": "PERHATIAN: berkasnya tidak ditemukan"}


def _lampiran(g, daftar):
    """Daftar lampiran dengan hasil pemeriksaan sidik, diikuti fotonya."""
    if not daftar:
        return ""
    keadaan = [(x, g.keadaan_lampiran(x)) for x in daftar]
    h = "<p><b>Lampiran</b></p>" + "".join(
        f"<p>{_aman(x['nama'])} ({KETERANGAN[k]})<br><span style='font-size:7pt'>SHA-256 {_aman(x['sha256'])}</span></p>" for x, k in keadaan)
    foto = [x for x, k in keadaan if k != "hilang" and x["berkas"].lower().endswith(GAMBAR)]
    return h + "".join(f"<p><img src='{(g.bukti / x['berkas']).as_uri()}' {_ukuran(g.bukti / x['berkas'])}><br>{_aman(x['nama'])}</p>" for x in foto)


def _ukuran(berkas, lebar=600, tinggi=260):
    """Batasi foto agar muat di halaman, apa pun bentuknya."""
    from PIL import Image
    try:
        with Image.open(berkas) as im:
            w, h = im.size
            if im.getexif().get(274, 1) >= 5:  # foto HP yang disimpan miring
                w, h = h, w
    except Exception:  # gambar rusak cukup dibatasi tingginya
        return f"height='{tinggi}'"
    return f"width='{lebar}'" if w * tinggi > lebar * h else f"height='{tinggi}'"


def html_berkas(g):
    k = g.ambil("kejadian", {})
    barang = g.daftar("barang")
    h = [GAYA, "<h1>Ringkasan Kasus Kehilangan</h1>",
         "<p>Catatan pribadi pelapor untuk membantu petugas. Bukan dokumen resmi kepolisian.</p>",
         f"<p>Disusun {datetime.now():%d-%m-%Y %H:%M}</p><h2>Pelapor dan kejadian</h2>",
         _tabel([("Nama pelapor", k.get("nama")), ("Kontak", k.get("kontak")),
                 ("Waktu kejadian", k.get("waktu")), ("Tempat kejadian", k.get("tempat")),
                 ("Nomor laporan polisi", k.get("nomor_lp")), ("Kantor polisi / penyidik", k.get("penyidik")),
                 ("Kronologi", k.get("kronologi"))]),
         f"<h2>Barang yang hilang ({len(barang)})</h2>"]
    for b in barang:
        h.append(f"<h3>{_aman(b.get('nama'))}</h3>")
        h.append(_tabel([(l, b.get(x)) for x, l in LABEL_BARANG]
                        + [("Perkiraan nilai", rupiah(b.get("nilai"))), ("Status", b.get("status"))]))
        h.append(_lampiran(g, b.get("lampiran")))
    h.append(f"<p><b>Total perkiraan kerugian: {rupiah(sum(b.get('nilai') or 0 for b in barang))}</b></p>")
    nomor = g.daftar("nomor")
    if nomor:
        h.append("<h2>Nomor telepon terkait</h2>")
        for n in nomor:
            h.append(_tabel([("Nomor", n["nomor"]), ("Operator (dari prefiks)", operator(n["nomor"])),
                             ("Keterkaitan", n.get("kaitan")), ("Catatan", n.get("catatan"))]) + "<br>")
    petunjuk = sorted(g.daftar("petunjuk"), key=lambda p: p.get("waktu", ""))
    if petunjuk:
        h.append("<h2>Petunjuk dan bukti menurut waktu</h2>")
        for p in petunjuk:
            h.append(_tabel([("Waktu", p.get("waktu")), ("Judul", p.get("judul")), ("Lokasi", p.get("lokasi")),
                             ("Sumber", p.get("sumber")), ("Tautan", p.get("tautan")),
                             ("Tingkat keyakinan", p.get("keyakinan")), ("Uraian", p.get("uraian"))])
                     + _lampiran(g, p.get("lampiran")) + "<br>")
    return "".join(h)


def html_selebaran(g, barang, kontak):
    """Selebaran publik. Sengaja tidak memuat rangka, mesin, IMEI, atau data terduga."""
    k = g.ambil("kejadian", {})
    foto = next((x for x in barang.get("lampiran", [])
                 if x["berkas"].lower().endswith(GAMBAR) and (g.bukti / x["berkas"]).exists()), None)
    gambar = (f"<p align='center'><img src='{(g.bukti / foto['berkas']).as_uri()}' height='300'></p>" if foto else "")
    plat = f"<p align='center' style='font-size:34pt'><b>{_aman(barang['plat'])}</b></p>" if barang.get("plat") else ""
    return (f"{GAYA}<p align='center' style='font-size:44pt;color:#b3261e'><b>DICARI</b></p>"
            f"<p align='center' style='font-size:24pt'><b>{_aman(barang.get('nama'))}</b></p>{plat}{gambar}"
            f"<p align='center' style='font-size:15pt'>{_aman(barang.get('warna'))}<br>{_aman(barang.get('ciri'))}</p>"
            f"<p align='center' style='font-size:13pt'>Hilang {_aman(k.get('waktu'))}<br>{_aman(k.get('tempat'))}</p>"
            f"<p align='center' style='font-size:17pt'>Jika melihatnya, hubungi<br><b>{_aman(kontak)}</b></p>"
            "<p align='center'>Mohon jangan bertindak sendiri. Informasi akan diteruskan ke polisi.</p>")
