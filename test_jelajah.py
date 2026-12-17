import tempfile
import unittest

import inti
import jelajah as jl

MOTOR = {"nama": "Honda Beat 2021", "warna": "Hitam", "plat": "B 1234 XYZ", "nilai": 14_000_000}


def hasil(judul="", ringkas="", url="https://contoh.id/a", situs=""):
    return {"judul": judul, "ringkas": ringkas, "url": url, "situs": situs, "kelompok": "Jual beli", "mesin": "uji"}


class UjiJelajah(unittest.TestCase):
    def test_kueri(self):
        semua = jl.susun_kueri("081234567890", "Nomor HP", list(jl.KELOMPOK))
        q = [k[2] for k in semua]
        self.assertIn('site:facebook.com "081234567890"', q)
        self.assertIn('"+6281234567890"', q)
        self.assertEqual(len(q), len(set(q)))
        self.assertIn("jual Honda Beat Bekasi", [k[2] for k in jl.susun_kueri("Honda Beat", jl.JENIS_BARANG, ["Web dan berita"], "Bekasi")])

    def test_skrip_jujur(self):
        """Skrip dijalankan dengan paket ddgs tiruan: kosong, dibatasi, dan galat harus dilaporkan berbeda."""
        import json
        import os
        import subprocess
        import sys
        from pathlib import Path
        tiruan = """
n = m = 0
class DDGS:
    def __init__(self, timeout): pass
    def text(self, q, backend, **k):
        if backend == 'galat': raise OSError('koneksi putus')
        if backend == 'batas' or (backend == 'kosong' and q != 'honda'): raise Exception('No results found.')
        if backend == 'putus':
            global m
            m += 1
            if m in (2, 3, 4): raise OSError('terputus sesaat')
        if backend == 'pulih':
            global n
            n += 1
            if n in (3, 4, 5): raise Exception('No results found.')
        return [{'title': q, 'href': '/go/1', 'body': 'b'}]
"""
        with tempfile.TemporaryDirectory() as d:
            Path(d, "ddgs.py").write_text(tiruan, encoding="utf-8")
            isi = json.dumps({"kueri": [["k", "", f"q{i}"] for i in range(5)], "jumlah": 3, "tunggu": [0.01, 0.01],
                              "mesin": {m: [0, 9] for m in ("baik", "kosong", "batas", "galat", "pulih", "putus")}})
            r = subprocess.run([sys.executable, "-c", jl.SKRIP, isi], capture_output=True, text=True, env={**os.environ, "PYTHONPATH": d})
        self.assertEqual(r.stderr, "")
        baris = [json.loads(x) for x in r.stdout.splitlines()]
        henti = {b["berhenti"]: b["sebab"] for b in baris if "berhenti" in b}
        self.assertEqual(henti, {"batas": "", "galat": "OSError: koneksi putus"})
        self.assertEqual(max(b["sampai"] for b in baris if b.get("langkah") == "kosong"), 5)
        self.assertEqual(sum(b.get("menunggu") == "batas" for b in baris), 2)
        self.assertEqual(sum(b.get("menunggu") == "galat" for b in baris), 2)
        # Koneksi yang putus sesaat tidak boleh menghilangkan hasil.
        self.assertEqual({b["judul"] for b in baris if b.get("mesin") == "putus"}, {f"q{i}" for i in range(5)})
        self.assertNotIn("putus", henti)
        # Mesin "pulih" gagal pada kueri ke-3 dan ke-4 lalu kembali normal: tidak boleh ada kueri yang terlewat.
        self.assertEqual({b["judul"] for b in baris if b.get("mesin") == "pulih"}, {f"q{i}" for i in range(5)})
        self.assertNotIn("pulih", henti)
        self.assertTrue(all(b["url"] == "https://search.brave.com/go/1" for b in baris if "url" in b))

    def test_harga(self):
        for t, n in (("HARGA 7.500.000 nego", 7_500_000), ("nego 4,5 jt", 4_500_000), ("- Rp5700000, Used", 5_700_000), ("IDR5,600,000", 5_600_000), ("tahun 2021 km 12.000", 0), ("wa 081234567890", 0)):
            self.assertEqual(jl.harga(t), n, t)

    def test_penilaian(self):
        n = lambda h, v="Honda Beat", j=jl.JENIS_BARANG: jl.nilai_hasil(h, v, j, [MOTOR])["tingkat"]
        self.assertEqual(n(hasil("Beat 2021", "plat B1234XYZ")), "Sangat kuat")
        self.assertEqual(n(hasil("Honda Beat hitam", "stnk only harga 4.000.000")), "Perlu dicek")
        self.assertEqual(n(hasil("Resep rendang")), "Lemah")
        self.assertEqual(n(hasil("kontak", "0812-3456-7890"), "081234567890", "Nomor HP"), "Memuat persis")
        self.assertEqual(n(hasil("kontak", "0812-0000-0000"), "081234567890", "Nomor HP"), "Lemah")

    def test_golongan(self):
        """Contoh diambil dari hasil pencarian sungguhan."""
        from datetime import date
        hari = date(2026, 12, 10)
        for judul, ringkas, kel, awal in (
            ("BODY BEAT DELUXE KANAN KIRI HITAM DOFF", "fokus mahar 280k", "Jual beli", "Tampaknya suku"),
            ("RING 17 HONDA BEAT - Car Wheels, Tires & Parts", "velg hitam", "Jual beli", "Tampaknya suku"),
            ("Jual Beli Motor Beat Bekas Terlengkap", "Ada banyak pilihan motor", "Jual beli", "Halaman daftar"),
            ("Motor Honda Beat Deluxe Hilang di Bekasi", "Telah hilang motor", "Media sosial", "Berita atau"),
            ("Ini Alasan Banyak Orang Nekat Jual Beli Motor STNK Only", "Beat 2021", "Web dan berita", "Artikel"),
            ("Motor Bekas - Pencarian: \"Honda Beat Stnk Only\" | www.cari.co", "Bekasi", "Web dan berita", "Halaman daftar"),
            ("New Beat", "Aug 31, 2021 · dijual", "Media sosial", "Diunggah 31-08-2021"),
            ("Honda Beat hitam", "DP murah proses cepat", "Media sosial", "Tampaknya iklan dealer"),
            ("Honda beat karbu hitam emang ga ada obat", "", "Media sosial", "Kiriman biasa"),
            ("✅READY✅ BISMILLAH Type = Honda Beat led esp CBS pgm Fi all new Tahun =2021", "✓READY✓ Warna = Hitam Merah Kilometer= 10 r", "Media sosial", ""),
            ("2021 Honda Beat - Motorcycles & Scooters - Bekasi", "IDR6,500,000 Listed on Thursday", "Jual beli", ""),
            ("Honda Beat 2021", "dijual, diunggah 12 Des 2026", "Media sosial", "")):
            got = jl.golongan({"judul": judul, "ringkas": ringkas, "kelompok": kel}, hari)
            self.assertTrue(got.startswith(awal) and bool(got) == bool(awal), (judul, got))

    def test_tahun_di_judul_menentukan(self):
        h = hasil("2014 HONDA BEAT FI - Motorcycles", "Warna Hitam, Pajak Off 2021")
        self.assertEqual(jl.nilai_hasil(h, "x", jl.JENIS_BARANG, [MOTOR])["tingkat"], "Lemah")

    def test_tanggal_kejadian(self):
        from datetime import date
        for t in ("10-12-2026 sekitar 02.00", "10 Desember 2026", "2026-12-10"):
            self.assertEqual(jl.tanggal_kejadian(t), date(2026, 12, 10))
        for t in ("", None, "kemarin", "99-99-2026"):
            self.assertIsNone(jl.tanggal_kejadian(t))

    def test_bukti_kuat_tidak_pernah_digugurkan(self):
        """Plat yang sama persis tetap teratas, apa pun jenis halamannya."""
        h = hasil("Velg Beat terlengkap harga murah", "dp murah Aug 31, 2021 plat B 1234 XYZ")
        self.assertEqual(jl.nilai_hasil(h, "x", jl.JENIS_BARANG, [MOTOR])["tingkat"], "Sangat kuat")

    def test_kunci_ingatan(self):
        a = jl.kunci_ingatan(hasil("2021 Honda Beat", "Listed 3 days ago in Bekasi 12 likes", "https://www.x.id/item/1/?ref=a"))
        b = jl.kunci_ingatan(hasil("2021 Honda Beat", "Listed 2 weeks ago in Bekasi 90 likes", "https://x.id/item/1?ref=b"))
        self.assertEqual(a, b)
        self.assertNotEqual(a, jl.kunci_ingatan(hasil("2021 Honda Beat", "nego di Depok", "https://x.id/item/2")))
        self.assertEqual(len(jl.kunci_ingatan(hasil("a", "b", "https://search.brave.com/go/v1/z"))), 1)

    def test_susun_kasus(self):
        with tempfile.TemporaryDirectory() as d:
            g = inti.Gudang(d)
            self.assertEqual(jl.susun_kasus(g, list(jl.KELOMPOK)), ([], []))
            g.simpan("barang", {**MOTOR, "rangka": "MH1JM8110MK123456"})
            g.simpan("barang", {"nama": "Samsung A14", "imei": "490154203237518"})
            g.simpan("barang", {"nama": "Dompet", "status": "Sudah kembali"})
            g.simpan("nomor", {"nomor": "081234567890", "kaitan": "Nomor di iklan mencurigakan"})
            g.simpan("nomor", {"nomor": "081200000000", "kaitan": "Saksi"})
            tugas, kueri = jl.susun_kasus(g, list(jl.KELOMPOK), "Bekasi")
            g.tutup()
        nilai = [t[0] for t in tugas]
        self.assertEqual(nilai, ["Honda Beat 2021 Hitam", "B 1234 XYZ", "MH1JM8110MK123456", "Samsung A14", "490154203237518", "081234567890"])
        self.assertLessEqual(len(kueri), 40)
        self.assertEqual({k[3] for k in kueri[:6]}, set(range(6)))

    def test_ingat_dan_abaikan(self):
        with tempfile.TemporaryDirectory() as d:
            g = inti.Gudang(d)
            g.ingat(["a", "b"])
            g.abaikan(["a", "c"], True)
            g.ingat(["a"])
            self.assertEqual(g.kenal(), {"a": True, "b": False, "c": True})
            g.abaikan(["a"], False)
            self.assertFalse(g.kenal()["a"])
            g.tutup()

    def test_jejak(self):
        h = hasil("Jual Beat B 1234 XYZ", "wa +62 812-3456-7890 a@b.com", "https://www.instagram.com/toko_motor/")
        self.assertEqual(jl.jejak(h), [("Nomor HP", "081234567890"), ("Plat nomor", "B 1234 XYZ"), ("Email", "a@b.com"), ("Username", "@toko_motor")])
        self.assertEqual(jl.jejak(hasil("KM 1200 RPM", "tahun 2021", "https://www.instagram.com/p/abc/")), [])

    def test_platform(self):
        self.assertEqual(jl.nama_situs(hasil(url="https://www.facebook.com/marketplace/item/1/")), "Facebook Marketplace")
        self.assertEqual(jl.nama_situs(hasil("Beat | OLX.co.id", url="https://search.brave.com/go/v1/x")), "OLX")
        self.assertEqual(jl.nama_situs(hasil("Plat nomor - kody i mapa", url="https://search.brave.com/go/v1/x")), "Web")
        self.assertEqual(jl.nama_situs(hasil(url="https://palsu-olx.co.id/")), "palsu-olx.co.id")

    def test_kaitan(self):
        with tempfile.TemporaryDirectory() as d:
            g = inti.Gudang(d)
            g.simpan("barang", MOTOR)
            g.simpan("petunjuk", {"judul": "Iklan A", "uraian": "wa 0812 3456 7890"})
            self.assertEqual(jl.kaitan("081234567890", "Nomor HP", g), ["petunjuk “Iklan A”"])
            self.assertEqual(jl.kaitan("B 1234 XYZ", "Plat nomor", g), ["identitas barang “Honda Beat 2021”"])
            g.tutup()


if __name__ == "__main__":
    unittest.main()
