import os
import sys
import tempfile
import threading
import time
import unittest
from pathlib import Path
from unittest import mock

import alat


class UjiAlat(unittest.TestCase):
    def test_perintah_aman(self):
        with mock.patch.object(alat, "lokasi", return_value=Path("x.exe")):
            self.assertIn("-NP", alat.perintah("Holehe", "a@b.com", Path(".")))
            self.assertEqual(alat.perintah("PhoneInfoga", "081234567890", Path("."))[-1], "+6281234567890")
            self.assertEqual(alat.perintah("Ignorant", "081234567890", Path("."))[-2:], ["62", "81234567890"])
            for n in alat.ALAT:
                with self.assertRaises(ValueError):
                    alat.perintah(n, "--help", Path("."))

    def test_keluaran_disaring(self):
        self.assertIsNone(alat.bersihkan("[+] xvideos.com"))
        self.assertIsNone(alat.bersihkan("For BTC Donations : 1FHD"))
        self.assertEqual(alat.bersihkan("\x1b[32m[+] spotify.com\x1b[0m\n"), "[+] spotify.com")

    def test_hentikan_proses(self):
        p = alat.Pekerja(lambda b: None)
        threading.Timer(1, p.hentikan).start()
        mulai = time.time()
        with self.assertRaises(alat.Dibatalkan):
            p._jalankan([sys.executable, "-c", "import time;time.sleep(60)"], ".")
        self.assertLess(time.time() - mulai, 20)

    def test_checksum_salah_ditolak(self):
        with tempfile.TemporaryDirectory() as d, mock.patch.dict(os.environ, PELACAK_DATA=d):
            palsu = Path(d) / "palsu.zip"
            palsu.write_bytes(b"bukan rilis resmi")
            with mock.patch.dict(alat.ALAT["ExifTool"], url=palsu.as_uri()):
                with self.assertRaisesRegex(RuntimeError, "Checksum"):
                    alat.Pekerja(lambda b: None).pasang("ExifTool")
            self.assertFalse(alat.folder("ExifTool").exists())


if __name__ == "__main__":
    unittest.main()
