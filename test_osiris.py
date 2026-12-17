import os
import tempfile
import unittest
from pathlib import Path
from unittest import mock

import osiris


class UjiOsiris(unittest.TestCase):
    def test_hanya_tampilan_dikenal(self):
        with mock.patch("subprocess.Popen") as p:
            with self.assertRaises(ValueError):
                osiris.luncurkan("https://situs-lain.com")
            p.assert_not_called()
            osiris.luncurkan("cctv")
            self.assertEqual(p.call_args[0][0][-2:], ["--osiris", "cctv"])
        self.assertTrue(all(u.startswith(osiris.SITUS) for _, u in osiris.TAMPILAN.values()))

    def test_cadangan_browser(self):
        with tempfile.TemporaryDirectory() as d, mock.patch.dict(os.environ, PELACAK_DATA=d), \
                mock.patch.dict("sys.modules", webview=None), mock.patch("webbrowser.open") as b:
            osiris.jendela("cctv")
            b.assert_called_once_with(osiris.TAMPILAN["cctv"][1])
            self.assertIn("ImportError", Path(d, "galat-osiris.txt").read_text(encoding="utf-8").replace("ModuleNotFoundError", "ImportError"))


if __name__ == "__main__":
    unittest.main()
