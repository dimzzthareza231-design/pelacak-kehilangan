import os
import tempfile
import unittest
import zipfile
from pathlib import Path
from unittest import mock

import inti

MOTOR = {"nama": "Honda Beat 2021", "warna": "Hitam", "plat": "B 1234 XYZ",
         "rangka": "MH1JM8110MK123456", "nilai": 14_000_000}


class UjiNomor(unittest.TestCase):
    def test_telepon(self):
        for t in ("+62 812-3456-7890", "6281234567890", "081234567890", "81234567890"):
            self.assertEqual(inti.normal_telepon(t), "081234567890")
        self.assertEqual(inti.operator("081234567890"), "Telkomsel")
        for t in ("", "0211234567", "0812abc", "0812"):
            with self.assertRaises(ValueError):
                inti.normal_telepon(t)

    def test_imei(self):
        self.assertEqual(inti.normal_imei("49-015420-323751-8"), "490154203237518")
        for t in ("490154203237519", "12345"):
            with self.assertRaises(ValueError):
                inti.normal_imei(t)

    def test_plat(self):
        self.assertEqual(inti.normal_plat("b1234xyz"), "B 1234 XYZ")
        with self.assertRaises(ValueError):
            inti.normal_plat("1234")

    def test_rupiah(self):
        for t, n in (("15jt", 15_000_000), ("1,5 juta", 1_500_000), ("Rp 15.000.000", 15_000_000),
                     ("500rb", 500_000), ("", 0), ("750000", 750_000)):
            self.assertEqual(inti.baca_rupiah(t), n)
        for t in ("banyak", "15.00"):
            with self.assertRaises(ValueError):
                inti.baca_rupiah(t)


class UjiIklan(unittest.TestCase):
    def test_tingkat(self):
        self.assertEqual(inti.cocokkan_iklan("dijual plat b-1234-xyz", MOTOR)[0], "Sangat kuat")
        self.assertEqual(inti.cocokkan_iklan("Honda Beat hitam stnk only", MOTOR, 4_000_000)[0], "Perlu dicek")
        self.assertEqual(inti.cocokkan_iklan("Yamaha Nmax putih", MOTOR)[0], "Lemah")

    def test_plat_tidak_cocok_sebagian(self):
        for t in ("AB 1234 XYZ", "B 1234 XYZA", "B 12345 XYZ"):
            self.assertNotEqual(inti.cocokkan_iklan(t, MOTOR)[0], "Sangat kuat")


class UjiGudang(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.g = inti.Gudang(Path(self.tmp.name) / "data")

    def tearDown(self):
        self.g.tutup()
        self.tmp.cleanup()

    def test_simpan_ubah_hapus(self):
        i = self.g.simpan("barang", MOTOR)
        self.g.simpan("barang", {**MOTOR, "id": i, "warna": "Merah"})
        self.assertEqual([b["warna"] for b in self.g.daftar("barang")], ["Merah"])
        self.g.hapus("nomor", i)
        self.assertEqual(len(self.g.daftar("barang")), 1)
        self.g.hapus("barang", i)
        self.assertEqual(self.g.daftar("barang"), [])

    def test_bukti_dan_cadangan(self):
        asal = Path(self.tmp.name) / "foto.jpg"
        asal.write_bytes(b"isi")
        l = self.g.lampirkan(asal)
        self.assertEqual((self.g.bukti / l["berkas"]).read_bytes(), b"isi")
        z = Path(self.tmp.name) / "c.zip"
        self.g.cadangkan(z)
        with zipfile.ZipFile(z) as f:
            self.assertEqual(set(f.namelist()), {"data.db", "bukti/" + l["berkas"]})

    def test_pulihkan(self):
        foto = Path(self.tmp.name) / ("f" * 150 + ".jpg")
        foto.write_bytes(b"isi")
        l = self.g.lampirkan(foto)
        self.g.simpan("barang", MOTOR)
        self.g.atur("kejadian", {"kota": "Bekasi"})
        z = Path(self.tmp.name) / "c.zip"
        self.g.cadangkan(z)
        baru = inti.Gudang(Path(self.tmp.name) / "lain")
        baru.simpan("barang", {"nama": "Data lain"})
        pengaman = baru.pulihkan(z)
        self.assertEqual([b["nama"] for b in baru.daftar("barang")], [MOTOR["nama"]])
        self.assertEqual(baru.ambil("kejadian"), {"kota": "Bekasi"})
        self.assertEqual((baru.bukti / l["berkas"]).read_bytes(), b"isi")
        baru.pulihkan(pengaman)  # kembali ke data sebelum pemulihan
        self.assertEqual([b["nama"] for b in baru.daftar("barang")], ["Data lain"])
        self.assertEqual(baru.kenal(), {})
        baru.tutup()

    def test_pulihkan_menolak_berkas_salah(self):
        self.g.simpan("barang", MOTOR)
        bukan_zip, asing, jahat = (Path(self.tmp.name) / n for n in ("a.zip", "b.zip", "d.zip"))
        bukan_zip.write_bytes(b"bukan zip")
        with zipfile.ZipFile(asing, "w") as f:
            f.writestr("data.db", "bukan database")
        self.g.cadangkan(jahat)
        with zipfile.ZipFile(jahat, "a") as f:
            f.writestr("bukti/../../keluar.txt", "x")
        for f in (bukan_zip, asing):
            with self.assertRaises(ValueError):
                self.g.pulihkan(f)
            self.assertEqual(len(self.g.daftar("barang")), 1)
        self.g.pulihkan(jahat)
        self.assertFalse((Path(self.tmp.name) / "keluar.txt").exists())
        self.assertFalse((self.g.folder / "keluar.txt").exists())

    def test_data_rusak_disisihkan(self):
        with mock.patch.dict(os.environ, PELACAK_DATA=self.tmp.name):
            (Path(self.tmp.name) / "data.db").write_bytes(b"rusak " * 900)
            with self.assertRaises(inti.DataRusak):
                inti.Gudang()
            simpan = inti.sisihkan_data_rusak()
            self.assertEqual(simpan.read_bytes(), b"rusak " * 900)
            inti.Gudang().tutup()

    def test_salinan_otomatis(self):
        self.assertIsNone(self.g.salin_otomatis())  # data kosong tidak disalin
        self.g.simpan("barang", MOTOR)
        tujuan = inti.folder_salinan(self.g.folder)
        tujuan.mkdir()
        for i in range(10, 20):
            (tujuan / f"data 2020-01-{i}.db").write_bytes(b"lama")
        berkas = self.g.salin_otomatis()
        semua = inti.daftar_salinan(self.g.folder)
        self.assertEqual((semua[0], len(semua)), (berkas, 7))
        with mock.patch.dict(os.environ, PELACAK_DATA=str(Path(self.tmp.name) / "baru")):
            inti.folder_data().mkdir()
            inti.pakai_salinan(berkas)
            g = inti.Gudang()
            self.assertEqual(g.daftar("barang")[0]["nama"], MOTOR["nama"])
            g.tutup()

    def test_keutuhan_bukti(self):
        asal = Path(self.tmp.name) / "a.txt"
        asal.write_bytes(b"isi")
        l = self.g.lampirkan(asal)
        self.assertEqual(self.g.keadaan_lampiran(l), "utuh")
        self.g.simpan("petunjuk", {"judul": "P", "lampiran": [l]})
        (self.g.bukti / l["berkas"]).write_bytes(b"diubah")
        self.assertEqual(self.g.keadaan_lampiran(l), "berubah")
        self.assertIn("isinya berubah", inti.html_berkas(self.g))
        (self.g.bukti / l["berkas"]).unlink()
        self.assertEqual(self.g.keadaan_lampiran(l), "hilang")
        self.assertIn("tidak ditemukan", inti.html_berkas(self.g))

    def test_ukuran_foto(self):
        from PIL import Image
        for ukuran, harap in (((4000, 500), "width='600'"), ((800, 600), "height='260'"), ((500, 4000), "height='260'")):
            p = Path(self.tmp.name) / "f.png"
            Image.new("RGB", ukuran).save(p)
            self.assertEqual(inti._ukuran(p), harap)
        p.write_bytes(b"rusak")
        self.assertEqual(inti._ukuran(p), "height='260'")

    def test_dokumen(self):
        self.g.simpan("barang", {**MOTOR, "ciri": "<b>lecet</b>"})
        self.g.atur("kejadian", {"nama": "Uji"})
        h = inti.html_berkas(self.g)
        self.assertIn("Rp14.000.000", h)
        self.assertIn("&lt;b&gt;lecet", h)
        s = inti.html_selebaran(self.g, self.g.daftar("barang")[0], "0812")
        self.assertNotIn(MOTOR["rangka"], s)


if __name__ == "__main__":
    unittest.main()
