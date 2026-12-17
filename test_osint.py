import tempfile
import unittest
from pathlib import Path

from PIL import Image

import osint


class UjiOsint(unittest.TestCase):
    def test_kenali(self):
        for teks, jenis in {
            "+62 812-3456-7890": "Nomor HP", "b1234xyz": "Plat nomor", "@toko_motor": "Username",
            "Toko Motor Jaya": "Nama / nama toko", "a.b@contoh.com": "Email", "1234567890": "Nomor rekening",
            "https://olx.co.id/item/1": "Tautan / iklan", "490154203237518": "IMEI",
            "MH1JM8110MK123456": "Nomor rangka / mesin", "  ": None,
        }.items():
            self.assertEqual(osint.kenali(teks), jenis, teks)

    def test_semua_jenis_memberi_tautan_aman(self):
        contoh = ["081234567890", "B 1234 XYZ", "@toko", "Toko A & B", "a@b.com", "1234567890",
                  "https://x.com/a.jpg?x=1&y=2", "490154203237518", "MH1JM8110MK123456"]
        for jenis, teks in zip(osint.JENIS, contoh):
            _, ket, tautan = osint.telusuri(teks, jenis)
            self.assertTrue(ket and tautan)
            self.assertTrue(all(u.startswith("https://") and " " not in u for _, u, _ in tautan), jenis)

    def test_isian_salah(self):
        for teks, jenis in (("", "Username"), ("a/b", "Username"), ("javascript:1", "Tautan / iklan"), ("12", "Nomor HP")):
            with self.assertRaises(ValueError):
                osint.telusuri(teks, jenis)

    def test_wilayah_plat(self):
        self.assertIn("Yogyakarta", osint.telusuri("AB 1 A", "Plat nomor")[1])

    def test_foto(self):
        with tempfile.TemporaryDirectory() as d:
            e = Image.Exif()
            e[272] = "HP Uji"
            e.get_ifd(0x8769)[36867] = "2026:12:10 02:00:00"
            e.get_ifd(0x8825).update({1: "S", 2: (6.0, 12.0, 0.0), 3: "E", 4: (106.0, 48.0, 0.0)})
            for jenis in ("png", "webp", "jpg"):
                p = Path(d) / f"a.{jenis}"
                Image.new("RGB", (20, 10)).save(p, exif=e)
                info, titik = osint.baca_foto(p)
                self.assertEqual(titik, "-6.200000,106.800000", jenis)
                self.assertEqual(dict(info)["Waktu foto"], "2026:12:10 02:00:00", jenis)
            Image.new("RGB", (20, 10)).save(p)
            self.assertEqual(osint.baca_foto(p), ([("Ukuran", "20 × 10")], None))


if __name__ == "__main__":
    unittest.main()
