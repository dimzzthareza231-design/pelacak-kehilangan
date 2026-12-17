"""Pengenal jejak dan tautan pencarian sumber publik (OSINT). Tidak mengakses internet sendiri."""
import re
from urllib.parse import quote, quote_plus, urlsplit

import inti

JENIS = ["Nomor HP", "Plat nomor", "Username", "Nama / nama toko", "Email", "Nomor rekening",
         "Tautan / iklan", "IMEI", "Nomor rangka / mesin"]

# Huruf depan plat -> wilayah pendaftaran (bukan lokasi kendaraan saat ini).
WILAYAH = {
    "A": "Banten", "B": "Jakarta, Depok, Tangerang, Bekasi", "D": "Bandung, Cimahi", "E": "Cirebon, Indramayu, Majalengka, Kuningan",
    "F": "Bogor, Sukabumi, Cianjur", "G": "Pekalongan, Tegal, Brebes, Batang, Pemalang",
    "H": "Semarang, Salatiga, Kendal, Demak", "K": "Pati, Kudus, Jepara, Rembang, Blora, Grobogan",
    "L": "Surabaya", "M": "Madura", "N": "Malang, Pasuruan, Probolinggo, Lumajang, Batu",
    "P": "Jember, Banyuwangi, Bondowoso, Situbondo", "R": "Banyumas, Cilacap, Purbalingga, Banjarnegara",
    "S": "Bojonegoro, Tuban, Lamongan, Mojokerto, Jombang", "T": "Karawang, Purwakarta, Subang",
    "W": "Sidoarjo, Gresik", "Z": "Garut, Tasikmalaya, Sumedang, Ciamis, Banjar",
    "AA": "Kedu: Magelang, Purworejo, Kebumen, Temanggung, Wonosobo", "AB": "DI Yogyakarta",
    "AD": "Surakarta dan sekitarnya", "AE": "Madiun, Ngawi, Magetan, Ponorogo, Pacitan",
    "AG": "Kediri, Blitar, Tulungagung, Nganjuk, Trenggalek", "BA": "Sumatera Barat",
    "BB": "Sumatera Utara bagian barat", "BD": "Bengkulu", "BE": "Lampung", "BG": "Sumatera Selatan",
    "BH": "Jambi", "BK": "Sumatera Utara bagian timur", "BL": "Aceh", "BM": "Riau",
    "BN": "Kepulauan Bangka Belitung", "BP": "Kepulauan Riau", "DA": "Kalimantan Selatan",
    "DB": "Sulawesi Utara", "DD": "Sulawesi Selatan", "DE": "Maluku", "DG": "Maluku Utara", "DH": "NTT: Timor",
    "DK": "Bali", "DM": "Gorontalo", "DN": "Sulawesi Tengah", "DR": "Lombok", "DT": "Sulawesi Tenggara",
    "EA": "Sumbawa", "EB": "Flores", "ED": "Sumba", "KB": "Kalimantan Barat", "KH": "Kalimantan Tengah",
    "KT": "Kalimantan Timur", "KU": "Kalimantan Utara", "PA": "Papua", "PB": "Papua Barat",
}


def _sah(periksa, teks):
    try:
        return periksa(teks)
    except ValueError:
        return None


def kenali(teks):
    """Tebak jenis isian. Mengembalikan salah satu JENIS, atau None bila kosong."""
    t = (teks or "").strip()
    if not t:
        return None
    if re.match(r"https?://", t, re.I):
        return "Tautan / iklan"
    if re.fullmatch(r"[^@\s]+@[^@\s]+\.[A-Za-z]{2,}", t):
        return "Email"
    if _sah(inti.normal_telepon, t):
        return "Nomor HP"
    if _sah(inti.normal_imei, t):
        return "IMEI"
    if re.fullmatch(r"[\d\s.\-]+", t) and 8 <= len(re.sub(r"\D", "", t)) <= 18:
        return "Nomor rekening"
    if _sah(inti.normal_plat, t):
        return "Plat nomor"
    if re.fullmatch(r"(?=.*\d)(?=.*[A-Z])[A-Z0-9]{10,17}", t):
        return "Nomor rangka / mesin"
    if re.fullmatch(r"@?[A-Za-z0-9._]{3,32}", t):
        return "Username"
    return "Nama / nama toko"


def _google(kueri):
    return "https://www.google.com/search?q=" + quote_plus(kueri)


def telusuri(teks, jenis):
    """Kembalikan (nilai rapi, keterangan, [(label, url, perlu_disalin)]). ValueError bila isian salah."""
    t = (teks or "").strip()
    if not t:
        raise ValueError("Isi dulu yang ingin dicari.")
    fb = lambda q: "https://www.facebook.com/search/posts/?q=" + quote_plus(q)
    if jenis == "Nomor HP":
        n = inti.normal_telepon(t)
        ragam = [n, "+62" + n[1:], "62" + n[1:], f"{n[:4]}-{n[4:8]}-{n[8:]}", f"{n[:4]} {n[4:8]} {n[8:]}"]
        semua = " OR ".join(f'"{r}"' for r in ragam)
        return n, (f"Operator dari prefiks: {inti.operator(n)}. Nama di WhatsApp bisa diisi bebas, jadi bukan bukti identitas. "
                   "Cukup lihat profilnya, jangan kirim pesan."), [
            ("Google: semua format", _google(semua), False),
            ("Google: iklan jual beli", _google(f"({semua}) (site:olx.co.id OR site:facebook.com OR site:tokopedia.com)"), False),
            ("Cek laporan penipuan", "https://aduannomor.id", True),
            ("Cek sebagai e-wallet", "https://cekrekening.id", True),
            ("Profil WhatsApp", "https://wa.me/62" + n[1:], False),
            ("Facebook", fb(n), False)]
    if jenis == "Plat nomor":
        n = inti.normal_plat(t)
        rapat = n.replace(" ", "")
        kode = n.split()[0]
        return n, (f"Kode {kode}: terdaftar di wilayah {WILAYAH.get(kode, 'yang tidak dikenali')}. Ini tempat pendaftaran, "
                   "bukan lokasi motor. Pelaku sering mengganti plat, jadi cari juga nomor rangkanya."), [
            ("Google", _google(f'"{n}" OR "{rapat}"'), False),
            ("Facebook", fb(n), False),
            ("Facebook: tanpa spasi", fb(rapat), False)]
    if jenis == "Username":
        u = t.lstrip("@")
        if not re.fullmatch(r"[A-Za-z0-9._\-]{2,40}", u):
            raise ValueError("Username hanya berisi huruf, angka, titik, garis bawah, atau strip.")
        return "@" + u, ("Username yang sama di situs berbeda belum tentu milik orang yang sama. "
                         "Cocokkan foto, kota, dan barang yang dijual."), [
            ("Google", _google(f'"{u}"'), False),
            ("Facebook", f"https://www.facebook.com/{u}", False),
            ("Instagram", f"https://www.instagram.com/{u}/", False),
            ("TikTok", f"https://www.tiktok.com/@{u}", False),
            ("X / Twitter", f"https://x.com/{u}", False),
            ("Telegram", f"https://t.me/{u}", False),
            ("Tokopedia", f"https://www.tokopedia.com/{u}", False),
            ("Shopee", f"https://shopee.co.id/{u}", False)]
    if jenis == "Nama / nama toko":
        return t, "Banyak orang bernama sama. Anggap hasilnya petunjuk awal, bukan kesimpulan.", [
            ("Google", _google(f'"{t}"'), False),
            ("Google: jual beli", _google(f'"{t}" (jual OR dijual OR motor OR bekas)'), False),
            ("Facebook", fb(t), False)]
    if jenis == "Email":
        if not re.fullmatch(r"[^@\s]+@[^@\s]+\.[A-Za-z]{2,}", t):
            raise ValueError("Format email tidak dikenali.")
        return t, "Bagian sebelum @ sering dipakai juga sebagai username. Coba cari terpisah.", [
            ("Google", _google(f'"{t}"'), False),
            ("Google: bagian depan", _google(f'"{t.split("@")[0]}"'), False)]
    if jenis == "Nomor rekening":
        n = re.sub(r"[\s.\-]", "", t)
        if not re.fullmatch(r"\d{8,18}", n):
            raise ValueError("Nomor rekening harus 8–18 angka.")
        return n, "Bila pernah mentransfer uang, segera hubungi bank dan lapor ke IASC. Hasil bersih bukan jaminan aman.", [
            ("Cek rekening", "https://cekrekening.id", True),
            ("Lapor penipuan ke IASC", "https://iasc.ojk.go.id", False),
            ("Google", _google(f'"{n}"'), False)]
    if jenis == "Tautan / iklan":
        host = urlsplit(t).hostname if re.match(r"https?://", t, re.I) else None
        if not host:
            raise ValueError("Tautan harus lengkap dan diawali http:// atau https://.")
        hasil = [
            ("Buka tautan", t, False),
            ("Cari salinan lama", "https://web.archive.org/web/*/" + t, False),
            ("Arsipkan (terbuka untuk umum)", "https://web.archive.org/save/" + t, False),
            ("Google", _google(f'"{t}"'), False),
            ("Pemilik domain", "https://lookup.icann.org/en/lookup?name=" + quote(host), False)]
        if re.search(r"\.(jpe?g|png|webp)(\?|$)", t, re.I):
            hasil.insert(1, ("Cari gambar serupa", "https://lens.google.com/uploadbyurl?url=" + quote(t, safe=""), False))
        return t, f"Situs: {host}. Iklan bisa dihapus kapan saja, jadi ambil tangkapan layarnya sekarang.", hasil
    if jenis == "IMEI":
        n = inti.normal_imei(t)
        return n, "IMEI jarang muncul di internet. Yang bisa melacaknya adalah polisi lewat operator.", [
            ("Google", _google(f'"{n}"'), False)]
    n = inti.normal_seri(t)
    return n, "Nomor ini bukti terkuat. Bila muncul di iklan, segera simpan buktinya dan hubungi penyidik.", [
        ("Google", _google(f'"{n}"'), False), ("Facebook", fb(n), False)]


SITUS_FOTO = [("Google Lens", "https://www.google.com/imghp"), ("Yandex Images", "https://yandex.com/images/"),
              ("TinEye", "https://tineye.com")]


def baca_foto(path):
    """Ambil waktu, perangkat, dan GPS dari EXIF. Mengembalikan (daftar (label, nilai), 'lat,lon' atau None)."""
    from PIL import Image
    with Image.open(path) as im:
        exif, info = im.getexif(), [("Ukuran", f"{im.width} × {im.height}")]
        # TIFF baru dibaca saat diminta, jadi ambil selagi berkasnya masih terbuka.
        rinci, gps = exif.get_ifd(0x8769), exif.get_ifd(0x8825)
    bersih = lambda v: str(v or "").replace("\x00", "").strip()
    alat = " ".join(x for x in (bersih(exif.get(271)), bersih(exif.get(272))) if x)
    for nama, nilai in (("Waktu foto", bersih(rinci.get(36867) or exif.get(306))), ("Perangkat", alat),
                        ("Aplikasi", bersih(exif.get(305)))):
        if nilai:
            info.append((nama, nilai))
    titik = None
    try:
        sudut = []
        for arah, nilai, maks in ((1, 2, 90), (3, 4, 180)):
            d, m, s = (float(x) for x in gps[nilai])
            a = d + m / 60 + s / 3600
            if not 0 <= a <= maks:
                raise ValueError
            sudut.append(-a if bersih(gps.get(arah)).upper() in ("S", "W") else a)
        if sudut != [0, 0]:
            titik = f"{sudut[0]:.6f},{sudut[1]:.6f}"
            info.append(("Lokasi GPS", titik))
    except (KeyError, TypeError, ValueError, ZeroDivisionError):
        pass
    return info, titik
