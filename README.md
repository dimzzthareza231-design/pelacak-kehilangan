# Pelacak Kehilangan

Aplikasi desktop Windows untuk mengelola kasus barang hilang, terutama sepeda motor: mencatat identitas barang, mengumpulkan petunjuk, mencari di internet, dan menyiapkan berkas untuk polisi.

Aplikasi ini **tidak bisa** menunjukkan lokasi motor atau pemegang nomor HP. Lokasi nomor hanya bisa diminta polisi kepada operator.

![Halaman Ringkasan dengan data contoh](gambar/ringkasan.png)

## Fitur

| Menu | Kegunaan |
|---|---|
| Ringkasan | Posisi kasus dan langkah berikutnya |
| Barang hilang | Plat, nomor rangka, nomor mesin, IMEI, ciri khusus, dan foto |
| Petunjuk | Penampakan, rekaman, dan iklan, dengan sidik SHA-256 untuk tiap lampiran |
| Nomor telepon | Nomor terkait dan operatornya |
| Cari internet | Satu pencarian ke mesin pencari, media sosial, situs jual beli, dan berita, lalu dinilai kecocokannya |
| Cari barang | Tautan pencarian cepat dan pemeriksa teks iklan |
| OSINT | Penelusuran nomor, username, email, plat, dan metadata foto dari sumber publik |
| CCTV publik | 50 portal CCTV resmi pemerintah dan surat permohonan rekaman |
| Peta OSIRIS | Membuka peta [OSIRIS](https://github.com/simplifaisoul/osiris) |
| Berkas laporan | PDF ringkasan kasus, selebaran, cadangan, dan pemulihan data |

| OSINT | CCTV publik |
|---|---|
| ![Halaman OSINT](gambar/osint.png) | ![Halaman CCTV publik](gambar/cctv.png) |

## Spesifikasi

| | |
|---|---|
| Sistem | Windows 10 atau 11, 64-bit. Diuji di Windows 11 |
| Ukuran | Satu berkas `.exe`, sekitar 29 MB, tanpa pemasangan |
| Waktu buka | Sekitar 1,4 detik di komputer pengujian |
| Memori | Sekitar 81 MB saat baru dibuka |
| Bahasa tampilan | Indonesia |
| Dibuat dengan | Python 3.12, PyQt6 (Qt 6.12), SQLite, Pillow, pywebview |
| Penyimpanan | Lokal di komputer pengguna, tanpa akun dan tanpa server |
| Internet | Hanya untuk pencarian, pemindai, CCTV, dan peta |
| Kebutuhan tambahan | Python 3.10+ untuk sebagian pemindai dan Cari internet; Microsoft WebView2 untuk jendela peta |
| Sumber Cari internet | Brave, Yahoo, Google News, Bluesky, Mastodon; mencakup halaman publik Facebook, Instagram, TikTok, X, Threads, YouTube, Telegram, Kaskus, OLX, Tokopedia, Shopee, dan Carousell |

## Memasang

Unduh `PelacakKehilangan.exe` dari halaman **Releases**, lalu klik dua kali. Windows mungkin menampilkan peringatan karena berkasnya tidak punya tanda tangan digital.

Sebagian pemindai OSINT dan Cari internet membutuhkan [Python](https://www.python.org) 3.10 atau lebih baru. Alatnya diunduh saat pertama kali dipakai, setelah meminta izin.

## Menjalankan dari kode sumber

```powershell
python -m venv .venv
.venv\Scripts\pip install -r requirements.txt
.venv\Scripts\python mulai.py
```

Tes:

```powershell
.venv\Scripts\python -m unittest
```

Membuat `.exe`:

```powershell
.venv\Scripts\pip install pyinstaller
.venv\Scripts\pyinstaller kemas.spec
```

## Susunan kode

| Berkas | Isi |
|---|---|
| `mulai.py` | Titik masuk |
| `aplikasi.py` | Seluruh tampilan |
| `tema.py` | Warna, ikon, dan komponen visual |
| `inti.py` | Penyimpanan, pemeriksaan nomor, pencocokan iklan, dokumen |
| `jelajah.py` | Pencarian internet dan penilaian hasil |
| `osint.py` | Pengenal jenis jejak dan pembaca metadata foto |
| `alat.py` | Pemasang dan penjalan alat pihak ketiga |
| `cctv.py` | Daftar portal CCTV dan surat permohonan |
| `osiris.py` | Jendela peta OSIRIS |

## Data dan privasi

- Data kasus tersimpan di `%USERPROFILE%\PelacakKehilangan`, tidak terenkripsi, dan tidak ikut masuk ke repo ini.
- Kata yang dicari dikirim ke situs dan mesin pencari yang dipakai.

## Penggunaan yang bertanggung jawab

Hasil pencarian dan pemindai sering keliru. Anggap sebagai petunjuk, bukan bukti siapa pelakunya. Serahkan temuan kepada penyidik, jangan menyebarkan identitas orang, dan jangan mendatangi penjual sendirian.

## Alat pihak ketiga

Diunduh terpisah dari sumber resminya dan tunduk pada lisensinya masing-masing: [Sherlock](https://github.com/sherlock-project/sherlock), [Maigret](https://github.com/soxoj/maigret), [Holehe](https://github.com/megadose/holehe), [Ignorant](https://github.com/megadose/ignorant), [PhoneInfoga](https://github.com/sundowndev/phoneinfoga), [ExifTool](https://exiftool.org), [ddgs](https://github.com/deedy5/ddgs).

## Lisensi

Pelacak Kehilangan dilisensikan di bawah [GNU General Public License v3.0](LICENSE). Anda boleh memakai, mengubah, dan membagikannya, asalkan versi yang dibagikan juga membuka kode sumbernya dengan lisensi yang sama. Aplikasi ini disediakan tanpa jaminan apa pun.

Aplikasi ini memakai [PyQt6](https://www.riverbankcomputing.com/software/pyqt/), yang juga berlisensi GPL-3.0.
