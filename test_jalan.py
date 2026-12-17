"""Tes komponen interaktif, tanpa layar dan tanpa internet."""
import os
import tempfile
import unittest
from datetime import datetime
from unittest import mock

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from PyQt6.QtCore import QPoint, Qt
from PyQt6.QtTest import QTest

import aplikasi as a
import inti
import jalan

APP = a.QApplication.instance() or a.siapkan_aplikasi()


class UjiWaktu(unittest.TestCase):
    def test_waktu_hilang(self):
        for teks, harap in (("10-12-2026 sekitar 02.00", datetime(2026, 12, 10, 2, 0)),
                            ("10-12-2026 pukul 23:45", datetime(2026, 12, 10, 23, 45)),
                            ("10-12-2026", datetime(2026, 12, 10)),
                            ("kemarin malam", None), ("", None), (None, None)):
            self.assertEqual(jalan.waktu_hilang(teks), harap, teks)

    def test_lama(self):
        self.assertEqual(jalan.lama(datetime(2026, 12, 10, 2), datetime(2026, 12, 11, 3, 4, 5)), "1 hari 01:04:05")
        self.assertEqual(jalan.lama(datetime(2027, 1, 1), datetime(2026, 1, 1)), "0 hari 00:00:00")


class UjiInteraksi(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.g = inti.Gudang(self.tmp.name)
        self.addCleanup(self.g.tutup)
        self.g.simpan("barang", {"jenis": "Sepeda motor", "nama": "Honda Beat 2021", "plat": "B 1234 XYZ", "status": "Masih dicari"})
        self.g.simpan("petunjuk", {"judul": "Terlihat di pasar", "waktu": "2026-12-12 10:00", "lokasi": "Bekasi"})
        self.g.simpan("petunjuk", {"judul": "Tanpa waktu", "waktu": ""})
        self.j = a.Jendela(self.g)
        self.addCleanup(self.j.close)
        self.j.resize(1200, 820)
        self.j.show()
        APP.processEvents()
        self.h = dict(self.j.halaman)

    def test_patok_memilih_dan_menandai(self):
        r = self.h["Ringkasan"]
        titik = QPoint(int(r.jalan.x_patok(6)), 60)
        QTest.mouseClick(r.jalan, Qt.MouseButton.LeftButton, pos=titik)
        self.assertEqual(r.terpilih(), "cctv")
        self.assertEqual(r.bantuan.text(), "Buat surat CCTV")
        self.assertEqual(self.g.ambil("langkah", []), [])  # memilih saja tidak menandai
        r.aksi_langkah.click()
        self.assertEqual(self.g.ambil("langkah"), ["cctv"])
        self.assertEqual(r.terpilih(), "lapor")
        QTest.keyClick(r.jalan, Qt.Key.Key_Right)
        QTest.keyClick(r.jalan, Qt.Key.Key_Space)
        self.assertEqual(self.g.ambil("langkah"), ["dokumen", "cctv"])

    def test_bantuan_membuka_halaman(self):
        r = self.h["Ringkasan"]
        r.pilih_langkah(6)
        r.bantu()
        self.assertIs(self.j.tumpuk.currentWidget().widget(), self.h["CCTV publik"])

    def test_palet_menemukan_plat_dan_membuka_barisnya(self):
        self.j.buka_palet()
        self.j.palet.ketik.setText("b1234")
        self.assertEqual(self.j.palet.isi_daftar[0][0], "Honda Beat 2021")
        self.j.palet.jalankan()
        self.assertEqual(self.h["Barang hilang"].terpilih()["plat"], "B 1234 XYZ")

    def test_palet_mencari_di_internet(self):
        self.j.buka_palet()
        self.j.palet.ketik.setText("Beat bekas")
        judul = [x[0] for x in self.j.palet.isi_daftar]
        self.assertIn("Cari “Beat bekas” di internet", judul)
        with mock.patch.object(self.j, "cari_internet") as m:
            self.j.palet.daftar.setCurrentRow(judul.index("Cari “Beat bekas” di internet"))
            self.j.palet.jalankan()
        m.assert_called_once_with("Beat bekas", "Barang")

    def test_linimasa_memilih_petunjuk(self):
        self.j.buka_halaman("Petunjuk")
        APP.processEvents()
        h = self.h["Petunjuk"]
        (x, y, i, d), = h.linimasa.posisi()  # yang tanpa waktu tidak digambar
        QTest.mouseClick(h.linimasa, Qt.MouseButton.LeftButton, pos=QPoint(int(x), int(y)))
        self.assertEqual(h.terpilih()["judul"], "Terlihat di pasar")


if __name__ == "__main__":
    unittest.main()
