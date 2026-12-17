<div align="center">

<img src="gambar/logo.png" width="96" alt="Logo Pelacak Kehilangan">

# Pelacak Kehilangan

**Kumpulkan petunjuk, cari iklan yang cocok, dan siapkan berkas untuk polisi saat motor atau barang Anda hilang.**

[![Rilis](https://img.shields.io/github/v/release/dimzzthareza231-design/pelacak-kehilangan?label=rilis&color=00573F)](https://github.com/dimzzthareza231-design/pelacak-kehilangan/releases/latest)
[![Tes](https://github.com/dimzzthareza231-design/pelacak-kehilangan/actions/workflows/tes.yml/badge.svg)](https://github.com/dimzzthareza231-design/pelacak-kehilangan/actions/workflows/tes.yml)
[![Windows](https://img.shields.io/badge/Windows-10%20%7C%2011-00573F)](#spesifikasi)
[![Python](https://img.shields.io/badge/Python-3.12-00573F)](#menjalankan-dari-kode-sumber)
[![Lisensi](https://img.shields.io/badge/lisensi-GPL--3.0-FFC72C)](LICENSE)

[![Unduh untuk Windows](https://img.shields.io/badge/Unduh_untuk_Windows-00573F?style=for-the-badge)](https://github.com/dimzzthareza231-design/pelacak-kehilangan/releases/latest/download/PelacakKehilangan.exe)

Satu berkas, sekitar 29 MB, tanpa pemasangan dan tanpa akun

[Fitur](#fitur) &nbsp;|&nbsp; [Cara pakai](#cara-pakai) &nbsp;|&nbsp; [Spesifikasi](#spesifikasi) &nbsp;|&nbsp; [Privasi](#data-dan-privasi) &nbsp;|&nbsp; [Untuk pengembang](#untuk-pengembang)

<img src="gambar/ringkasan.png" width="860" alt="Halaman Ringkasan menampilkan plat motor, langkah berikutnya, dan kemajuan kasus">

<sub>Semua tangkapan layar memakai data rekaan.</sub>

</div>

> [!IMPORTANT]
> Aplikasi ini **tidak bisa** menunjukkan lokasi motor atau pemegang nomor HP. Lokasi nomor hanya bisa diminta polisi kepada operator. Waspadai jasa "lacak nomor", karena korban kehilangan sering menjadi sasaran penipuan.

## Fitur

### Cari internet

Satu pencarian diteruskan ke mesin pencari, media sosial, situs jual beli, dan berita. Setiap hasil dibandingkan dengan barang Anda, lalu diurutkan dari yang paling cocok.

<img src="gambar/cari-internet.png" width="860" alt="Hasil pencarian internet diurutkan menurut kecocokan, lengkap dengan harga dan alasannya">

- **Alasan selalu terlihat:** plat yang sama, warna, tahun, kota, harga janggal, atau tulisan seperti "STNK only".
- **Gangguan disisihkan:** suku cadang, iklan dealer, artikel, dan iklan yang diunggah sebelum barang hilang.
- **Seluruh kasus sekaligus:** satu klik mencari semua barang, plat, dan nomor yang tercatat.
- **Ingat hasil lama:** hasil yang belum pernah muncul dicetak tebal.

### OSINT dan CCTV

| Telusuri jejak dari sumber publik | Buka CCTV resmi pemerintah |
|:---:|:---:|
| <img src="gambar/osint.png" alt="Halaman OSINT menelusuri plat nomor"> | <img src="gambar/cctv.png" alt="Daftar portal CCTV publik di Jawa Barat"> |
| Nomor HP, username, email, plat, rekening, tautan, dan metadata foto | 50 portal resmi, ditambah surat permohonan rekaman siap cetak |

### Bukti yang bisa dipertanggungjawabkan

- **Sidik SHA-256** dicatat saat berkas dilampirkan, lalu dicocokkan ulang ketika ringkasan kasus dibuat. Berkas yang berubah atau hilang langsung diberi peringatan.
- **Foto bukti ikut dicetak** di PDF ringkasan kasus.
- **Salinan data harian** dibuat otomatis dan disimpan tujuh hari, di luar cadangan lengkap yang bisa Anda buat sendiri.

### Semua menu

| Kelompok | Menu | Kegunaan |
|---|---|---|
| **Kasus** | Ringkasan | Posisi kasus dan langkah berikutnya |
| | Barang hilang | Plat, nomor rangka, nomor mesin, IMEI, ciri khusus, dan foto |
| | Petunjuk | Penampakan, rekaman, dan iklan, dengan sidik SHA-256 untuk tiap lampiran |
| | Nomor telepon | Nomor terkait dan operatornya |
| **Pencarian** | Cari internet | Pencarian ke banyak sumber dengan penilaian kecocokan |
| | Cari barang | Tautan pencarian cepat dan pemeriksa teks iklan |
| | OSINT | Penelusuran jejak dan pemindai otomatis |
| | CCTV publik | Portal CCTV resmi dan surat permohonan rekaman |
| | Peta OSIRIS | Peta [OSIRIS](https://github.com/simplifaisoul/osiris) di jendela sendiri |
| **Laporan** | Berkas laporan | PDF ringkasan kasus, selebaran, cadangan, dan pemulihan data |

## Cara pakai

1. [Unduh aplikasinya](https://github.com/dimzzthareza231-design/pelacak-kehilangan/releases/latest/download/PelacakKehilangan.exe), lalu klik dua kali.
2. Catat barang di **Barang hilang**, kemudian isi waktu, tempat, dan kota di **Berkas laporan**.
3. Buka **Cari internet** dan klik **Cari seluruh kasus**. Ulangi setiap hari.
4. Simpan iklan yang cocok sebagai petunjuk, lengkap dengan tangkapan layarnya.
5. Cetak ringkasan kasus dan serahkan ke penyidik.

> [!NOTE]
> Windows mungkin menampilkan peringatan saat pertama dibuka, karena aplikasinya tidak punya tanda tangan digital. Sidik SHA-256 untuk mencocokkan berkas ada di [halaman rilis](https://github.com/dimzzthareza231-design/pelacak-kehilangan/releases/latest).

## Spesifikasi

| Hal | Keterangan |
|---|---|
| **Sistem** | Windows 10 atau 11, 64-bit. Diuji di Windows 11 |
| **Ukuran** | Satu berkas `.exe`, sekitar 29 MB |
| **Waktu buka** | Sekitar 1,4 sampai 2,3 detik di komputer pengujian |
| **Memori** | Sekitar 81 MB saat baru dibuka |
| **Bahasa tampilan** | Indonesia |
| **Teknologi** | Python 3.12, PyQt6 (Qt 6.12), SQLite, Pillow, pywebview |
| **Penyimpanan** | Lokal di komputer pengguna, tanpa server |
| **Internet** | Hanya untuk pencarian, pemindai, CCTV, dan peta |
| **Kebutuhan tambahan** | [Python](https://www.python.org) 3.10+ untuk Cari internet dan sebagian pemindai; Microsoft WebView2 untuk jendela peta |

<details>
<summary><b>Sumber yang dijangkau Cari internet</b></summary>
<br>

| Jenis | Sumber |
|---|---|
| Mesin pencari | Brave, Yahoo |
| Media sosial | Facebook, Instagram, TikTok, X, Threads, YouTube, Telegram, Kaskus, Bluesky, Mastodon |
| Jual beli | Facebook Marketplace, OLX, Tokopedia, Shopee, Carousell |
| Berita | Google News |

Hanya halaman publik yang terjangkau. Akun privat, grup tertutup, dan isi yang butuh login tidak ikut tercari. Mesin pencari juga bisa membatasi permintaan; aplikasi akan menunggu, melanjutkan, dan memberi tahu bila hasilnya belum lengkap.

</details>

<details>
<summary><b>Pemindai yang bisa dipasang dari menu OSINT</b></summary>
<br>

| Alat | Untuk |
|---|---|
| [Sherlock](https://github.com/sherlock-project/sherlock), [Maigret](https://github.com/soxoj/maigret) | Username |
| [Holehe](https://github.com/megadose/holehe) | Email |
| [PhoneInfoga](https://github.com/sundowndev/phoneinfoga), [Ignorant](https://github.com/megadose/ignorant) | Nomor HP |
| [ExifTool](https://exiftool.org) | Metadata foto, video, dan dokumen |

Alat ini tidak disertakan di dalam aplikasi. Masing-masing diunduh dari sumber resminya setelah Anda menyetujui, dan tunduk pada lisensinya sendiri. Cari internet memakai [ddgs](https://github.com/deedy5/ddgs) dengan cara yang sama.

</details>

## Data dan privasi

- Data kasus tersimpan di `%USERPROFILE%\PelacakKehilangan`, hanya di komputer Anda dan **tidak terenkripsi**.
- Kata yang dicari dikirim ke mesin pencari dan situs yang dipakai.
- Aplikasi hanya menghubungi GitHub saat Anda menekan **Cek pembaruan**. Tidak ada data yang dikumpulkan.
- Selebaran untuk umum sengaja tidak memuat nomor rangka, nomor mesin, IMEI, atau nomor mencurigakan.

## Gunakan dengan bertanggung jawab

Hasil pencarian dan pemindai sering keliru. Anggap sebagai petunjuk, **bukan bukti siapa pelakunya**.

- Serahkan temuan kepada penyidik.
- Jangan menyebarkan identitas orang lain.
- Jangan mendatangi penjual sendirian atau mengirim uang.

## Untuk pengembang

### Menjalankan dari kode sumber

```powershell
git clone https://github.com/dimzzthareza231-design/pelacak-kehilangan.git
cd pelacak-kehilangan
python -m venv .venv
.venv\Scripts\pip install -r requirements.txt
.venv\Scripts\python mulai.py
```

### Tes dan kemasan

```powershell
.venv\Scripts\python -m unittest
.venv\Scripts\pip install pyinstaller
.venv\Scripts\pyinstaller kemas.spec
```

<details>
<summary><b>Susunan kode</b></summary>
<br>

| Berkas | Isi |
|---|---|
| `mulai.py` | Titik masuk |
| `aplikasi.py` | Seluruh tampilan |
| `tema.py` | Warna, ikon, dan komponen visual |
| `inti.py` | Penyimpanan, pemeriksaan nomor, pencocokan iklan, dan dokumen |
| `jelajah.py` | Pencarian internet dan penilaian hasil |
| `osint.py` | Pengenal jenis jejak dan pembaca metadata foto |
| `alat.py` | Pemasang dan penjalan alat pihak ketiga |
| `cctv.py` | Daftar portal CCTV dan surat permohonan |
| `osiris.py` | Jendela peta OSIRIS |
| `versi.py` | Nomor versi dan pemeriksaan pembaruan |
| `kemas.spec` | Resep pembuatan `.exe` |

</details>

Menemukan masalah atau portal CCTV yang belum terdaftar? [Buat laporan di Issues](https://github.com/dimzzthareza231-design/pelacak-kehilangan/issues). Jangan sertakan data kasus, nomor rangka, atau identitas orang.

## Lisensi

[GNU General Public License v3.0](LICENSE). Anda boleh memakai, mengubah, dan membagikannya, asalkan versi yang dibagikan juga membuka kode sumbernya dengan lisensi yang sama. Aplikasi ini disediakan tanpa jaminan apa pun.

Dibuat dengan [PyQt6](https://www.riverbankcomputing.com/software/pyqt/), yang juga berlisensi GPL-3.0.
