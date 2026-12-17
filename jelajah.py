"""Pencarian lintas internet: menyusun kueri, mengambil sumber terbuka, menilai dan menghubungkan hasil.

Mesin pencari umum dijalankan lewat alat "Penjelajah" (paket ddgs) di proses terpisah. Yang tercakup hanya halaman
publik yang terindeks; akun privat, grup tertutup, dan isi di balik login tidak bisa dijangkau.
"""
import html
import json
import re
from datetime import date, datetime
from itertools import zip_longest
from urllib.parse import quote_plus, urlsplit

import inti
import osint

# Situs yang dicari satu per satu. Kunci kelompok dipakai sebagai pilihan di tampilan.
KELOMPOK = {
    "Media sosial": ["facebook.com", "instagram.com", "tiktok.com", "x.com", "threads.com", "youtube.com", "t.me", "kaskus.co.id"],
    "Jual beli": ["facebook.com/marketplace", "olx.co.id", "tokopedia.com", "shopee.co.id", "carousell.co.id"],
    "Web dan berita": [""],
}
NAMA_SITUS = {
    "facebook.com/marketplace": "Facebook Marketplace", "facebook.com": "Facebook", "instagram.com": "Instagram",
    "tiktok.com": "TikTok", "x.com": "X", "twitter.com": "X", "threads.com": "Threads", "threads.net": "Threads",
    "youtube.com": "YouTube", "t.me": "Telegram", "kaskus.co.id": "Kaskus", "olx.co.id": "OLX", "tokopedia.com": "Tokopedia",
    "shopee.co.id": "Shopee", "carousell.co.id": "Carousell", "bsky.app": "Bluesky", "news.google.com": "Google News",
}
JENIS_BARANG = "Barang"
IDENTITAS = [("plat", "Plat nomor"), ("rangka", "Nomor rangka / mesin"), ("mesin", "Nomor rangka / mesin"), ("imei", "IMEI"),
             ("seri", "Nomor rangka / mesin")]

# Dijalankan oleh Python milik alat Penjelajah, satu utas per mesin. Jedanya sengaja longgar karena mesin pencari
# membatasi permintaan yang rapat. Bila beberapa kueri berturut-turut kosong, satu kueri kontrol dikirim untuk
# membedakan "memang tidak ada hasil" dari "mesin sedang membatasi".
SKRIP = r'''
import json, sys, threading, time
from ddgs import DDGS
d, kunci = json.loads(sys.argv[1]), threading.Lock()
def tulis(x):
    with kunci:
        print(json.dumps(x), flush=True)
kode = {}
def perkuat():
    """Lengkapi ddgs untuk Yahoo, yang bergantian mengirim tata letak desktop, seluler, dan pesan gangguan sesaat."""
    from ddgs.base import BaseSearchEngine
    from ddgs.engines.yahoo import Yahoo
    minta, baca = BaseSearchEngine.request, Yahoo.extract_results
    def catat(self, *a, **k):
        asli = self.http_client.request
        def r(*b, **m):
            x = asli(*b, **m)
            kode[self.name] = x.status_code
            return x
        self.http_client.request = r
        try:
            return minta(self, *a, **k)
        finally:
            self.http_client.request = asli
    def yahoo(self, *a, **k):
        for _ in range(4):
            t = catat(self, *a, **k)
            if not t or "temporary problems searching" not in t:
                return t
            time.sleep(3)
        kode["yahoo"] = "gangguan sesaat di server Yahoo"
        return None
    def rapi(x):
        return " ".join("".join(x).split())
    def extract(self, t):
        hasil = baca(self, t)
        if hasil:
            return hasil
        for s in self.extract_tree(t).xpath("//section[contains(@class, 's-algo')][.//h3//a[contains(@class, 's-title')]]"):
            a = s.xpath(".//h3//a[contains(@class, 's-title')]")[0]
            r = self.result_type()
            # Nama situs dan alamat ditaruh di dalam tautan yang sama, jadi dibuang dari judul.
            r.title = rapi(a.xpath(".//text()[not(ancestor::span[contains(@class, 'title-url')])]"))
            r.href = a.get("href", "")
            r.body = rapi(s.xpath("(.//p[contains(@class, 's-desc')])[1]//text()"))
            hasil.append(r)
        return hasil
    BaseSearchEngine.request, Yahoo.request, Yahoo.extract_results = catat, yahoo, extract
try:
    perkuat()
except (ImportError, AttributeError):
    pass
def cari(mesin, q, jumlah):
    kode.pop(mesin, None)
    try:
        return DDGS(timeout=15).text(q, region="id-id", safesearch="on", backend=mesin, max_results=jumlah)
    except Exception as e:
        # "No results" adalah jawaban sah; galat lain dicatat apa adanya supaya tidak disangka pembatasan.
        if "No results" not in str(e):
            galat[mesin] = f"{type(e).__name__}: {e}"[:140]
        return []
galat = {}
def henti(mesin):
    tulis({"berhenti": mesin, "sebab": galat.get(mesin, "")})
def pulih(mesin):
    """Mesin masih menjawab? Bila dibatasi atau koneksi putus, tunggu makin lama lalu coba lagi."""
    for tunggu in [0, *d["tunggu"]]:
        if tunggu:
            tulis({"menunggu": mesin, "detik": tunggu})
            time.sleep(tunggu)
        galat.pop(mesin, None)
        if cari(mesin, "honda", 3):
            return True
    if kode.get(mesin, 200) not in (200, 429):
        galat[mesin] = f"jawaban server: {kode[mesin]}"
    return False
def jalan(mesin, jeda, batas):
    kueri, i, kosong, diulang = d["kueri"][:batas], 0, 0, -1
    while i < len(kueri):
        kelompok, situs, q, *tugas = kueri[i]
        hasil = cari(mesin, q, d["jumlah"])
        if not hasil and mesin == "yahoo" and mesin not in galat:
            time.sleep(jeda)  # Yahoo sesekali kosong tanpa sebab; satu kali ulang hampir selalu cukup
            hasil = cari(mesin, q, d["jumlah"])
        for r in hasil:
            url = r.get("href", "")
            if url.startswith("/"):
                url = "https://search.brave.com" + url
            tulis({"judul": r.get("title", ""), "url": url, "ringkas": r.get("body", ""), "kelompok": kelompok,
                   "situs": situs, "mesin": mesin, "tugas": tugas[0] if tugas else 0})
        kosong = 0 if hasil else kosong + 1
        i += 1
        time.sleep(jeda)
        # Dua jawaban kosong berturut-turut patut dicurigai. Setelah mesin pulih, kueri yang kosong diulang sekali.
        if (kosong == 2 or (kosong and i == len(kueri))) and i > diulang:
            if not pulih(mesin):
                tulis({"langkah": mesin, "jumlah": len(hasil), "sampai": i})
                henti(mesin)
                return
            diulang, i, kosong = i, i - kosong, 0
            time.sleep(jeda)
            continue
        tulis({"langkah": mesin, "jumlah": len(hasil), "sampai": i})
u = [threading.Thread(target=jalan, args=(m, *a)) for m, a in d["mesin"].items()]
[x.start() for x in u]; [x.join() for x in u]
'''
# nama mesin: (jeda antar-kueri dalam detik, kueri terbanyak sekali cari). Brave mulai membatasi setelah sekitar
# delapan kueri, jadi ia mendapat sumber terpenting saja dan Yahoo mencakup semuanya.
MESIN = {"brave": (4, 8), "yahoo": (4, 99)}
TUNGGU = [20, 45]  # detik menunggu saat mesin membatasi, sebelum menyerah
PENTING = ["facebook.com/marketplace", "", "olx.co.id", "facebook.com", "instagram.com", "tiktok.com", "x.com", "threads.com"]


def susun_kueri(nilai, jenis, kelompok, kota=""):
    """Daftar (kelompok, situs, kueri). Nomor identitas dicari persis, nama barang dicari longgar."""
    if jenis == JENIS_BARANG:
        dasar = [f"{nilai} {kota}".strip(), f"{nilai} {kota} stnk only".replace("  ", " ")]
        awalan = {"Jual beli": "jual ", "Web dan berita": "jual "}
    else:
        dasar, awalan = [f'"{nilai}"'], {}
        if jenis == "Nomor HP":
            dasar += [f'"+62{nilai[1:]}"', f'"{nilai[:4]}-{nilai[4:8]}-{nilai[8:]}"']
        elif jenis == "Plat nomor":
            dasar.append(f'"{nilai.replace(" ", "")}"')
    hasil = []
    for k in kelompok:
        for situs in KELOMPOK[k]:
            # Variasi penulisan hanya untuk pencarian web umum, supaya jumlah permintaan tetap wajar.
            for d in (dasar if not situs else dasar[:1]):
                hasil.append((k, situs, f"site:{situs} {d}" if situs else awalan.get(k, "") + d))
    return sorted(hasil, key=lambda x: PENTING.index(x[1]) if x[1] in PENTING else len(PENTING))


def susun_kasus(gudang, kelompok, kota="", batas=40):
    """Semua pencarian untuk satu kasus sekaligus: (tugas, kueri bernomor tugas).

    Nama barang dicari ke semua sumber. Nomor identitas jarang muncul, jadi cukup di web umum dan Facebook.
    """
    tugas = []
    for b in gudang.daftar("barang"):
        if b.get("status") == "Sudah kembali":
            continue
        tugas.append((" ".join(x for x in (b["nama"], b.get("warna")) if x), JENIS_BARANG))
        for kunci, jenis in IDENTITAS:
            if b.get(kunci):
                tugas.append((b[kunci], jenis))
    for n in gudang.daftar("nomor"):
        if n.get("kaitan") in ("Nomor di iklan mencurigakan", "Nomor saya yang ikut hilang"):
            tugas.append((n["nomor"], "Nomor HP"))
    per_tugas, barang_ke = [], 0
    for i, (nilai, jenis) in enumerate(tugas):
        if jenis == JENIS_BARANG:
            # Barang pertama ke semua kelompok, barang lain cukup ke tempat jual beli dan web.
            k = kelompok if not barang_ke else [x for x in kelompok if x != "Media sosial"]
            barang_ke += 1
            daftar = susun_kueri(nilai, jenis, k, kota)
        else:
            daftar = [q for q in susun_kueri(nilai, jenis, list(KELOMPOK)) if q[1] in ("", "facebook.com")]
        per_tugas.append([(*q, i) for q in daftar])
    # Bergiliran antar-tugas, supaya tiap barang dan nomor kebagian mesin yang jatahnya terbatas.
    hasil = [q for putaran in zip_longest(*per_tugas) for q in putaran if q]
    return tugas, hasil[:batas]


def jumlah_langkah(kueri):
    return sum(min(len(kueri), batas) for _, batas in MESIN.values())


def perintah(kueri, jumlah=10):
    return json.dumps({"kueri": kueri, "mesin": MESIN, "jumlah": jumlah, "tunggu": TUNGGU})


def _ambil(url):
    import urllib.request
    minta = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0 PelacakKehilangan/1.0", "Accept-Language": "id-ID,id"})
    with urllib.request.urlopen(minta, timeout=20) as r:
        return r.read(2_000_000).decode("utf-8", "replace")


def polos(t):
    return re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", " ", t or ""))).strip()


def tautan_asli(url):
    """Alamat tujuan di balik tautan Brave. Halaman konfirmasinya menuliskan alamat itu apa adanya."""
    if not url.startswith("https://search.brave.com/go/"):
        return url
    try:
        isi = _ambil(url)
    except OSError:
        return url
    for m in re.finditer(r'href="(https?://[^"]+)"', isi):
        tujuan = html.unescape(m[1])
        if not (urlsplit(tujuan).hostname or "").endswith("brave.com"):
            return tujuan
    return url


def google_news(q):
    import xml.etree.ElementTree as ET
    akar = ET.fromstring(_ambil(f"https://news.google.com/rss/search?hl=id&gl=ID&ceid=ID:id&q={quote_plus(q)}"))
    return [{"judul": polos(i.findtext("title")), "url": i.findtext("link") or "", "ringkas": polos(i.findtext("pubDate")),
             "kelompok": "Web dan berita", "situs": "news.google.com", "mesin": "google news"} for i in list(akar.iter("item"))[:15]]


def bluesky(q):
    data = json.loads(_ambil(f"https://api.bsky.app/xrpc/app.bsky.feed.searchPosts?limit=15&q={quote_plus(q)}"))
    hasil = []
    for p in data.get("posts", []):
        penulis, isi = p.get("author", {}), p.get("record", {}).get("text", "")
        akun = penulis.get("handle", "")
        if akun == "handle.invalid":  # akun yang alamatnya tidak lagi sah tetap bisa dibuka lewat DID
            akun = penulis.get("did", "")
        hasil.append({"judul": penulis.get("displayName") or f"@{akun}", "url": f"https://bsky.app/profile/{akun}/post/{p.get('uri', '').split('/')[-1]}",
                      "ringkas": polos(isi), "kelompok": "Media sosial", "situs": "bsky.app", "mesin": "bluesky"})
    return hasil


def mastodon(q):
    data = json.loads(_ambil(f"https://mastodon.social/api/v2/search?type=accounts&limit=10&q={quote_plus(q)}"))
    return [{"judul": f"{a.get('display_name') or a['username']} (@{a['acct']})", "url": a["url"], "ringkas": polos(a.get("note")),
             "kelompok": "Media sosial", "situs": "mastodon.social", "mesin": "mastodon"} for a in data.get("accounts", [])]


def sumber_langsung(nilai, jenis, kelompok, kota=""):
    """Sumber dengan pintu terbuka resmi. Mengembalikan [(nama, fungsi)]."""
    q = f"{nilai} {kota}".strip() if jenis == JENIS_BARANG else f'"{nilai}"'
    daftar = []
    if "Web dan berita" in kelompok:
        daftar.append(("Google News", lambda: google_news(q)))
    if "Media sosial" in kelompok:
        daftar.append(("Bluesky", lambda: bluesky(q)))
        if jenis in ("Username", "Nama / nama toko"):
            daftar.append(("Mastodon", lambda: mastodon(nilai)))
    return daftar


def nama_situs(h):
    """Nama platform dari tautan. Tautan lewat Brave tidak memuat situs aslinya, jadi pakai situs yang dicari."""
    host = (urlsplit(h["url"]).hostname or "").removeprefix("www.")
    if host == "search.brave.com":
        if not h["situs"]:
            # Banyak situs menaruh namanya di akhir judul. Hanya nama yang dikenal yang dipakai, selebihnya cukup "Web".
            akhir = re.split(r"\s[|\-–]\s", h["judul"])[-1].lower()
            return next((n for n in ("Facebook Marketplace", "Facebook", "Instagram", "TikTok", "YouTube", "Threads", "Kaskus", "OLX",
                                     "Tokopedia", "Shopee", "Carousell") if re.search(rf"\b{n.lower()}\b", akhir)), "Web")
        host = h["situs"]
    if host.endswith("facebook.com") and ("/marketplace" in h["url"] or "Facebook Marketplace" in h["judul"]
                                          or h["situs"].endswith("/marketplace")):
        return NAMA_SITUS["facebook.com/marketplace"]
    return next((n for s, n in NAMA_SITUS.items() if host == s or host.endswith("." + s)), host or "Web")


def harga(teks):
    """Harga pertama yang masuk akal di dalam teks iklan, atau 0."""
    for m in re.finditer(r"(?<![\d.,])(\d{1,3}(?:[.,]\d{3}){2}|(?<=rp)\d{6,9}|(?<=rp )\d{6,9}|\d{1,3}(?:[.,]\d)?\s*(?:jt|juta))(?![\d])", teks.lower()):
        n = inti.baca_rupiah(m[1])
        if 300_000 <= n <= 500_000_000:
            return n
    return 0


def memuat(teks, nilai, jenis):
    """Apakah teks memang memuat nilai yang dicari? Mesin pencari sering mengabaikan tanda kutip."""
    if jenis == "Nomor HP":
        return nilai[1:] in re.sub(r"[\s\-.()]", "", teks)
    if jenis in ("Plat nomor", "IMEI", "Nomor rangka / mesin", "Nomor rekening"):
        return bool(re.search(inti._pola(nilai), teks.upper()))
    return nilai.lower().lstrip("@") in teks.lower()


def tahun_beda(teks, nama):
    """Tahun kendaraan di teks bila tidak satu pun sama dengan tahun barang, selain itu kosong."""
    milik = re.findall(r"\b(?:19|20)\d\d\b", nama)
    ada = [t for t in re.findall(r"(?<![\d.,\-/])(20[012]\d|199\d)(?![\d.,\-/]\d)", teks)]
    return sorted(set(ada)) if milik and ada and not set(ada) & set(milik) else []


BULAN = {b: i + 1 for i, d in enumerate(("jan januari january", "feb februari february", "mar maret march", "apr april", "mei may",
                                            "jun juni june", "jul juli july", "agu agustus aug august", "sep september", "okt oktober oct october",
                                            "nov november", "des desember dec december")) for b in d.split()}


def tanggal(teks):
    """Tanggal lengkap yang tertulis di teks, dari format Indonesia, Inggris, atau angka."""
    ada, t = [], teks.lower()
    nama = "|".join(sorted(BULAN, key=len, reverse=True))
    pola = ((rf"\b({nama})\.? (\d{{1,2}}), (\d{{4}})\b", lambda m: (m[3], BULAN[m[1]], m[2])),
            (rf"\b(\d{{1,2}}) ({nama})\.? (\d{{4}})\b", lambda m: (m[3], BULAN[m[2]], m[1])),
            (r"\b(\d{1,2})[-/](\d{1,2})[-/](\d{4})\b", lambda m: (m[3], m[2], m[1])),
            (r"\b(\d{4})-(\d{2})-(\d{2})\b", lambda m: (m[1], m[2], m[3])))
    for p, ambil in pola:
        for m in re.finditer(p, t):
            try:
                ada.append(date(*(int(x) for x in ambil(m))))
            except ValueError:
                pass
    return ada


def golongan(h, kejadian=None):
    """Alasan sebuah hasil bukan iklan satu barang yang mungkin milik pelapor, atau kosong bila tampaknya iklan biasa."""
    judul, teks = h["judul"].lower(), f"{h['judul']} {h['ringkas']}".lower()
    # Nama suku cadang hanya dihitung bila membuka judul: "Velg Beat" berbeda dari "Honda Beat 2021, ban baru".
    awal = " ".join(re.findall(r"\w+", judul)[:3])
    if re.search(r"exterior part|& parts\b|sparepart|spare part|suku cadang|aksesoris", judul) or re.search(
            r"\b(velg|ring \d\d|cover|body|bodi|knalpot|spion|jok|ban|lampu|stiker|kampas|cvt|kaliper|shock|fairing|spakbor|headlamp)\b", awal):
        return "Tampaknya suku cadang, bukan motor utuh"
    if re.search(r"telah hilang|kehilangan|\bhilang (di|pada|motor)|dicuri|pencurian|curanmor|dibawa kabur|begal|maling", teks):
        return "Berita atau laporan kehilangan, bukan iklan jual"
    if h.get("situs") == "news.google.com" or re.match(r"(ini(lah)? |\d+ )?(alasan|tips|cara|kenapa|mengapa|apa itu|hukum|risiko|kelebihan|"
                                                       r"kekurangan|review|spesifikasi|bahaya)\b", judul):
        return "Artikel atau berita, bukan iklan jual"
    if re.search(r"terlengkap|jual beli .*(bekas|online)|harga murah|harga terbaru|daftar harga|^harga |harga bekas|pencarian\b|lacak harga"
                 r"| di motor bekas|^jual .*murah", judul) or re.search(r"watch short videos about|temukan aneka|ada banyak pilihan", teks):
        return "Halaman daftar, bukan satu iklan. Buka bila ingin menyisirnya"
    if kejadian:
        unggah = [t for t in tanggal(teks) if t.year >= 2005]
        if unggah and max(unggah) < kejadian:
            return f"Diunggah {max(unggah):%d-%m-%Y}, sebelum kejadian"
    if re.search(r"\bdp (murah|ringan|mulai|\d)|proses (mudah|cepat)|info pemesanan|syarat mudah|angsuran|banyak stok|unit baru|warna baru"
                 r"|all generasi|promo dealer|ready (banget|juga)", teks):
        return "Tampaknya iklan dealer"
    sosial = h["kelompok"] == "Media sosial"
    if sosial and not re.search(r"dijual|\bjual\b|\bwts\b|for sale|nego|\bharga\b|\brp\b|\bidr|\bcod\b|bpkb|stnk|surat lengkap|lepas|butuh uang|\bready\b|kilometer|\bpajak\b|\bbu\b|marketplace", teks):
        return "Kiriman biasa, tidak ada tanda menjual"
    return ""


def tanggal_kejadian(teks):
    """Tanggal kejadian dari isian bebas, misalnya '10-12-2026 sekitar 02.00'."""
    ada = tanggal(teks or "")
    return ada[0] if ada else None


TINGKAT = ["Sangat kuat", "Perlu dicek", "Memuat persis", "Lemah"]


def nilai_hasil(h, nilai, jenis, barang, kota="", kejadian=None):
    """Lengkapi hasil dengan platform, tingkat kecocokan, skor urutan, dan alasannya."""
    teks = f"{h['judul']}\n{h['ringkas']}\n{h['url']}"
    tingkat, alasan, milik = "Lemah", [], None
    for b in barang:
        t, a = inti.cocokkan_iklan(teks, b, harga(teks))
        # Tahun di judul lebih menentukan; isi iklan sering memuat tahun pajak atau plat.
        beda = tahun_beda(h["judul"], b["nama"]) or tahun_beda(f"{h['judul']} {h['ringkas']}", b["nama"])
        if t == "Perlu dicek" and beda:
            t, a = "Lemah", a + [f"Tahun berbeda: {', '.join(beda)}"]
        bukan = golongan(h, kejadian) if t == "Perlu dicek" else ""
        if bukan:
            t, a = "Lemah", [bukan] + a
        if TINGKAT.index(t) < TINGKAT.index(tingkat) or (milik is None and t == tingkat and a):
            tingkat, alasan, milik = t, a, b["nama"]
    if jenis != JENIS_BARANG:
        if memuat(teks, nilai, jenis):
            alasan = [f"Memuat “{nilai}” di judul, cuplikan, atau tautannya"] + alasan
            tingkat = "Memuat persis" if tingkat == "Lemah" else tingkat
        else:
            alasan = [f"“{nilai}” tidak terlihat di cuplikan, jadi mungkin tidak terkait"] + alasan
    kecil, skor = teks.lower(), 0
    if tingkat != "Lemah":
        if kota and re.search(rf"\b{re.escape(kota.lower())}\b", kecil):
            skor += 3
            alasan = alasan + [f"Menyebut {kota}"]
        skor += 3 * any("separuh nilai" in x for x in alasan) + 3 * any("mencurigakan" in x for x in alasan)
        tahun = re.search(r"\b(?:19|20)\d\d\b", milik or "")
        skor += 2 * bool(tahun and tahun[0] in kecil)
    return {**h, "platform": nama_situs(h), "tingkat": tingkat, "alasan": alasan, "barang": milik, "skor": skor, "nilai": nilai,
            "jenis": jenis, "kunci": kunci_ingatan(h)}


def kunci_ingatan(h):
    """Tanda pengenal untuk pencarian berikutnya: [alamat, isi]. Bagian yang berubah tiap hari dibuang dari isi."""
    isi = re.sub(r"listed [\w ]+? (?:ago|in)\b|\b\w+ \w+ (?:ago|yang lalu)\b|[\d.,]+[km]?\+? (?:likes?|comments?|suka|views?|komentar)\b", " ",
                 f"{h['judul']} {h['ringkas'][:160]}".lower())
    kunci = ["i:" + re.sub(r"\W+", "", isi)[:140]]
    if not h["url"].startswith("https://search.brave.com/"):  # tautan Brave berganti di setiap pencarian
        kunci.append("u:" + re.sub(r"^https?://(?:www\.|m\.)?", "", h["url"].split("?")[0].rstrip("/")) + (
            "?" + h["url"].split("?", 1)[1] if "youtube.com/watch" in h["url"] else ""))
    return kunci


def kunci_duplikat(h):
    return re.sub(r"\W+", "", (h["judul"] + h["ringkas"][:60]).lower()) or h["url"]


BUKAN_AKUN = {"p", "reel", "reels", "explore", "groups", "marketplace", "watch", "share", "story", "stories", "search", "hashtag",
              "login", "events", "pages", "people", "profile.php", "permalink.php", "photo", "photo.php", "photos", "videos", "i",
              "home", "intent", "status", "s", "joinchat", "public", "tag", "tags", "discover", "post", "posts", "media"}


def jejak(h):
    """Nomor HP, plat, email, dan akun yang tampak di satu hasil: [(jenis, nilai)]."""
    teks, temuan = f"{h['judul']} {h['ringkas']}", []
    for m in re.finditer(r"(?<!\d)(?:\+?62[\s\-]?|0)8\d(?:[\s\-.]?\d){7,10}(?!\d)", teks):
        n = osint._sah(inti.normal_telepon, m[0])
        if n:
            temuan.append(("Nomor HP", n))
    for m in re.finditer(r"(?<![A-Z0-9])([A-Z]{1,2})[ .\-]?(\d{3,4})[ .\-]?([A-Z]{2,3})(?![A-Za-z0-9])", teks):
        if m[1] in osint.WILAYAH:
            temuan.append(("Plat nomor", " ".join(m.groups())))
    temuan += [("Email", m[0]) for m in re.finditer(r"[\w.+-]+@[\w-]+(?:\.[\w-]+)*\.[A-Za-z]{2,}", teks)]
    m = re.match(r"https?://(?:www\.)?(?:instagram\.com|tiktok\.com|x\.com|twitter\.com|t\.me|threads\.(?:com|net)|facebook\.com)"
                 r"/@?([A-Za-z0-9._]{3,32})(?=[/?]|$)", h["url"])
    if m and m[1].lower() not in BUKAN_AKUN:
        temuan.append(("Username", "@" + m[1]))
    return list(dict.fromkeys(temuan))


def kaitan(nilai, jenis, gudang):
    """Di mana saja nilai ini sudah pernah tercatat dalam kasus."""
    hasil = []
    for b in gudang.daftar("barang"):
        if nilai in (b.get("plat"), b.get("rangka"), b.get("mesin"), b.get("imei")):
            hasil.append(f"identitas barang “{b['nama']}”")
    for n in gudang.daftar("nomor"):
        if n["nomor"] == nilai or memuat(n.get("catatan", ""), nilai, jenis):
            hasil.append(f"nomor tercatat {n['nomor']} ({n.get('kaitan', '')})")
    for p in gudang.daftar("petunjuk"):
        if memuat(" ".join(str(p.get(k, "")) for k in ("judul", "tautan", "uraian", "lokasi")), nilai, jenis):
            hasil.append(f"petunjuk “{p['judul']}”")
    return hasil
