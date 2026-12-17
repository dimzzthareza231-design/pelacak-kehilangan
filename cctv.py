"""Portal CCTV publik milik pemerintah. Hanya situs resmi yang memang dibuka untuk umum."""
import inti

# (provinsi, wilayah, url). Semua merespons saat diperiksa 15-12-2026.
PORTAL = [
    ("Sumatera Utara", "Kab. Asahan", "https://cctv.asahankab.go.id"),
    ("Sumatera Barat", "Kota Padang", "https://streamcctv.padang.go.id/"),
    ("Sumatera Barat", "Kota Bukittinggi", "https://cctv.bukittinggikota.go.id/"),
    ("Sumatera Barat", "Kota Payakumbuh", "https://kominfo.payakumbuhkota.go.id/cctv-live"),
    ("Riau", "Kota Pekanbaru", "https://cctv.pekanbaru.go.id/cam"),
    ("Sumatera Selatan", "Kota Palembang", "https://cctv.palembang.go.id"),
    ("Banten", "Provinsi Banten", "https://cctv.bantenprov.go.id/home"),
    ("Banten", "Kab. Tangerang", "https://cctv-dishub.tangerangkab.go.id/cctv"),
    ("Banten", "Kota Serang", "https://cctv.serangkota.go.id/"),
    ("Jawa Barat", "Kota Bekasi", "https://dishub.bekasikota.go.id/id/cctv"),
    ("Jawa Barat", "Kota Bogor", "https://bsw.kotabogor.go.id/cctv"),
    ("Jawa Barat", "Kota Bandung", "https://atcs-dishub.bandung.go.id"),
    ("Jawa Barat", "Kab. Bandung", "https://dishub.bandungkab.go.id/cctv"),
    ("Jawa Barat", "Kab. Cianjur", "https://atcs.cianjurkab.go.id/"),
    ("Jawa Barat", "Kab. Sukabumi", "https://cctv-dishub.sukabumikab.go.id/"),
    ("Jawa Barat", "Kab. Sumedang", "https://atcs.sumedangkab.go.id/"),
    ("Jawa Barat", "Kab. Indramayu", "https://cctv.indramayukab.go.id"),
    ("Jawa Barat", "Kab. Ciamis", "https://atcs.ciamiskab.go.id/"),
    ("Jawa Barat", "Kota Tasikmalaya", "https://atcs.tasikmalayakota.go.id/"),
    ("Jawa Barat", "Kota Banjar", "https://atcs.banjarkota.go.id/"),
    ("Jawa Tengah", "Terminal tipe B se-Jawa Tengah", "https://perhubungan.jatengprov.go.id/cctv"),
    ("Jawa Tengah", "Kota Semarang", "https://pantausemar.semarangkota.go.id"),
    ("Jawa Tengah", "Kota Semarang (lalu lintas)", "https://lalin.dishub.semarangkota.go.id"),
    ("Jawa Tengah", "Kota Surakarta (Solo)", "https://ccroom-dishub.surakarta.go.id/"),
    ("Jawa Tengah", "Kota Salatiga", "https://cctv.salatiga.go.id/"),
    ("Jawa Tengah", "Kota Magelang", "https://cctv.magelangkota.go.id"),
    ("Jawa Tengah", "Kab. Magelang", "https://cctv.dishub.magelangkab.go.id/live"),
    ("Jawa Tengah", "Kab. Banyumas (Purwokerto)", "https://atcs.banyumaskab.go.id/"),
    ("Jawa Tengah", "Kab. Boyolali", "https://pantau.boyolali.go.id/"),
    ("Jawa Tengah", "Kab. Jepara", "https://samudra.jepara.go.id/cctv"),
    ("Jawa Tengah", "Kab. Kebumen", "https://cctv.kebumenkab.go.id/"),
    ("Jawa Tengah", "Kab. Rembang", "https://cctv.rembangkab.go.id/"),
    ("Jawa Tengah", "Kab. Sukoharjo", "https://cctv-dishub.sukoharjokab.go.id"),
    ("Jawa Tengah", "Kab. Wonosobo", "https://cctv.wonosobokab.go.id/"),
    ("DI Yogyakarta", "Kota Yogyakarta", "https://cctv.jogjakota.go.id/"),
    ("DI Yogyakarta", "Kab. Bantul", "https://bantulkab.go.id/cctv.html"),
    ("Jawa Timur", "Kota Malang", "https://cctv.malangkota.go.id/sebaran-cctv"),
    ("Jawa Timur", "Kab. Sidoarjo", "https://pantaulalindishub.sidoarjokab.go.id/"),
    ("Jawa Timur", "Kab. Gresik", "https://cctvkanjeng.gresikkab.go.id/"),
    ("Jawa Timur", "Kab. Mojokerto", "https://dishubcctv.mojokertokab.go.id/"),
    ("Jawa Timur", "Kab. Bondowoso", "https://dishub.bondowosokab.go.id/cctv"),
    ("Jawa Timur", "Kab. Sampang", "https://sampangkab.go.id/cctv"),
    ("Jawa Timur", "Kota Kediri", "https://dishub.kedirikota.go.id/atcs-area-traffic-control-sytem"),
    ("Nusa Tenggara Barat", "Kota Mataram", "https://cctv.mataramkota.go.id/cctv"),
    ("Kalimantan Barat", "Kab. Mempawah", "https://cctv.mempawahkab.go.id/"),
    ("Kalimantan Selatan", "Kota Banjarmasin", "https://cctv.banjarmasinkota.go.id"),
    ("Kalimantan Selatan", "Kota Banjarbaru", "https://cctv.banjarbarukota.go.id"),
    ("Kalimantan Selatan", "Kab. Banjar", "https://cctv.banjarkab.go.id/"),
    ("Kalimantan Selatan", "Kab. Tanah Bumbu", "https://atcs.tanahbumbukab.go.id/"),
    ("Kalimantan Timur", "Kota Samarinda", "https://samarindakota.go.id/layanan/cctv"),
]


def cari(teks):
    """Saring portal menurut semua kata pada nama wilayah atau provinsi."""
    kata = (teks or "").lower().split()
    return [p for p in PORTAL if all(k in f"{p[0]} {p[1]}".lower() for k in kata)]


def html_surat(g, pengelola, titik, rentang):
    """Surat permohonan agar rekaman diamankan, untuk ditandatangani pelapor."""
    k, a = g.ambil("kejadian", {}), inti._aman
    barang = ", ".join(" ".join(x for x in (b["nama"], b.get("warna"), b.get("plat")) if x) for b in g.daftar("barang"))
    isi = lambda v: a(v) if v else "……………………………………"
    return (f"{inti.GAYA}<p align='right'>……………………, {inti.datetime.now():%d-%m-%Y}</p>"
            f"<p>Perihal: <b>Permohonan pengamanan dan salinan rekaman CCTV</b></p>"
            f"<p>Kepada Yth.<br>{isi(pengelola)}<br>di tempat</p><p>Dengan hormat,</p>"
            f"<p>Saya yang bertanda tangan di bawah ini:</p><p>Nama: {isi(k.get('nama'))}<br>Kontak: {isi(k.get('kontak'))}</p>"
            f"<p>memberitahukan bahwa telah terjadi kehilangan berupa {isi(barang)} pada {isi(k.get('waktu'))} di {isi(k.get('tempat'))}. "
            f"Nomor laporan polisi: {isi(k.get('nomor_lp'))}.</p>"
            f"<p>Saya memohon agar rekaman kamera di {isi(titik)} untuk rentang waktu {isi(rentang)} "
            "diamankan supaya tidak terhapus, dan salinannya diberikan kepada saya atau kepada penyidik yang menangani "
            "laporan tersebut sesuai ketentuan yang berlaku.</p>"
            "<p>Terlampir fotokopi KTP dan surat tanda terima laporan polisi. Atas perhatian dan bantuannya, saya ucapkan terima kasih.</p>"
            f"<p><br>Hormat saya,<br><br><br><br>{isi(k.get('nama'))}</p>")
