import tempfile
import unittest
from urllib.parse import urlsplit

import cctv
import inti


class UjiCctv(unittest.TestCase):
    def test_hanya_situs_pemerintah_dan_unik(self):
        url = [p[2] for p in cctv.PORTAL]
        self.assertEqual(len(url), len(set(url)))
        for u in url:
            self.assertEqual(urlsplit(u).scheme, "https")
            self.assertTrue(urlsplit(u).hostname.endswith(".go.id"), u)

    def test_cari(self):
        self.assertEqual([p[1] for p in cctv.cari("kota bekasi")], ["Kota Bekasi"])
        self.assertEqual(len(cctv.cari("")), len(cctv.PORTAL))
        self.assertEqual(cctv.cari("zzz"), [])

    def test_surat(self):
        with tempfile.TemporaryDirectory() as d:
            g = inti.Gudang(d)
            g.atur("kejadian", {"nama": "A <b>"})
            h = cctv.html_surat(g, "Toko", "", "02.00–03.00")
            g.tutup()
        self.assertIn("A &lt;b&gt;", h)
        self.assertIn("02.00–03.00", h)


if __name__ == "__main__":
    unittest.main()
