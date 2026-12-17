"""Versi aplikasi dan pemeriksaan pembaruan. Internet hanya dihubungi saat pengguna memintanya."""

VERSI = "1.1.0"
REPO = "dimzzthareza231-design/pelacak-kehilangan"
HALAMAN_RILIS = f"https://github.com/{REPO}/releases/latest"


def angka(teks):
    """'v1.10.2' menjadi (1, 10, 2) supaya 1.10 dianggap lebih baru dari 1.9."""
    import re
    return tuple(int(x) for x in re.findall(r"\d+", teks or "")[:3])


def terbaru():
    """Versi rilis terakhir di GitHub, misalnya '1.2.0'. OSError bila tidak bisa dihubungi."""
    import json
    import urllib.request
    minta = urllib.request.Request(f"https://api.github.com/repos/{REPO}/releases/latest",
                                   headers={"User-Agent": "PelacakKehilangan", "Accept": "application/vnd.github+json"})
    with urllib.request.urlopen(minta, timeout=15) as r:
        return json.load(r)["tag_name"].lstrip("v")
