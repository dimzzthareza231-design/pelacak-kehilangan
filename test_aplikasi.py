"""Tes tampilan tanpa layar dan tanpa internet."""
import json
import os
import tempfile
import unittest
from datetime import datetime
from pathlib import Path
from unittest import mock

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

import aplikasi as a
import inti
import versi

APP = a.siapkan_aplikasi()
MOTOR = {"jenis": "Sepeda motor", "nama": "Honda Beat 2021", "warna": "Hitam", "plat": "B 1234 XYZ", "nilai": 14_000_000,
         "status": "Masih dicari"}


def iklan(judul, i, tugas=0):
    return json.dumps({"judul": judul, "url": f"https://x.id/{i}", "ringkas": "Bekasi, dijual", "kelompok": "Jual beli", "situs": "",
                       "mesin": "uji", "tugas": tugas})


class UjiTampilan(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.g = inti.Gudang(self.tmp.name)
        self.j = a.Jendela(self.g)
        self.j.show()
        self.addCleanup(self.tmp.cleanup)
        self.addCleanup(self.g.tutup)
        self.addCleanup(self.j.close)

    def halaman(self, nama):
        self.j.buka_halaman(nama)
        return dict(self.j.halaman)[nama]

    def test_semua_halaman_terbuka(self):
        self.g.simpan("barang", MOTOR)
        for nama, h in self.j.halaman:
            self.assertIs(self.halaman(nama), h)
            self.assertIs(self.j.tumpuk.currentWidget().widget(), h)

    def test_formulir_memeriksa_dan_merapikan(self):
        d = a.DialogCatatan(self.j, "x", a.KOLOM_BARANG, {}, self.g)
        with self.assertRaisesRegex(ValueError, "Wajib"):
            d.formulir.nilai()
        d.formulir.medan["nama"].setText("Beat")
        d.formulir.medan["plat"].setText("b1234xyz")
        d.formulir.medan["nilai"].setText("12jt")
        hasil = d.formulir.nilai()
        self.assertEqual((hasil["plat"], hasil["nilai"]), ("B 1234 XYZ", 12_000_000))

    def test_kolom_mengikuti_jenis(self):
        f = a.DialogCatatan(self.j, "x", a.KOLOM_BARANG, {"jenis": "HP"}, self.g).formulir
        self.assertFalse(f.tata_form.isRowVisible(f.medan["plat"]))
        self.assertTrue(f.tata_form.isRowVisible(f.medan["imei"]))

    def test_data_kejadian_hanya_ditulis_bila_berubah(self):
        h = self.halaman("Berkas laporan")
        self.g.atur("kejadian", {"kota": "Depok"})  # ditulis dari tempat lain setelah jendela terbuka
        h.simpan()
        self.assertEqual(self.g.ambil("kejadian"), {"kota": "Depok"})
        h.formulir.medan["kota"].setText("Bekasi")
        h.simpan()
        self.assertEqual(self.g.ambil("kejadian")["kota"], "Bekasi")

    def jalankan(self, judul, lengkap=True):
        h = self.halaman("Cari internet")
        with mock.patch.object(a.alat, "lokasi", return_value=Path("x")), mock.patch.object(a.threading, "Thread"):
            h.isi("Honda Beat 2021 Hitam", "Barang")
            h.cari()
        for i, t in enumerate(judul):
            h.terima(iklan(t, t.replace(" ", "-")))
        h.terima('{"langkah": "brave", "jumlah": 1, "sampai": 1}')
        if not lengkap:
            h.terima('{"berhenti": "brave", "sebab": ""}')
        h.selesai("")
        return h

    def test_hasil_internet_diurutkan_disaring_dan_diingat(self):
        self.g.simpan("barang", MOTOR)
        h = self.jalankan(["Resep rendang", "Honda Beat 2021 hitam", "Beat plat B 1234 XYZ"])
        self.assertEqual([x["tingkat"] for x in h.hasil], ["Sangat kuat", "Perlu dicek", "Lemah"])
        self.assertFalse(any(x["baru"] for x in h.hasil))
        h.pilih_tampil.setCurrentIndex(1)
        h.isi_tabel()
        self.assertEqual(len(h.tampil), 2)
        h.tabel.selectRow(0)
        h.abaikan()
        self.assertEqual(len(h.tampil), 1)
        h = self.jalankan(["Honda Beat 2021 hitam", "Iklan lain sama sekali"])
        self.assertEqual({x["judul"]: x["baru"] for x in h.hasil}, {"Honda Beat 2021 hitam": False, "Iklan lain sama sekali": True})
        lain = a.Jendela(self.g)
        lain.buka_halaman("Cari internet")
        self.assertEqual(len(dict(lain.halaman)["Cari internet"].hasil), 2)
        lain.close()

    def test_pencarian_terputus_tidak_jadi_pembanding(self):
        h = self.jalankan(["Iklan A"], lengkap=False)
        self.assertIn("belum lengkap", h.status.text())
        self.assertFalse(self.jalankan(["Iklan B"]).hasil[0]["baru"])

    def test_ringkasan_mengingatkan_pencarian(self):
        self.g.simpan("barang", MOTOR)
        self.g.atur("cari_terakhir", {"waktu": "2020-01-01 10:00", "layak": 3})
        h = self.halaman("Ringkasan")
        h.segarkan()
        self.assertEqual(h.angka["layak"].text(), "3")
        self.assertIn("hari lalu", h.angka["cari"].text())
        kini = datetime(2026, 12, 17)
        for t, harap in (("2026-12-17 01:00", "Hari ini"), ("2026-12-16 23:59", "Kemarin"), ("2026-12-12 01:00", "5 hari lalu"), (None, "Belum")):
            self.assertEqual(a.sejak(t, kini), harap)

    def test_keluaran_pemindai_aman(self):
        self.assertNotIn("<script>", a.jadi_tautan("<script>x</script> https://a.id/?b=1&c=2"))

    def test_pdf_dengan_foto_besar(self):
        from PIL import Image
        foto = Path(self.tmp.name) / "besar.jpg"
        Image.effect_noise((4000, 3000), 60).convert("RGB").save(foto, quality=90)
        self.g.simpan("barang", {**MOTOR, "lampiran": [self.g.lampirkan(foto)]})
        pdf = Path(self.tmp.name) / "r.pdf"
        self.assertTrue(a.cetak_pdf(inti.html_berkas(self.g), str(pdf)))
        self.assertGreater(pdf.stat().st_size, 50_000)  # fotonya benar-benar masuk
        self.assertLess(pdf.stat().st_size, 5_000_000)

    def test_pembaruan(self):
        self.assertLess(versi.angka("v1.9.0"), versi.angka("1.10.0"))
        for jawaban, judul in (("", "Belum bisa diperiksa"), (versi.VERSI, "Sudah terbaru"), ("0.0.1", "Sudah terbaru")):
            with mock.patch.object(a.QMessageBox, "information") as m:
                self.j.hasil_pembaruan(jawaban)
                self.assertEqual(m.call_args[0][1], judul)

    def test_galat_tak_terduga_dicatat(self):
        with mock.patch.dict(os.environ, PELACAK_DATA=self.tmp.name):
            try:
                1 / 0
            except ZeroDivisionError as e:
                berkas = a.catat_galat(type(e), e, e.__traceback__)
        self.assertIn("ZeroDivisionError", berkas.read_text(encoding="utf-8"))


if __name__ == "__main__":
    unittest.main()
