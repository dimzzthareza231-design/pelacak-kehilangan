"""Pelacak Kehilangan: aplikasi desktop pribadi untuk mengelola kasus barang hilang."""
import html
import json
import re
import sys
import threading
import traceback
from datetime import datetime
from urllib.parse import parse_qs, quote_plus, urlsplit

from PyQt6.QtCore import QEvent, QLockFile, QMarginsF, QObject, QSize, Qt, QTimer, QUrl, pyqtSignal
from PyQt6.QtGui import QDesktopServices, QImageReader, QKeySequence, QPageLayout, QPageSize, QPdfWriter, QShortcut, QTextDocument
from PyQt6.QtWidgets import (
    QApplication, QCheckBox, QComboBox, QDialog, QDialogButtonBox, QFileDialog, QFormLayout, QFrame,
    QGridLayout, QHBoxLayout, QHeaderView, QLabel, QLineEdit, QListWidget, QMainWindow, QMessageBox,
    QPlainTextEdit, QPushButton, QScrollArea, QSizePolicy, QStackedWidget, QTableWidget, QTableWidgetItem,
    QProgressBar, QTextBrowser, QListWidgetItem, QToolTip, QVBoxLayout, QWidget,
)

import alat
import cctv
import inti
import jalan
import jelajah
import osint
import osiris
import tema
import versi

# (kunci, label, tipe, pilihan atau contoh)
KOLOM_BARANG = [
    ("jenis", "Jenis", "pilih", ["Sepeda motor", "HP", "Laptop", "Dompet / dokumen", "Perhiasan", "Lainnya"]),
    ("nama", "Nama / merek / tipe *", "teks", "Honda Beat 2021"),
    ("warna", "Warna", "teks", "Hitam"),
    ("plat", "Plat nomor", "teks", "B 1234 XYZ"),
    ("rangka", "Nomor rangka", "teks", "Ada di BPKB, STNK, atau kontrak leasing"),
    ("mesin", "Nomor mesin", "teks", "Ada di BPKB atau STNK"),
    ("imei", "IMEI (khusus HP)", "teks", "15 angka, ada di dus HP"),
    ("seri", "Nomor seri", "teks", "Untuk laptop atau elektronik"),
    ("ciri", "Ciri khusus", "panjang", "Lecet, stiker, modifikasi, dan sebagainya"),
    ("nilai", "Perkiraan nilai", "uang", "12.000.000 atau 12jt"),
    ("status", "Status", "pilih", ["Masih dicari", "Terlihat / terlacak", "Sudah kembali"]),
    ("lampiran", "Foto dan dokumen", "lampiran", None),
]
KOLOM_NOMOR = [
    ("nomor", "Nomor HP *", "teks", "0812xxxx atau +62812xxxx"),
    ("kaitan", "Keterkaitan", "pilih", ["Nomor di iklan mencurigakan", "Menghubungi saya", "Saksi",
                                         "Nomor saya yang ikut hilang", "Lainnya"]),
    ("catatan", "Catatan", "panjang", "Kapan menghubungi, apa yang dikatakan"),
]
KOLOM_PETUNJUK = [
    ("judul", "Judul *", "teks", "Motor mirip terlihat di parkiran pasar"),
    ("waktu", "Waktu", "waktu", None),
    ("lokasi", "Lokasi", "teks", "Alamat atau koordinat"),
    ("sumber", "Sumber", "pilih", ["Saya sendiri", "Saksi", "CCTV", "Iklan online", "Media sosial", "OSINT", "Polisi", "Lainnya"]),
    ("tautan", "Tautan", "teks", "https://…"),
    ("keyakinan", "Tingkat keyakinan", "pilih", ["Belum dicek", "Mungkin", "Kuat", "Terbukti salah"]),
    ("uraian", "Uraian", "panjang", "Tulis fakta yang terlihat, bukan dugaan"),
    ("lampiran", "Foto dan tangkapan layar", "lampiran", None),
]
KOLOM_KEJADIAN = [
    ("nama", "Nama pelapor", "teks", ""),
    ("kontak", "Kontak pelapor", "teks", "Nomor yang bisa dihubungi"),
    ("waktu", "Waktu kejadian", "teks", "10-12-2026 sekitar 02.00"),
    ("tempat", "Tempat kejadian", "teks", "Alamat lengkap"),
    ("kota", "Kota pencarian", "teks", "Dipakai saat mencari iklan"),
    ("nomor_lp", "Nomor laporan polisi", "teks", "Tertera di surat tanda terima laporan"),
    ("penyidik", "Kantor polisi / penyidik", "teks", ""),
    ("kronologi", "Kronologi", "panjang", "Urutkan dari terakhir kali barang terlihat"),
]
PEMERIKSA = {"plat": inti.normal_plat, "rangka": inti.normal_seri, "mesin": inti.normal_seri,
             "imei": inti.normal_imei, "nomor": inti.normal_telepon}

LANGKAH = [
    ("lapor", "Buat laporan di Polsek/Polres dan simpan surat tanda terimanya"),
    ("dokumen", "Siapkan KTP, STNK, dan BPKB (atau surat keterangan leasing)"),
    ("blokir_stnk", "Minta pemblokiran data kendaraan di Samsat dengan surat laporan polisi"),
    ("asuransi", "Hubungi asuransi atau leasing. Batas waktu klaim biasanya pendek"),
    ("hp", "Bila HP ikut hilang: kunci lewat Google/Apple, blokir kartu SIM, lalu tanya operator soal blokir IMEI"),
    ("akun", "Ganti kata sandi dan hubungi bank bila HP atau dompet ikut hilang"),
    ("cctv", "Minta rekaman CCTV sekitar secepatnya, sebelum tertimpa rekaman baru"),
    ("sebar", "Sebarkan selebaran ke grup warga, komunitas motor, bengkel, dan parkiran"),
    ("pantau", "Cek iklan barang bekas setiap hari"),
]
# Kolom yang hanya muncul untuk jenis barang tertentu; kolom lain selalu tampil.
KHUSUS_JENIS = {"plat": ["Sepeda motor"], "rangka": ["Sepeda motor"], "mesin": ["Sepeda motor"], "imei": ["HP"],
                "seri": ["HP", "Laptop", "Lainnya"]}

# Jalan pintas tiap langkah: (tulisan tombol, nama halaman atau alamat).
BANTUAN = {
    "lapor": ("Siapkan berkas laporan", "Berkas laporan"), "dokumen": ("Buka data barang", "Barang hilang"),
    "blokir_stnk": ("Buat PDF ringkasan", "Berkas laporan"), "asuransi": ("Buat PDF ringkasan", "Berkas laporan"),
    "hp": ("Buka Temukan HP saya", "https://www.google.com/android/find"), "akun": ("Cek rekening", "https://cekrekening.id"),
    "cctv": ("Buat surat CCTV", "CCTV publik"), "sebar": ("Buat selebaran", "Berkas laporan"),
    "pantau": ("Cari iklan sekarang", "Cari internet"),
}

LAYANAN = [
    ("Google: Temukan HP saya", "https://www.google.com/android/find"),
    ("Apple: Temukan iPhone", "https://www.icloud.com/find"),
    ("Cek / laporkan nomor HP", "https://aduannomor.id"),
    ("Cek / laporkan rekening", "https://cekrekening.id"),
    ("Perkembangan penyidikan (SP2HP)", "https://sp2hp.bareskrim.polri.go.id"),
]


def buka(url):
    QDesktopServices.openUrl(QUrl(url))


def label(teks, nama=""):
    w = QLabel(teks)
    w.setWordWrap(True)
    w.setObjectName(nama)
    return w


def tombol(teks, aksi, utama=False, ikon=None):
    w = QPushButton(teks)
    if ikon:
        w.setIcon(tema.ikon(ikon, "#FFFFFF" if utama else tema.RAMBU, ukuran=16))
        w.setIconSize(QSize(16, 16))
    w.clicked.connect(lambda: aksi())
    if utama:
        w.setObjectName("utama")
    return w


def buang(w):
    w.hide()
    w.deleteLater()


def kartu():
    """Satu bagian halaman, dipisah garis tipis dari bagian sebelumnya."""
    f = QFrame()
    f.setObjectName("kartu")
    tata = QVBoxLayout(f)
    tata.setContentsMargins(20, 16, 20, 16)
    tata.setSpacing(11)
    return f, tata


class Tabel(QTableWidget):
    """Kolom pertama lebih lebar karena memuat nama atau judul."""

    def resizeEvent(self, e):
        super().resizeEvent(e)
        lebar, n = self.viewport().width(), self.columnCount()
        pertama = int(lebar * 0.34)
        self.setColumnWidth(0, pertama)
        for i in range(1, n):
            self.setColumnWidth(i, (lebar - pertama) // (n - 1))


def siapkan_tabel(kolom):
    t = Tabel(0, len(kolom))
    t.setHorizontalHeaderLabels(kolom)
    t.setSelectionBehavior(QTableWidget.SelectionBehavior.SelectRows)
    t.setSelectionMode(QTableWidget.SelectionMode.SingleSelection)
    t.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)
    t.setShowGrid(False)
    t.setWordWrap(False)
    t.verticalHeader().hide()
    t.verticalHeader().setDefaultSectionSize(44)
    t.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Fixed)
    t.horizontalHeader().setStretchLastSection(True)
    t.horizontalHeader().setDefaultAlignment(Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter)
    t.horizontalHeader().setHighlightSections(False)
    return t


class Lampiran(QWidget):
    def __init__(self, gudang, isi):
        super().__init__()
        self.gudang, self.isi = gudang, list(isi or [])
        tata = QVBoxLayout(self)
        tata.setContentsMargins(0, 0, 0, 0)
        self.daftar = QListWidget()
        self.daftar.setFixedHeight(74)
        self.daftar.itemDoubleClicked.connect(lambda: self.lihat())
        baris = QHBoxLayout()
        for t, a in (("Tambah berkas…", self.tambah), ("Buka", self.lihat), ("Lepas", self.lepas)):
            baris.addWidget(tombol(t, a))
        baris.addStretch()
        tata.addWidget(self.daftar)
        tata.addLayout(baris)
        self.segarkan()

    def segarkan(self):
        self.daftar.clear()
        self.daftar.addItems([x["nama"] for x in self.isi])

    def tambah(self):
        berkas, _ = QFileDialog.getOpenFileNames(self, "Pilih foto atau dokumen")
        for f in berkas:
            try:
                self.isi.append(self.gudang.lampirkan(f))
            except OSError as e:
                QMessageBox.warning(self, "Berkas gagal disalin", f"{f}\n\n{e}")
        self.segarkan()

    def lihat(self):
        i = self.daftar.currentRow()
        if i >= 0:
            QDesktopServices.openUrl(QUrl.fromLocalFile(str(self.gudang.bukti / self.isi[i]["berkas"])))

    def lepas(self):
        i = self.daftar.currentRow()
        if i >= 0:
            del self.isi[i]
            self.segarkan()


class Formulir(QWidget):
    """Formulir yang dibangun dari daftar kolom."""

    def __init__(self, kolom, data, gudang):
        super().__init__()
        self.kolom, self.medan = kolom, {}
        tata = QFormLayout(self)
        tata.setVerticalSpacing(10)
        tata.setFieldGrowthPolicy(QFormLayout.FieldGrowthPolicy.AllNonFixedFieldsGrow)
        for kunci, judul, tipe, opsi in kolom:
            nilai = data.get(kunci)
            if tipe == "pilih":
                w = QComboBox()
                w.addItems(opsi)
                w.setCurrentText(nilai or opsi[0])
            elif tipe == "panjang":
                w = QPlainTextEdit(nilai or "")
                w.setPlaceholderText(opsi)
                w.setFixedHeight(84)
                w.setTabChangesFocus(True)
            elif tipe == "lampiran":
                w = Lampiran(gudang, nilai)
            else:
                w = QLineEdit()
                if tipe == "uang":
                    w.setText(inti.rupiah(nilai) if nilai else "")
                elif tipe == "waktu":
                    w.setText(nilai or f"{datetime.now():%Y-%m-%d %H:%M}")
                    w.setPlaceholderText("2026-12-31 14:30")
                else:
                    w.setText(nilai or "")
                if opsi:
                    w.setPlaceholderText(opsi)
            self.medan[kunci] = w
            tata.addRow(judul, w)
        self.tata_form = tata
        if "jenis" in self.medan and "plat" in self.medan:
            self.medan["jenis"].currentTextChanged.connect(self.sesuaikan)
            self.sesuaikan(self.medan["jenis"].currentText())

    def sesuaikan(self, jenis):
        """Sembunyikan nomor yang tidak relevan, kecuali sudah terisi."""
        for kunci, berlaku in KHUSUS_JENIS.items():
            w = self.medan[kunci]
            self.tata_form.setRowVisible(w, jenis in berlaku or bool(w.text().strip()))

    def mentah(self):
        """Isi apa adanya, untuk mengetahui apakah ada yang berubah."""
        ambil = {QComboBox: lambda w: w.currentText(), QPlainTextEdit: lambda w: w.toPlainText(), QLineEdit: lambda w: w.text(),
                 Lampiran: lambda w: [x["berkas"] for x in w.isi]}
        return {k: ambil[type(w)](w) for k, w in self.medan.items()}

    def nilai(self):
        """Baca dan periksa isi. ValueError memuat nama kolom yang bermasalah."""
        hasil = {}
        for kunci, judul, tipe, _ in self.kolom:
            w, nama = self.medan[kunci], judul.rstrip(" *")
            if tipe == "pilih":
                hasil[kunci] = w.currentText()
                continue
            if tipe == "lampiran":
                hasil[kunci] = w.isi
                continue
            teks = (w.toPlainText() if tipe == "panjang" else w.text()).strip()
            try:
                if judul.endswith("*") and not teks:
                    raise ValueError("Wajib diisi.")
                if tipe == "uang":
                    teks = inti.baca_rupiah(teks)
                elif tipe == "waktu" and teks:
                    try:
                        datetime.strptime(teks, "%Y-%m-%d %H:%M")
                    except ValueError:
                        raise ValueError("Tulis seperti 2026-12-31 14:30.") from None
                elif teks and kunci in PEMERIKSA:
                    teks = PEMERIKSA[kunci](teks)
                elif teks and kunci == "tautan" and not teks.lower().startswith(("http://", "https://")):
                    raise ValueError("Tautan harus diawali http:// atau https://.")
            except ValueError as e:
                w.setFocus()
                raise ValueError(f"{nama}: {e}") from None
            hasil[kunci] = teks
        return hasil


class DialogCatatan(QDialog):
    def __init__(self, induk, judul, kolom, data, gudang):
        super().__init__(induk)
        self.setWindowTitle(judul)
        self.resize(620, min(720, 170 + 52 * len(kolom)))
        self.formulir = Formulir(kolom, data, gudang)
        self.formulir.setObjectName("halaman")
        gulir = QScrollArea()
        gulir.setWidgetResizable(True)
        gulir.setFrameShape(QFrame.Shape.NoFrame)
        gulir.setWidget(self.formulir)
        kotak = QDialogButtonBox()
        simpan = kotak.addButton("Simpan", QDialogButtonBox.ButtonRole.AcceptRole)
        simpan.setObjectName("utama")
        kotak.addButton("Batal", QDialogButtonBox.ButtonRole.RejectRole)
        kotak.accepted.connect(self.simpan)
        kotak.rejected.connect(self.reject)
        tata = QVBoxLayout(self)
        tata.addWidget(gulir)
        tata.addWidget(kotak)
        self.awal = self.formulir.mentah()

    def reject(self):
        if self.formulir.mentah() != self.awal:
            kotak = QMessageBox(QMessageBox.Icon.Question, "Buang perubahan?", "Isian yang belum disimpan akan hilang.", parent=self)
            buang_ = kotak.addButton("Buang", QMessageBox.ButtonRole.DestructiveRole)
            kotak.setEscapeButton(kotak.addButton("Lanjut mengisi", QMessageBox.ButtonRole.RejectRole))
            kotak.exec()
            if kotak.clickedButton() is not buang_:
                return
        super().reject()

    def simpan(self):
        try:
            self.hasil = self.formulir.nilai()
        except ValueError as e:
            QMessageBox.warning(self, "Periksa isian", str(e))
            return
        self.accept()


class Halaman(QWidget):
    def __init__(self, jendela, judul, sub):
        super().__init__()
        self.jendela, self.g = jendela, jendela.g
        self.setObjectName("halaman")
        self.tata = QVBoxLayout(self)
        self.tata.setContentsMargins(32, 12, 32, 28)
        self.tata.setSpacing(14)
        self.setMaximumWidth(1180)
        atas = QWidget()
        atas.setSizePolicy(QSizePolicy.Policy.Preferred, QSizePolicy.Policy.Maximum)
        kepala = QVBoxLayout(atas)
        kepala.setContentsMargins(0, 0, 0, 0)
        kepala.setSpacing(3)
        kepala.addWidget(label(judul, "judul"))
        kepala.addWidget(label(sub, "sub"))
        self.tata.addWidget(atas)

    def segarkan(self):
        pass

    def tulis_pdf(self, nama, isi):
        tujuan, _ = QFileDialog.getSaveFileName(self, "Simpan PDF", nama, "PDF (*.pdf)")
        if not tujuan:
            return
        if cetak_pdf(isi, tujuan):
            QDesktopServices.openUrl(QUrl.fromLocalFile(tujuan))
        else:
            QMessageBox.warning(self, "PDF gagal dibuat", "Tutup berkas itu bila sedang terbuka, atau pilih folder lain.")


def sejak(waktu, kini=None):
    """'Hari ini', 'Kemarin', atau '5 hari lalu' dari teks 'YYYY-MM-DD HH:MM'."""
    if not waktu:
        return "Belum"
    hari = ((kini or datetime.now()).date() - datetime.strptime(waktu[:10], "%Y-%m-%d").date()).days
    return "Hari ini" if hari <= 0 else "Kemarin" if hari == 1 else f"{hari} hari lalu"


class HalamanRingkasan(Halaman):
    def __init__(self, j):
        super().__init__(j, "Ringkasan", "Posisi kasus Anda dan langkah berikutnya.")
        self.batang = None  # disaring di eventFilter sebelum dibuat
        self.papan = tema.Papan()
        isi = QHBoxLayout(self.papan)
        isi.setContentsMargins(28, 24, 28, 34)
        isi.setSpacing(26)
        kiri = QVBoxLayout()
        kiri.setSpacing(8)
        self.plat = tema.Plat()
        self.plat.setCursor(Qt.CursorShape.PointingHandCursor)
        self.plat.setToolTip("Klik untuk menyalin plat nomor")
        self.plat.installEventFilter(self)
        self.nama = label("", "papanJudul")
        self.hilang = label("", "papanTeks")
        for w in (self.plat, self.nama, self.hilang):
            kiri.addWidget(w)
        kiri.addStretch()
        kanan = QVBoxLayout()
        kanan.setSpacing(2)
        self.hitung = label("", "hitung")
        self.hitung_ket = label("", "papanTeks")
        for w in (self.hitung, self.hitung_ket):
            w.setAlignment(Qt.AlignmentFlag.AlignRight)
            kanan.addWidget(w)
        kanan.addStretch()
        isi.addLayout(kiri, 3)
        isi.addLayout(kanan, 2)
        self.tata.addWidget(self.papan)
        self.sejak_hilang = None
        self.detak = QTimer(self)
        self.detak.timeout.connect(self.hitung_ulang)

        f, t = kartu()
        self.kemajuan = label("", "bagian")
        t.addWidget(self.kemajuan)
        self.jalan = jalan.Jalan([teks for _, teks in LANGKAH])
        self.jalan.dipilih.connect(self.pilih_langkah)
        self.jalan.ditandai.connect(self.tandai)
        t.addWidget(self.jalan)
        self.petunjuk_langkah = label("", "sub")
        self.langkah = label("", "langkahTeks")
        t.addWidget(self.petunjuk_langkah)
        t.addWidget(self.langkah)
        baris = QHBoxLayout()
        self.aksi_langkah = tombol("", self.kerjakan, True)
        self.bantuan = tombol("", self.bantu)
        baris.addWidget(self.aksi_langkah)
        baris.addWidget(self.bantuan)
        baris.addStretch()
        t.addLayout(baris)
        self.tata.addWidget(f)
        self.pilihan_langkah = None

        bawah = QHBoxLayout()
        bawah.setSpacing(14)
        f, t = kartu()
        t.addWidget(label("Semua langkah", "bagian"))
        # Lebar pembatas ini dipakai untuk melipat teks kotak centang.
        self.batang = QFrame()
        self.batang.setFixedHeight(1)
        t.addWidget(self.batang)
        daftar = QVBoxLayout()
        daftar.setSpacing(0)
        selesai = self.g.ambil("langkah", [])
        self.centang = {}
        for kunci, teks in LANGKAH:
            c = QCheckBox(teks)
            c.setAccessibleName(teks)
            c.setSizePolicy(QSizePolicy.Policy.Ignored, QSizePolicy.Policy.Fixed)
            c.setChecked(kunci in selesai)
            c.toggled.connect(self.simpan_langkah)
            self.centang[kunci] = c
            daftar.addWidget(c)
        t.addLayout(daftar)
        t.addStretch()
        self.batang.installEventFilter(self)
        bawah.addWidget(f, 5)

        f, t = kartu()
        t.addWidget(label("Isi kasus", "bagian"))
        baris_angka = QVBoxLayout()
        baris_angka.setSpacing(0)
        self.angka = {}
        for kunci, nama, tujuan in (("rugi", "Nilai belum kembali", "Barang hilang"), ("barang", "Barang dicari", "Barang hilang"),
                                    ("petunjuk", "Petunjuk terkumpul", "Petunjuk"), ("nomor", "Nomor dicatat", "Nomor telepon"),
                                    ("layak", "Iklan layak dicek", "Cari internet"), ("cari", "Terakhir mencari", "Cari internet")):
            w = tombol("", lambda n=tujuan: self.jendela.buka_halaman(n))
            w.setObjectName("baris")
            w.setMinimumHeight(40)
            w.setCursor(Qt.CursorShape.PointingHandCursor)
            w.setAccessibleName(f"{nama}, buka {tujuan}")
            dalam = QHBoxLayout(w)
            dalam.setContentsMargins(4, 0, 4, 0)
            self.angka[kunci] = label("", "angka")
            self.angka[kunci].setWordWrap(False)
            judul = label(nama)
            judul.setWordWrap(False)
            for anak in (judul, self.angka[kunci]):
                anak.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents)
            dalam.addWidget(judul)
            dalam.addStretch()
            dalam.addWidget(self.angka[kunci])
            baris_angka.addWidget(w)
        t.addLayout(baris_angka)
        t.addSpacing(14)
        t.addWidget(label("Layanan resmi", "bagian"))
        tautan = QVBoxLayout()
        tautan.setSpacing(0)
        for nama, url in LAYANAN:
            w = tombol(nama, lambda u=url: buka(u), ikon="keluar")
            w.setObjectName("tautan")
            tautan.addWidget(w)
        t.addLayout(tautan)
        t.addStretch()
        bawah.addWidget(f, 3)
        self.tata.addLayout(bawah)
        self.tata.addStretch()

    def eventFilter(self, objek, e):
        # Pembatas selebar kolomnya, jadi perubahan ukurannya menandai lebar baru yang sudah pasti.
        if objek is self.batang and e.type() == QEvent.Type.Resize:
            self.lipat_langkah()
        elif objek is self.plat and e.type() == QEvent.Type.MouseButtonRelease:
            QApplication.clipboard().setText(self.plat.teks)
            self.plat.setToolTip("Plat disalin")
            QToolTip.showText(e.globalPosition().toPoint(), "Plat disalin", self.plat)
        return super().eventFilter(objek, e)

    def lipat_langkah(self):
        """QCheckBox tidak bisa melipat teks sendiri, jadi barisnya disesuaikan dengan lebar kolom."""
        lebar = self.batang.width() - 40
        for kunci, teks in LANGKAH:
            c, baris = self.centang[kunci], [""]
            for kata in teks.split():
                calon = f"{baris[-1]} {kata}".strip()
                if baris[-1] and c.fontMetrics().horizontalAdvance(calon) > lebar:
                    baris.append(kata)
                else:
                    baris[-1] = calon
            c.setText("\n".join(baris))

    def simpan_langkah(self):
        self.g.atur("langkah", [k for k, c in self.centang.items() if c.isChecked()])
        self.pilihan_langkah = None  # lanjut ke langkah berikutnya yang belum beres
        self.segarkan()

    def berikutnya(self):
        return next((k for k, c in self.centang.items() if not c.isChecked()), None)

    def terpilih(self):
        """Kunci langkah yang sedang ditampilkan di bawah jalan."""
        return self.pilihan_langkah or self.berikutnya() or LANGKAH[-1][0]

    def pilih_langkah(self, i):
        self.pilihan_langkah = LANGKAH[i][0]
        self.tampilkan_langkah()

    def tandai(self, i):
        if self.ada_barang:
            c = self.centang[LANGKAH[i][0]]
            c.setChecked(not c.isChecked())

    def kerjakan(self):
        if not self.ada_barang:
            self.jendela.buka_halaman("Barang hilang")
            self.jendela.halaman[1][1].tambah()
        else:
            c = self.centang[self.terpilih()]
            c.setChecked(not c.isChecked())

    def bantu(self):
        _, tujuan = BANTUAN[self.terpilih()]
        buka(tujuan) if tujuan.startswith("https://") else self.jendela.buka_halaman(tujuan)

    def tampilkan_langkah(self):
        kunci = self.terpilih()
        i = [k for k, _ in LANGKAH].index(kunci)
        beres = self.centang[kunci].isChecked()
        self.jalan.atur([c.isChecked() for c in self.centang.values()], i)
        self.petunjuk_langkah.setVisible(self.ada_barang)
        self.bantuan.setVisible(self.ada_barang)
        if not self.ada_barang:
            self.langkah.setText("Catat barang yang hilang untuk mulai berjalan.")
            self.aksi_langkah.setText("Catat barang pertama")
            return
        status = "sudah selesai" if beres else "langkah berikutnya" if kunci == self.berikutnya() else "belum dikerjakan"
        if not self.berikutnya():
            status = "semua langkah selesai, teruskan memantau iklan"
        self.petunjuk_langkah.setText(f"Patok {i + 1}: {status}")
        self.langkah.setText(dict(LANGKAH)[kunci])
        self.aksi_langkah.setText("Batalkan tanda selesai" if beres else "Tandai selesai")
        self.bantuan.setText(BANTUAN[kunci][0])

    def hitung_ulang(self):
        if self.sejak_hilang:
            self.hitung.setText(jalan.lama(self.sejak_hilang))

    def showEvent(self, e):
        self.detak.start(1000)
        super().showEvent(e)

    def hideEvent(self, e):
        self.detak.stop()
        super().hideEvent(e)

    def segarkan(self):
        semua = self.g.daftar("barang")
        dicari = [b for b in semua if b.get("status") != "Sudah kembali"]
        self.angka["rugi"].setText(inti.rupiah(sum(b.get("nilai") or 0 for b in dicari)))
        self.angka["barang"].setText(str(len(dicari)))
        for k in ("nomor", "petunjuk"):
            self.angka[k].setText(str(len(self.g.daftar(k))))
        cari = self.g.ambil("cari_terakhir", {})
        self.angka["layak"].setText(str(cari.get("layak", 0)))
        self.angka["cari"].setText(sejak(cari.get("waktu")))
        n = sum(c.isChecked() for c in self.centang.values())
        self.kemajuan.setText(f"Jalan penanganan: {n} dari {len(LANGKAH)} langkah selesai")

        self.ada_barang = bool(semua)
        utama = next((b for b in dicari if b.get("plat")), dicari[0] if dicari else None)
        k = self.g.ambil("kejadian", {})
        self.plat.atur(utama.get("plat", "") if utama else "")
        if utama:
            self.nama.setText(" ".join(x for x in (utama["nama"], utama.get("warna", "").lower()) if x))
            rincian = [f"Hilang {k['waktu']}" if k.get("waktu") else "", k.get("tempat", "")]
            if len(dicari) > 1:
                rincian.append(f"Ditambah {len(dicari) - 1} barang lain yang masih dicari")
            self.hilang.setText("\n".join(x for x in rincian if x) or "Isi waktu dan tempat kejadian di Berkas laporan.")
        elif semua:
            self.nama.setText("Semua barang sudah kembali")
            self.hilang.setText("Kabari penyidik agar laporannya bisa ditutup.")
        else:
            self.nama.setText("Mulai dari barang yang hilang")
            self.hilang.setText("Plat, nomor rangka, dan fotonya dipakai di semua pencarian dan berkas laporan.")
        self.sejak_hilang = jalan.waktu_hilang(k.get("waktu")) if utama else None
        self.hitung.setVisible(bool(self.sejak_hilang))
        self.hitung_ket.setVisible(bool(utama))
        self.hitung_ket.setText("sejak hilang" if self.sejak_hilang else
                                "Isi Waktu kejadian di Berkas laporan\nagar lamanya hilang terhitung.")
        self.hitung_ulang()
        self.tampilkan_langkah()


class HalamanTabel(Halaman):
    """Halaman daftar dengan tambah, ubah, hapus, dan tombol khusus."""

    def __init__(self, j, judul, sub, jenis, satuan, kolom, tampil, kosong, tambahan=()):
        super().__init__(j, judul, sub)
        self.jenis, self.satuan, self.kolom, self.tampil = jenis, satuan, kolom, tampil
        self.linimasa = None
        baris = QHBoxLayout()
        baris.addWidget(tombol(f"Tambah {satuan}", self.tambah, True, "tambah"))
        self.perlu_pilihan = [tombol("Ubah", self.ubah), tombol("Hapus", self.hapus)]
        for nama, aksi in tambahan:
            self.perlu_pilihan.append(tombol(nama, lambda a=aksi: a(self.terpilih())))
        for b in self.perlu_pilihan:
            baris.addWidget(b)
        baris.addStretch()
        self.tata.addLayout(baris)
        self.kosong = label(kosong, "kosong")
        self.tata.addWidget(self.kosong)
        self.tabel = siapkan_tabel([t[0] for t in tampil])
        self.tabel.doubleClicked.connect(lambda: self.ubah())
        self.tabel.itemSelectionChanged.connect(self.atur_tombol)
        self.tata.addWidget(self.tabel, 1)
        self.tata.addStretch()

    def pasang_linimasa(self):
        self.linimasa = jalan.Linimasa()
        self.linimasa.dipilih.connect(self.tabel.selectRow)
        self.tata.insertWidget(self.tata.indexOf(self.tabel), self.linimasa)

    def atur_tombol(self):
        if self.linimasa:
            self.linimasa.pilih = self.tabel.currentRow() if self.tabel.selectedItems() else -1
            self.linimasa.update()
        for b in self.perlu_pilihan:
            b.setEnabled(self.terpilih() is not None)

    def terpilih(self):
        i = self.tabel.currentRow()
        return self.data[i] if self.tabel.selectedItems() and 0 <= i < len(self.data) else None

    def segarkan(self):
        self.data = self.g.daftar(self.jenis)
        self.tabel.clearSelection()
        self.tabel.setRowCount(len(self.data))
        for r, d in enumerate(self.data):
            for c, (_, baca) in enumerate(self.tampil):
                teks = str(baca(d) or "–")
                sel = QTableWidgetItem(teks)
                sel.setToolTip(teks)
                if teks in tema.WARNA_STATUS:
                    sel.setIcon(tema.titik(tema.WARNA_STATUS[teks]))
                self.tabel.setItem(r, c, sel)
        self.kosong.setVisible(not self.data)
        self.tabel.setVisible(bool(self.data))
        if self.linimasa:
            self.linimasa.atur(self.data, jalan.waktu_hilang(self.g.ambil("kejadian", {}).get("waktu")))
        for b in self.perlu_pilihan:
            b.setVisible(bool(self.data))
        self.atur_tombol()

    def sunting(self, data):
        d = DialogCatatan(self, f"{'Ubah' if data.get('id') else 'Tambah'} {self.satuan}", self.kolom, data, self.g)
        if d.exec():
            self.g.simpan(self.jenis, {**data, **d.hasil})
            self.segarkan()

    def tambah(self):
        self.sunting({})

    def ubah(self):
        if self.terpilih():
            self.sunting(self.terpilih())

    def hapus(self):
        d = self.terpilih()
        kotak = QMessageBox(QMessageBox.Icon.Question, f"Hapus {self.satuan}?",
                            f"“{self.tampil[0][1](d)}” akan dihapus dari catatan dan tidak bisa dikembalikan.", parent=self)
        ya = kotak.addButton("Hapus", QMessageBox.ButtonRole.DestructiveRole)
        kotak.addButton("Batal", QMessageBox.ButtonRole.RejectRole)
        kotak.exec()
        if kotak.clickedButton() is ya:
            self.g.hapus(self.jenis, d["id"])
            self.segarkan()


class HalamanCari(Halaman):
    def __init__(self, j):
        super().__init__(j, "Cari barang", "Cari di situs jual beli, lalu periksa apakah iklannya cocok dengan barang Anda.")
        f, t = kartu()
        t.addWidget(label("1. Buka pencarian", "bagian"))
        self.pilih = QComboBox()
        self.pilih.currentIndexChanged.connect(self.buat_tautan)
        t.addWidget(self.pilih)
        self.kisi = QGridLayout()
        t.addLayout(self.kisi)
        self.tata.addWidget(f)

        f, t = kartu()
        t.addWidget(label("2. Periksa iklan", "bagian"))
        self.teks = QPlainTextEdit()
        self.teks.setPlaceholderText("Tempel judul dan isi iklan di sini")
        self.teks.setFixedHeight(120)
        self.harga = QLineEdit()
        self.harga.setPlaceholderText("Harga iklan, misalnya 4jt")
        self.url = QLineEdit()
        self.url.setPlaceholderText("Tautan iklan (https://…)")
        baris = QHBoxLayout()
        baris.addWidget(self.harga, 1)
        baris.addWidget(self.url, 2)
        t.addWidget(self.teks)
        t.addLayout(baris)
        aksi = QHBoxLayout()
        aksi.addWidget(tombol("Periksa kecocokan", self.periksa, True))
        self.simpan_tombol = tombol("Simpan sebagai petunjuk", self.simpan)
        self.simpan_tombol.setEnabled(False)
        aksi.addWidget(self.simpan_tombol)
        aksi.addStretch()
        t.addLayout(aksi)
        self.hasil = label("", "")
        self.hasil.setTextFormat(Qt.TextFormat.PlainText)
        t.addWidget(self.hasil)
        self.tata.addWidget(f)
        self.tata.addWidget(label("Bila iklan tampak cocok, simpan tangkapan layarnya dan serahkan ke polisi. "
                                  "Jangan menemui penjual sendirian atau mengirim uang.", "sub"))
        self.tata.addStretch()
        for w in (self.harga, self.url):
            w.textChanged.connect(self.batalkan_hasil)
        self.teks.textChanged.connect(self.batalkan_hasil)

    def batalkan_hasil(self):
        self.hasil.clear()
        self.simpan_tombol.setEnabled(False)

    def segarkan(self):
        lama = (self.pilih.currentData() or {}).get("id")
        self.pilih.blockSignals(True)
        self.pilih.clear()
        for b in self.g.daftar("barang"):
            self.pilih.addItem(f"{b['nama']} ({b['plat']})" if b.get("plat") else b["nama"], b)
            if b["id"] == lama:
                self.pilih.setCurrentIndex(self.pilih.count() - 1)
        self.pilih.blockSignals(False)
        self.buat_tautan()

    def buat_tautan(self):
        self.batalkan_hasil()
        while self.kisi.count():
            buang(self.kisi.takeAt(0).widget())
        b = self.pilih.currentData()
        if not b:
            self.kisi.addWidget(label("Tambahkan barang dulu di menu Barang hilang.", "sub"), 0, 0)
            return
        for i, (nama, url) in enumerate(inti.tautan_cari(b, self.g.ambil("kejadian", {}).get("kota", ""))):
            self.kisi.addWidget(tombol(nama, lambda u=url: buka(u), ikon="keluar"), i // 3, i % 3)

    def periksa(self):
        b, teks = self.pilih.currentData(), self.teks.toPlainText().strip()
        if not b or not teks:
            QMessageBox.information(self, "Belum lengkap", "Pilih barang dan tempel isi iklan dulu.")
            return
        try:
            harga = inti.baca_rupiah(self.harga.text())
        except ValueError as e:
            QMessageBox.warning(self, "Periksa isian", f"Harga iklan: {e}")
            return
        self.tingkat, alasan = inti.cocokkan_iklan(teks, b, harga)
        self.hasil.setText(f"Kecocokan: {self.tingkat}\n" + "\n".join(f"•  {a}" for a in alasan or ["Tidak ada ciri yang sama"]))
        self.simpan_tombol.setEnabled(True)

    def simpan(self):
        url = self.url.text().strip()
        if url and not url.lower().startswith(("http://", "https://")):
            QMessageBox.warning(self, "Periksa isian", "Tautan harus diawali http:// atau https://.")
            return
        self.g.simpan("petunjuk", {
            "judul": f"Iklan mirip {self.pilih.currentData()['nama']}", "waktu": f"{datetime.now():%Y-%m-%d %H:%M}",
            "sumber": "Iklan online", "tautan": url,
            "keyakinan": "Kuat" if self.tingkat == "Sangat kuat" else "Belum dicek", "lampiran": [],
            "uraian": f"{self.hasil.text()}\nHarga: {self.harga.text() or '-'}\n\nIsi iklan:\n{self.teks.toPlainText().strip()}"})
        self.simpan_tombol.setEnabled(False)
        self.hasil.setText("Tersimpan di menu Petunjuk. Tambahkan tangkapan layar iklannya di sana.")


def jadi_tautan(baris):
    """Ubah satu baris keluaran menjadi HTML aman dengan tautan yang bisa diklik."""
    hasil, akhir = [], 0
    for m in re.finditer(r"https?://\S+", baris):
        url = teks = m[0]
        if url.startswith("https://www.google.com/search?"):
            teks = "Google: " + parse_qs(urlsplit(url).query).get("q", [url])[0][:110]
        hasil += [html.escape(baris[akhir:m.start()]), f'<a href="{html.escape(url)}">{html.escape(teks)}</a>']
        akhir = m.end()
    isi = "".join(hasil) + html.escape(baris[akhir:])
    return f'<span style="white-space:pre-wrap">{isi or "&nbsp;"}</span>'


class Sinyal(QObject):
    """Jembatan dari thread kerja ke tampilan."""
    baris = pyqtSignal(str)
    selesai = pyqtSignal(str)


class HalamanOsint(Halaman):
    """Satu kotak isian, jenis dikenali otomatis, hasilnya tombol ke sumber publik."""

    def __init__(self, j):
        super().__init__(j, "OSINT", "Telusuri jejak di sumber publik. Tempel apa saja, aplikasi menyiapkan pencariannya.")
        f, t = kartu()
        t.addWidget(label("Telusuri jejak", "bagian"))
        baris = QHBoxLayout()
        self.isian = QLineEdit()
        self.isian.setPlaceholderText("Nomor HP, plat, username, nama toko, email, rekening, atau tautan iklan")
        self.isian.setClearButtonEnabled(True)
        self.isian.returnPressed.connect(self.telusuri)
        self.isian.textChanged.connect(self.tebak)
        baris.addWidget(self.isian, 1)
        self.tombol_cari = tombol("Telusuri", self.telusuri, True)
        baris.addWidget(self.tombol_cari)
        t.addLayout(baris)
        baris = QHBoxLayout()
        baris.addWidget(QLabel("Jenis"))
        self.jenis = QComboBox()
        self.jenis.addItems(osint.JENIS)
        self.jenis.activated.connect(lambda: self.telusuri())
        baris.addWidget(self.jenis, 1)
        self.catatan = QComboBox()
        self.catatan.activated.connect(self.dari_catatan)
        baris.addWidget(self.catatan, 1)
        t.addLayout(baris)
        self.hasil = label("", "bagian")
        self.ket = label("", "sub")
        for w in (self.hasil, self.ket):
            w.setTextFormat(Qt.TextFormat.PlainText)
            t.addWidget(w)
        self.kisi = QGridLayout()
        t.addLayout(self.kisi)
        self.judul_alat = label("Pemindai otomatis", "bagian")
        t.addWidget(self.judul_alat)
        self.kisi_alat = QGridLayout()
        self.kisi_alat.setColumnStretch(1, 1)
        t.addLayout(self.kisi_alat)
        baris = QHBoxLayout()
        self.status = label("", "sub")
        self.tombol_henti = tombol("Hentikan", self.hentikan)
        self.tombol_hasil = tombol("Buka folder hasil", lambda: QDesktopServices.openUrl(
            QUrl.fromLocalFile(str(self.folder_hasil))))
        baris.addWidget(self.status, 1)
        baris.addWidget(self.tombol_hasil)
        baris.addWidget(self.tombol_henti)
        t.addLayout(baris)
        self.keluaran = QTextBrowser()
        self.keluaran.setObjectName("keluaran")
        self.keluaran.setOpenExternalLinks(True)
        self.keluaran.setMinimumHeight(190)
        t.addWidget(self.keluaran)
        baris = QHBoxLayout()
        self.simpan_jejak = tombol("Simpan temuan…", self.simpan)
        self.ke_internet = tombol("Cari di seluruh internet", lambda: self.jendela.cari_internet(self.jejak[1], self.jejak[0]), ikon="internet")
        baris.addWidget(self.ke_internet)
        baris.addWidget(self.simpan_jejak)
        baris.addStretch()
        t.addLayout(baris)
        self.tata.addWidget(f)

        f, t = kartu()
        t.addWidget(label("Periksa foto", "bagian"))
        t.addWidget(label("Membaca waktu, perangkat, dan lokasi yang tersimpan di foto asli. Foto dari WhatsApp, Facebook, "
                          "atau situs jual beli biasanya sudah kehilangan data ini.", "sub"))
        baris = QHBoxLayout()
        self.tombol_foto = tombol("Pilih foto…", self.pilih_foto, True)
        baris.addWidget(self.tombol_foto)
        self.tombol_exif = tombol("Baca lengkap (ExifTool)", lambda: self.klik_alat("ExifTool"))
        baris.addWidget(self.tombol_exif)
        self.tombol_peta = tombol("Lihat di peta", lambda: buka(
            "https://www.google.com/maps/search/?api=1&query=" + quote_plus(self.titik)))
        self.simpan_foto = tombol("Simpan temuan…", self.simpan_dari_foto)
        baris.addWidget(self.tombol_peta)
        baris.addWidget(self.simpan_foto)
        baris.addStretch()
        t.addLayout(baris)
        self.hasil_foto = label("")
        self.hasil_foto.setTextFormat(Qt.TextFormat.PlainText)
        t.addWidget(self.hasil_foto)
        t.addWidget(label("Cari foto serupa di internet. Anda mengunggah fotonya sendiri di situs berikut:", "sub"))
        baris = QHBoxLayout()
        for nama, url in osint.SITUS_FOTO:
            baris.addWidget(tombol(nama, lambda u=url: buka(u), ikon="keluar"))
        baris.addStretch()
        t.addLayout(baris)
        self.tata.addWidget(f)
        self.tata.addWidget(label("Temuan OSINT adalah petunjuk, bukan bukti siapa pelakunya. Serahkan ke penyidik; jangan "
                                  "menyebarkan identitas orang atau mendatanginya sendiri.", "sub"))
        self.tata.addStretch()
        self.foto = self.titik = self.pekerja = None
        self.folder_hasil = self.g.folder / "hasil"
        self.sinyal = Sinyal()
        self.sinyal.baris.connect(lambda b: self.keluaran.append(jadi_tautan(b)))
        self.sinyal.selesai.connect(self.alat_selesai)
        self.tombol_peta.setEnabled(False)
        self.simpan_foto.setEnabled(False)
        for w in (self.tombol_henti, self.tombol_hasil, self.keluaran, self.status):
            w.hide()
        self.bersihkan()

    def segarkan(self):
        self.catatan.clear()
        self.catatan.addItem("Ambil dari catatan saya…")
        for b in self.g.daftar("barang"):
            for kunci, jenis in (("plat", "Plat nomor"), ("rangka", "Nomor rangka / mesin"),
                                 ("mesin", "Nomor rangka / mesin"), ("imei", "IMEI"), ("seri", "Nomor rangka / mesin")):
                if b.get(kunci):
                    self.catatan.addItem(f"{b['nama']}: {b[kunci]}", (b[kunci], jenis))
        for n in self.g.daftar("nomor"):
            self.catatan.addItem(f"{n.get('kaitan')}: {n['nomor']}", (n["nomor"], "Nomor HP"))

    def dari_catatan(self):
        pilihan = self.catatan.currentData()
        if pilihan:
            self.isian.setText(pilihan[0])
            self.jenis.setCurrentText(pilihan[1])
            self.telusuri()

    def bersihkan(self):
        self.jejak = None
        self.hasil.clear()
        self.ket.clear()
        self.simpan_jejak.setEnabled(False)
        self.ke_internet.setEnabled(False)
        self.tampilkan_alat(None)
        self.keluaran.clear()
        for w in (self.tombol_hasil, self.keluaran, self.status):
            w.hide()
        while self.kisi.count():
            buang(self.kisi.takeAt(0).widget())

    def tebak(self):
        self.bersihkan()
        jenis = osint.kenali(self.isian.text())
        if jenis:
            self.jenis.setCurrentText(jenis)

    def telusuri(self):
        self.bersihkan()
        jenis = self.jenis.currentText()
        try:
            nilai, ket, tautan = osint.telusuri(self.isian.text(), jenis)
        except ValueError as e:
            self.ket.setText(str(e))
            return
        self.jejak = (jenis, nilai)
        self.hasil.setText(f"{jenis}: {nilai}")
        if any(salin for _, _, salin in tautan):
            ket += " Tombol bertanda “salin” menyalin nomornya, tinggal tempel di situs yang terbuka."
        self.ket.setText(ket)
        for i, (nama, url, salin) in enumerate(tautan):
            self.kisi.addWidget(tombol(nama + (" (salin)" if salin else ""),
                                       lambda u=url, s=salin: self.buka(u, nilai if s else None), ikon="keluar"), i // 3, i % 3)
        self.simpan_jejak.setEnabled(True)
        self.ke_internet.setEnabled(jenis != "Tautan / iklan")
        pernah = jelajah.kaitan(nilai.lstrip("@"), jenis, self.g)
        if pernah:
            self.ket.setText(self.ket.text() + "\nSudah ada di catatan Anda: " + "; ".join(pernah) + ".")
        self.tampilkan_alat(jenis)

    def tampilkan_alat(self, jenis):
        while self.kisi_alat.count():
            buang(self.kisi_alat.takeAt(0).widget())
        cocok = [n for n, a in alat.ALAT.items() if a["untuk"] == jenis]
        self.judul_alat.setVisible(bool(cocok))
        for i, nama in enumerate(cocok):
            a = alat.ALAT[nama]
            self.kisi_alat.addWidget(tombol(f"{'Jalankan' if alat.lokasi(nama) else 'Pasang'} {nama}",
                                            lambda n=nama: self.klik_alat(n)), i, 0)
            self.kisi_alat.addWidget(label(f"{a['ket']} Waktu: {a['lama']}.", "sub"), i, 1)

    def klik_alat(self, nama):
        if self.pekerja:
            QMessageBox.information(self, "Masih berjalan", "Tunggu pemindai yang sedang berjalan, atau hentikan dulu.")
            return
        if alat.lokasi(nama):
            self.jalankan_alat(nama)
            return
        a = alat.ALAT[nama]
        sumber = "PyPI (pypi.org)" if "pip" in a else a["url"].split("/")[2]
        kotak = QMessageBox(QMessageBox.Icon.Question, f"Pasang {nama}?",
                            f"{nama} adalah program pihak ketiga. Aplikasi akan mengunduhnya dari {sumber} dan "
                            f"menyimpannya di folder data Anda.", parent=self)
        ya = kotak.addButton("Pasang", QMessageBox.ButtonRole.AcceptRole)
        kotak.addButton("Batal", QMessageBox.ButtonRole.RejectRole)
        kotak.exec()
        if kotak.clickedButton() is ya:
            self.mulai(nama, True, f"Memasang {nama}…", lambda p: p.pasang(nama), f"{nama} terpasang. Sekarang bisa dijalankan.")

    def jalankan_alat(self, nama):
        if nama == "ExifTool":
            nilai = self.foto or QFileDialog.getOpenFileName(self, "Pilih foto, video, atau dokumen")[0]
            if not nilai:
                return
        else:
            nilai = self.jejak[1].lstrip("@")
        hasil = self.folder_hasil = self.g.folder / "hasil" / f"{datetime.now():%Y%m%d-%H%M%S}-{nama.lower()}"
        self.mulai(nama, False, f"{nama} sedang memindai ({alat.ALAT[nama]['lama']})…",
                   lambda p: p.telusuri(nama, nilai, hasil),
                   "ExifTool selesai. Hasilnya ada di bawah." if nama == "ExifTool" else
                   f"{nama} selesai. Periksa hasilnya satu per satu, karena pemindai otomatis sering keliru.")

    def mulai(self, nama, memasang, status, kerja, sukses):
        self.alat_aktif, self.memasang = nama, memasang
        self.keluaran.clear()
        self.status.setText(status)
        for w in (self.tombol_henti, self.keluaran, self.status):
            w.show()
        self.tombol_hasil.hide()
        self.kunci(True)
        pekerja = self.pekerja = alat.Pekerja(self.sinyal.baris.emit)

        def jalan():
            try:
                kode = kerja(pekerja)
                pesan = sukses if not kode else f"{nama} berhenti dengan galat (kode {kode}). Lihat rinciannya di bawah."
            except alat.Dibatalkan:
                pesan = f"{nama} dihentikan."
            except Exception as e:
                pesan = f"{nama} gagal: {e}"
            self.sinyal.selesai.emit(pesan)

        self.thread_kerja = threading.Thread(target=jalan, daemon=True)
        self.thread_kerja.start()

    def kunci(self, ya):
        for w in (self.isian, self.jenis, self.catatan, self.tombol_cari, self.tombol_foto, self.tombol_exif,
                  self.simpan_jejak):
            w.setEnabled(not ya)
        for i in range(self.kisi_alat.count()):
            self.kisi_alat.itemAt(i).widget().setEnabled(not ya)

    def alat_selesai(self, pesan):
        self.pekerja = None
        self.kunci(False)
        self.simpan_jejak.setEnabled(bool(self.jejak))
        self.tombol_henti.hide()
        self.status.setText(pesan)
        self.tombol_hasil.setVisible(not self.memasang and self.folder_hasil.exists() and any(self.folder_hasil.iterdir()))
        if self.memasang:
            self.tampilkan_alat(self.jejak[0] if self.jejak else None)
        elif self.alat_aktif == "ExifTool":
            self.hasil_foto.setText(self.keluaran.toPlainText()[:12000])

    def hentikan(self):
        if self.pekerja:
            self.status.setText("Menghentikan…")
            self.pekerja.hentikan()

    def buka(self, url, salin):
        if salin:
            QApplication.clipboard().setText(salin)
        buka(url)

    def catat(self, data):
        d = DialogCatatan(self, "Simpan temuan", KOLOM_PETUNJUK, {"sumber": "OSINT", **data}, self.g)
        if d.exec():
            self.g.simpan("petunjuk", d.hasil)
            QMessageBox.information(self, "Tersimpan", "Temuan ada di menu Petunjuk dan ikut masuk PDF ringkasan kasus.")

    def simpan(self):
        jenis, nilai = self.jejak
        isi = self.keluaran.toPlainText().strip()[:8000]
        self.catat({"judul": f"{jenis}: {nilai}"[:120], "tautan": nilai if jenis == "Tautan / iklan" else "",
                    "uraian": f"Ditelusuri: {jenis} {nilai}\nYang ditemukan: " + (
                        f"\n\nKeluaran {self.alat_aktif} (belum diverifikasi):\n{isi}" if isi else "")})

    def pilih_foto(self):
        f, _ = QFileDialog.getOpenFileName(self, "Pilih foto", "", "Foto (*.jpg *.jpeg *.png *.webp *.tif *.tiff)")
        if f:
            self.periksa_foto(f)

    def periksa_foto(self, f):
        self.foto = self.titik = None
        try:
            info, self.titik = osint.baca_foto(f)
        except Exception:  # berkas gambar rusak bisa memunculkan beragam galat
            self.hasil_foto.setText("Foto tidak bisa dibaca. Berkasnya mungkin rusak atau bukan gambar.")
        else:
            self.foto = f
            teks = "\n".join(f"{a}: {b}" for a, b in info)
            self.hasil_foto.setText(teks if len(info) > 1 else teks + "\nTidak ada data waktu, perangkat, atau lokasi di foto ini.")
        self.tombol_peta.setEnabled(bool(self.titik))
        self.simpan_foto.setEnabled(bool(self.foto))

    def simpan_dari_foto(self):
        try:
            lampiran = [self.g.lampirkan(self.foto)]
        except OSError as e:
            QMessageBox.warning(self, "Berkas gagal disalin", str(e))
            return
        self.catat({"judul": f"Foto: {lampiran[0]['nama']}", "lokasi": self.titik or "",
                    "uraian": self.hasil_foto.text(), "lampiran": lampiran})


class HalamanInternet(Halaman):
    """Satu pencarian ke banyak sumber sekaligus, hasilnya dinilai dan bisa ditelusuri lebih lanjut."""

    def __init__(self, j):
        super().__init__(j, "Cari internet", "Satu pencarian ke mesin pencari, media sosial, situs jual beli, dan berita sekaligus.")
        f, t = kartu()
        baris = QHBoxLayout()
        self.isian = QLineEdit()
        self.isian.setPlaceholderText("Nama barang, plat, nomor HP, username, nama toko, atau email")
        self.isian.setClearButtonEnabled(True)
        self.isian.returnPressed.connect(self.cari)
        self.isian.textEdited.connect(self.tebak)
        baris.addWidget(self.isian, 1)
        self.tombol_cari = tombol("Cari", self.cari, True, "cari")
        self.tombol_henti = tombol("Hentikan", self.hentikan)
        self.tombol_henti.hide()
        self.tombol_kasus = tombol("Cari seluruh kasus", self.cari_kasus, ikon="barang")
        self.tombol_kasus.setToolTip("Mencari semua barang, plat, nomor rangka, dan nomor mencurigakan yang sudah Anda catat")
        baris.addWidget(self.tombol_cari)
        baris.addWidget(self.tombol_kasus)
        baris.addWidget(self.tombol_henti)
        t.addLayout(baris)
        baris = QHBoxLayout()
        self.jenis = QComboBox()
        self.jenis.addItems([jelajah.JENIS_BARANG, *(x for x in osint.JENIS if x != "Tautan / iklan")])
        self.catatan = QComboBox()
        self.catatan.activated.connect(self.dari_catatan)
        baris.addWidget(QLabel("Jenis"))
        baris.addWidget(self.jenis, 1)
        baris.addWidget(self.catatan, 1)
        t.addLayout(baris)
        baris = QHBoxLayout()
        baris.setSpacing(22)
        self.pilihan = {}
        for nama in jelajah.KELOMPOK:
            self.pilihan[nama] = QCheckBox(nama)
            self.pilihan[nama].setChecked(True)
            baris.addWidget(self.pilihan[nama])
        baris.addStretch()
        t.addLayout(baris)
        self.status = label("", "sub")
        self.batang = jalan.JalurCari()
        self.batang.hide()
        t.addWidget(self.status)
        t.addWidget(self.batang)
        self.tata.addWidget(f)

        self.kotak_saring = QWidget()
        baris = QHBoxLayout(self.kotak_saring)
        baris.setContentsMargins(0, 0, 0, 0)
        self.saring = QLineEdit()
        self.saring.setPlaceholderText("Saring hasil, misalnya: bekasi stnk")
        self.saring.setClearButtonEnabled(True)
        self.pilih_sumber, self.pilih_tampil = QComboBox(), QComboBox()
        self.pilih_sumber.addItem("Semua sumber")
        self.pilih_tampil.addItems(["Semua hasil", "Layak dicek", "Belum pernah dilihat", "Diabaikan"])
        self.jumlah = label("", "sub")
        baris.addWidget(self.saring, 2)
        baris.addWidget(self.pilih_sumber, 1)
        baris.addWidget(self.pilih_tampil, 1)
        baris.addWidget(self.jumlah, 1)
        self.saring.textChanged.connect(lambda: self.isi_tabel())
        self.pilih_sumber.activated.connect(lambda: self.isi_tabel())
        self.pilih_tampil.activated.connect(lambda: self.isi_tabel())
        self.tata.addWidget(self.kotak_saring)
        self.tabel = siapkan_tabel(["Hasil", "Sumber", "Harga", "Kecocokan"])
        self.tabel.setMinimumHeight(260)
        self.tabel.itemSelectionChanged.connect(self.tampilkan)
        self.tabel.doubleClicked.connect(lambda: self.buka_hasil())
        self.tata.addWidget(self.tabel, 1)

        self.rincian, t = kartu()
        self.judul_hasil = label("", "bagian")
        self.isi_hasil = label("")
        for w in (self.judul_hasil, self.isi_hasil):
            w.setTextFormat(Qt.TextFormat.PlainText)
            t.addWidget(w)
        baris = QHBoxLayout()
        self.tombol_buka = tombol("Buka halaman", self.buka_hasil, True)
        self.tombol_simpan = tombol("Simpan sebagai petunjuk", self.simpan)
        baris.addWidget(self.tombol_buka)
        baris.addWidget(self.tombol_simpan)
        self.tombol_abai = tombol("Abaikan", self.abaikan)
        baris.addWidget(self.tombol_abai)
        baris.addStretch()
        t.addLayout(baris)
        self.judul_jejak = label("Jejak di hasil ini. Klik untuk menelusurinya di OSINT.", "sub")
        t.addWidget(self.judul_jejak)
        self.kisi_jejak = QGridLayout()
        t.addLayout(self.kisi_jejak)
        self.rincian.hide()
        self.tata.addWidget(self.rincian)
        self.tata.addWidget(label("Yang terjangkau hanya halaman publik yang diindeks mesin pencari. Akun privat, grup tertutup, dan isi "
                                  "yang butuh login tidak ikut tercari. Serahkan temuan ke penyidik; jangan mendatangi penjualnya sendiri.", "sub"))
        self.tata.addStretch()  # tanpa ini, halaman kosong meregang tidak rata
        self.hasil, self.tampil, self.pekerja, self.catatan_akhir, self.dimuat = [], [], None, [], False
        self.sinyal = Sinyal()
        self.sinyal.baris.connect(self.terima)
        self.sinyal.selesai.connect(self.selesai)
        self.sinyal_tautan = Sinyal()
        self.sinyal_tautan.baris.connect(buka)
        self.tabel.hide()
        self.kotak_saring.hide()

    def muat_terakhir(self):
        """Tampilkan kembali hasil pencarian terakhir, supaya tidak hilang saat aplikasi ditutup."""
        self.dimuat = True
        lama = self.g.ambil("hasil_terakhir")
        if not lama or not lama["hasil"]:
            return
        kenal = self.g.kenal()
        self.hasil = [{**h, "abai": any(kenal.get(x) for x in h["kunci"])} for h in lama["hasil"]]
        self.tabel.show()
        self.kotak_saring.show()
        self.isi_sumber()
        self.isi_tabel()
        self.status.setText(f"Hasil pencarian terakhir, {lama['waktu']}: {lama['ringkas']}")

    def segarkan(self):
        if not self.dimuat and not self.pekerja:
            self.muat_terakhir()
        self.catatan.clear()
        self.catatan.addItem("Ambil dari catatan saya…")
        for b in self.g.daftar("barang"):
            nama = " ".join(x for x in (b["nama"], b.get("warna", "")) if x)
            self.catatan.addItem(f"Barang: {nama}", (nama, jelajah.JENIS_BARANG))
            for kunci, jenis in (("plat", "Plat nomor"), ("rangka", "Nomor rangka / mesin"), ("mesin", "Nomor rangka / mesin"),
                                 ("imei", "IMEI")):
                if b.get(kunci):
                    self.catatan.addItem(f"{b['nama']}: {b[kunci]}", (b[kunci], jenis))
        for n in self.g.daftar("nomor"):
            self.catatan.addItem(f"{n.get('kaitan')}: {n['nomor']}", (n["nomor"], "Nomor HP"))

    def isi(self, nilai, jenis):
        self.isian.setText(nilai)
        self.jenis.setCurrentText(jenis)

    def dari_catatan(self):
        if self.catatan.currentData():
            self.isi(*self.catatan.currentData())

    def tebak(self):
        jenis = osint.kenali(self.isian.text())
        if jenis:
            # Kata biasa lebih sering berarti nama barang daripada nama orang.
            biasa = jenis == "Nama / nama toko" or (jenis == "Username" and not self.isian.text().startswith("@"))
            self.jenis.setCurrentText(jelajah.JENIS_BARANG if biasa else jenis)

    def kelompok_terpilih(self):
        return [n for n, c in self.pilihan.items() if c.isChecked()]

    def cari(self):
        if self.pekerja:
            return
        jenis, kelompok = self.jenis.currentText(), self.kelompok_terpilih()
        try:
            nilai = self.isian.text().strip()
            if not nilai:
                raise ValueError("Isi dulu yang ingin dicari.")
            if jenis != jelajah.JENIS_BARANG:
                nilai = osint.telusuri(nilai, jenis)[0].lstrip("@")
            if not kelompok:
                raise ValueError("Pilih minimal satu kelompok sumber.")
        except ValueError as e:
            self.status.setText(str(e))
            return
        kota = self.g.ambil("kejadian", {}).get("kota", "")
        self.mulai([(nilai, jenis)], jelajah.susun_kueri(nilai, jenis, kelompok, kota), kelompok, kota)

    def cari_kasus(self):
        if self.pekerja:
            return
        kelompok, kota = self.kelompok_terpilih(), self.g.ambil("kejadian", {}).get("kota", "")
        tugas, kueri = jelajah.susun_kasus(self.g, kelompok, kota)
        if not tugas:
            self.status.setText("Belum ada barang yang dicari. Catat dulu di menu Barang hilang.")
        elif not kelompok:
            self.status.setText("Pilih minimal satu kelompok sumber.")
        else:
            self.mulai(tugas, kueri, kelompok, kota)

    def siap_penjelajah(self):
        if alat.lokasi("Penjelajah"):
            return True
        kotak = QMessageBox(QMessageBox.Icon.Question, "Pasang Penjelajah?",
                            "Pencarian ke banyak mesin memerlukan paket ddgs. Aplikasi akan mengunduhnya dari PyPI (pypi.org) "
                            "dan menyimpannya di folder data Anda. Cukup sekali.", parent=self)
        ya = kotak.addButton("Pasang", QMessageBox.ButtonRole.AcceptRole)
        kotak.addButton("Batal", QMessageBox.ButtonRole.RejectRole)
        kotak.exec()
        return kotak.clickedButton() is ya

    def mulai(self, tugas, kueri, kelompok, kota):
        if not self.siap_penjelajah():
            return
        self.tak_lengkap = False
        self.tugas, self.kota, self.barang, self.dimuat = tugas, kota, self.g.daftar("barang"), True
        self.kejadian = jelajah.tanggal_kejadian(self.g.ambil("kejadian", {}).get("waktu"))
        riwayat = self.g.ambil("riwayat_cari", {})
        self.pernah = [f"{n}|{j}" in riwayat for n, j in tugas]
        self.kenal = self.g.kenal()
        self.hasil, self.terlihat, self.catatan_akhir, self.langkah, self.maju = [], set(), [], {}, {}
        langsung = [(i, nama, ambil) for i, (n, j) in enumerate(tugas[:4]) for nama, ambil in jelajah.sumber_langsung(n, j, kelompok, kota)]
        self.batang.setMaximum(jelajah.jumlah_langkah(kueri) + len(langsung))
        self.batang.setValue(0)
        self.batang.show()
        self.tabel.setRowCount(0)
        self.tabel.show()
        self.kotak_saring.show()
        self.saring.clear()
        self.pilih_tampil.setCurrentIndex(0)
        self.isi_sumber()
        self.rincian.hide()
        self.tombol_cari.setEnabled(False)
        self.tombol_kasus.setEnabled(False)
        self.tombol_henti.show()
        self.status.setText(f"Menyiapkan {len(kueri)} pencarian untuk {len(tugas)} hal yang dicatat. Hasil muncul bertahap." if len(tugas) > 1
                            else "Menyiapkan pencarian… Biasanya 1–6 menit, hasil muncul bertahap.")
        pekerja = self.pekerja = alat.Pekerja(self.sinyal.baris.emit)
        folder = self.g.folder / "hasil"

        def jalan():
            try:
                for ke, (i, nama, ambil) in enumerate(langsung):
                    if pekerja.batal.is_set():
                        raise alat.Dibatalkan
                    try:
                        isi = ambil()
                    except Exception as e:
                        isi = []
                        self.sinyal.baris.emit(json.dumps({"gagal": nama, "sebab": str(e)[:120]}))
                    for h in isi:
                        self.sinyal.baris.emit(json.dumps({**h, "tugas": i}))
                    self.sinyal.baris.emit(json.dumps({"langkah": nama, "jumlah": len(isi), "bagian": ke}))
                if not alat.lokasi("Penjelajah"):
                    pekerja.pasang("Penjelajah")
                kode = pekerja.telusuri("Penjelajah", jelajah.perintah(kueri), folder)
                pesan = "" if not kode else f"Penjelajah berhenti dengan galat (kode {kode})."
            except alat.Dibatalkan:
                pesan = "Pencarian dihentikan."
            except Exception as e:
                pesan = f"Pencarian gagal: {e}"
            self.sinyal.selesai.emit(pesan)

        self.thread_kerja = threading.Thread(target=jalan, daemon=True)
        self.thread_kerja.start()

    def terima(self, baris):
        try:
            d = json.loads(baris)
        except ValueError:
            # Pesan pemasangan ditampilkan; sisanya disimpan untuk laporan galat.
            if "…" in baris:
                self.status.setText(baris)
            elif baris.strip():
                self.catatan_akhir.append(baris.strip()[:160])
            return
        if "judul" in d:
            kunci = jelajah.kunci_duplikat(d)
            if kunci in self.terlihat:
                return
            self.terlihat.add(kunci)
            i = d.get("tugas", 0)
            h = jelajah.nilai_hasil(d, *self.tugas[i], self.barang, self.kota, self.kejadian)
            h["baru"] = self.pernah[i] and not any(x in self.kenal for x in h["kunci"])
            h["abai"] = any(self.kenal.get(x) for x in h["kunci"])
            self.hasil.append(h)
            return
        if "langkah" in d:
            self.langkah[d["langkah"]] = self.langkah.get(d["langkah"], 0) + d["jumlah"]
            bagian = (d["langkah"], d.get("bagian"))
            self.maju[bagian] = max(self.maju.get(bagian, 0), d.get("sampai", 1))
            self.batang.setValue(sum(self.maju.values()))
            self.status.setText(f"Mencari… {len(self.hasil)} hasil sejauh ini.")
            self.isi_tabel()
        elif "menunggu" in d:
            self.status.setText(f"{d['menunggu'].title()} belum menjawab. Menunggu {d['detik']} detik, lalu melanjutkan. "
                                f"{len(self.hasil)} hasil sejauh ini.")
        elif "berhenti" in d:
            nama, self.tak_lengkap = d["berhenti"].title(), True
            self.catatan_akhir.append(f"{nama} gagal dihubungi ({d['sebab']})" if d.get("sebab") else
                                      f"{nama} sedang membatasi pencarian, jadi hasil darinya belum lengkap. Ulangi beberapa menit lagi")
        elif "gagal" in d:
            self.catatan_akhir.append(f"{d['gagal']} tidak menjawab ({d['sebab']})")

    def isi_sumber(self):
        pilih = self.pilih_sumber.currentText()
        self.pilih_sumber.clear()
        self.pilih_sumber.addItem("Semua sumber")
        self.pilih_sumber.addItems(sorted({h["platform"] for h in self.hasil}))
        self.pilih_sumber.setCurrentIndex(max(0, self.pilih_sumber.findText(pilih)))

    def lolos(self, h):
        tampil, sumber = self.pilih_tampil.currentIndex(), self.pilih_sumber.currentText()
        if h["abai"] != (tampil == 3) or (tampil == 1 and h["tingkat"] == "Lemah") or (tampil == 2 and not h["baru"]):
            return False
        if self.pilih_sumber.currentIndex() > 0 and h["platform"] != sumber:
            return False
        teks = f"{h['judul']} {h['ringkas']} {h['platform']}".lower()
        return all(k in teks for k in self.saring.text().lower().split())

    def isi_tabel(self):
        pilih = self.terpilih()
        self.hasil.sort(key=lambda h: (jelajah.TINGKAT.index(h["tingkat"]), not h["baru"], -h["skor"]))
        self.tampil = [h for h in self.hasil if self.lolos(h)]
        self.tabel.blockSignals(True)
        self.tabel.setRowCount(len(self.tampil))
        for r, h in enumerate(self.tampil):
            n = jelajah.harga(f"{h['judul']} {h['ringkas']}")
            for c, teks in enumerate((h["judul"], h["platform"], inti.rupiah(n) if n else "–", h["tingkat"])):
                sel = QTableWidgetItem(teks)
                sel.setToolTip(teks + ("\nBelum pernah muncul di pencarian sebelumnya" if h["baru"] else ""))
                if h["baru"]:
                    huruf = sel.font()
                    huruf.setBold(True)
                    sel.setFont(huruf)
                if c == 3:
                    sel.setIcon(tema.titik(tema.WARNA_STATUS[h["tingkat"]]))
                self.tabel.setItem(r, c, sel)
        self.tabel.clearSelection()
        if pilih in self.tampil:
            self.tabel.selectRow(self.tampil.index(pilih))
        self.tabel.blockSignals(False)
        self.jumlah.setText(f"{len(self.tampil)} dari {len(self.hasil)} hasil")
        self.tampilkan()

    def selesai(self, pesan):
        self.pekerja = None
        self.tombol_cari.setEnabled(True)
        self.tombol_kasus.setEnabled(True)
        self.tombol_henti.hide()
        self.batang.hide()
        self.isi_sumber()
        self.isi_tabel()
        kuat, baru = (sum(bool(x) for x in y) for y in ([h["tingkat"] != "Lemah" for h in self.hasil], [h["baru"] for h in self.hasil]))
        ringkas = f"{len(self.hasil)} hasil, {kuat} layak dicek" + (f", {baru} belum pernah muncul di pencarian sebelumnya (dicetak tebal)." if any(self.pernah) else ".")
        sumber = f"Sumber yang menjawab: {', '.join(n.title() for n, x in self.langkah.items() if x) or 'tidak ada'}."
        self.status.setText("\n".join(x for x in [pesan, f"{ringkas} {sumber}", *dict.fromkeys(self.catatan_akhir)] if x))
        self.g.ingat([k for h in self.hasil for k in h["kunci"]])
        waktu = f"{datetime.now():%Y-%m-%d %H:%M}"
        if self.hasil:
            self.g.atur("cari_terakhir", {"waktu": waktu, "layak": kuat})
            self.g.atur("hasil_terakhir", {"waktu": waktu, "ringkas": ringkas, "hasil": self.hasil[:400]})
        if not pesan and self.hasil and not self.tak_lengkap:  # pencarian yang terputus tidak dijadikan pembanding
            self.g.atur("riwayat_cari", {**self.g.ambil("riwayat_cari", {}), **{f"{n}|{j}": waktu for n, j in self.tugas}})

    def abaikan(self):
        h = self.terpilih()
        h["abai"] = not h["abai"]
        self.g.abaikan(h["kunci"], h["abai"])
        self.tabel.clearSelection()
        self.isi_tabel()

    def hentikan(self):
        if self.pekerja:
            self.status.setText("Menghentikan…")
            self.pekerja.hentikan()

    def terpilih(self):
        i = self.tabel.currentRow()
        return self.tampil[i] if self.tabel.selectedItems() and 0 <= i < len(self.tampil) else None

    def tampilkan(self):
        h = self.terpilih()
        self.rincian.setVisible(bool(h))
        if not h:
            return
        self.tombol_abai.setText("Kembalikan" if h["abai"] else "Abaikan")
        self.judul_hasil.setText(h["judul"])
        alasan = "\n".join(f"•  {a}" for a in h["alasan"])
        self.isi_hasil.setText("\n\n".join(x for x in (h["ringkas"], alasan) if x))
        while self.kisi_jejak.count():
            buang(self.kisi_jejak.takeAt(0).widget())
        temuan = jelajah.jejak(h)
        self.judul_jejak.setVisible(bool(temuan))
        for i, (jenis, nilai) in enumerate(temuan[:6]):
            self.kisi_jejak.addWidget(tombol(f"{jenis}: {nilai}", lambda j=jenis, n=nilai: self.jendela.telusuri_osint(n, j),
                                             ikon="osint"), i, 0)
            pernah = jelajah.kaitan(nilai.lstrip("@"), jenis, self.g)
            self.kisi_jejak.addWidget(label("Sudah ada di: " + "; ".join(pernah) if pernah else "Belum ada di catatan Anda", "sub"), i, 1)
        self.kisi_jejak.setColumnStretch(1, 1)

    def buka_hasil(self):
        h = self.terpilih()
        if h:
            threading.Thread(target=lambda: self.sinyal_tautan.baris.emit(jelajah.tautan_asli(h["url"])), daemon=True).start()

    def simpan(self):
        h = self.terpilih()
        QApplication.setOverrideCursor(Qt.CursorShape.WaitCursor)
        try:
            url = jelajah.tautan_asli(h["url"])
        finally:
            QApplication.restoreOverrideCursor()
        yakin = {"Sangat kuat": "Kuat", "Perlu dicek": "Mungkin"}.get(h["tingkat"], "Belum dicek")
        data = {"judul": h["judul"][:120], "tautan": url, "sumber": "OSINT", "keyakinan": yakin,
                "uraian": "\n".join([f"Ditemukan di {h['platform']} saat mencari “{h['nilai']}”.", *h["alasan"], "", h["ringkas"]])}
        d = DialogCatatan(self, "Simpan temuan", KOLOM_PETUNJUK, data, self.g)
        if d.exec():
            self.g.simpan("petunjuk", d.hasil)
            self.status.setText("Tersimpan di menu Petunjuk. Tambahkan tangkapan layarnya, karena iklan bisa dihapus kapan saja.")


class HalamanCctv(Halaman):
    def __init__(self, j):
        super().__init__(j, "CCTV publik", "Siaran langsung kamera yang dibuka pemerintah daerah untuk umum.")
        f, t = kartu()
        baris = QHBoxLayout()
        self.saring = QLineEdit()
        self.saring.setPlaceholderText("Ketik kota, kabupaten, atau provinsi")
        self.saring.setClearButtonEnabled(True)
        self.saring.textChanged.connect(self.isi_tabel)
        baris.addWidget(self.saring, 1)
        self.tombol_buka = tombol("Buka siaran", self.buka_siaran, True)
        baris.addWidget(self.tombol_buka)
        baris.addWidget(tombol("Cari portal kota lain", self.cari_lain))
        t.addLayout(baris)
        self.jumlah = label("", "sub")
        t.addWidget(self.jumlah)
        self.tabel = siapkan_tabel(["Wilayah", "Provinsi", "Situs"])
        self.tabel.setMinimumHeight(290)
        self.tabel.doubleClicked.connect(lambda: self.buka_siaran())
        self.tabel.itemSelectionChanged.connect(lambda: self.tombol_buka.setEnabled(bool(self.tabel.selectedItems())))
        t.addWidget(self.tabel)
        self.tata.addWidget(f, 1)

        f, t = kartu()
        t.addWidget(label("Minta rekaman saat kejadian", "bagian"))
        t.addWidget(label("Siaran langsung tidak menampilkan kejadian yang sudah lewat. Rekaman toko, bank, SPBU, dan Dishub "
                          "bisa terhapus otomatis, jadi kirim surat permohonan secepatnya.", "sub"))
        baris = QHBoxLayout()
        baris.addWidget(QLabel("Cari di sekitar lokasi:"))
        for nama in ("Minimarket", "SPBU", "Bank / ATM"):
            baris.addWidget(tombol(nama, lambda n=nama: self.sekitar(n)))
        baris.addStretch()
        t.addLayout(baris)
        baris = QHBoxLayout()
        self.pengelola, self.titik, self.rentang = QLineEdit(), QLineEdit(), QLineEdit()
        for w, contoh in ((self.pengelola, "Ditujukan kepada, mis. Kepala Dishub Kota Bekasi"),
                          (self.titik, "Letak kamera"), (self.rentang, "Rentang waktu, mis. 10-12-2026 01.00–04.00")):
            w.setPlaceholderText(contoh)
            baris.addWidget(w)
        baris.addWidget(tombol("PDF surat", self.surat))
        t.addLayout(baris)
        self.tata.addWidget(f)
        self.isi_tabel()

    def segarkan(self):
        kota = self.g.ambil("kejadian", {}).get("kota", "")
        if not self.saring.text() and cctv.cari(kota):
            self.saring.setText(kota)

    def isi_tabel(self):
        self.data = cctv.cari(self.saring.text())
        self.tabel.clearSelection()
        self.tabel.setRowCount(len(self.data))
        for i, (prov, wilayah, url) in enumerate(self.data):
            for c, teks in enumerate((wilayah, prov, url.split("/")[2])):
                self.tabel.setItem(i, c, QTableWidgetItem(teks))
        self.tombol_buka.setEnabled(False)
        self.jumlah.setText(f"{len(self.data)} portal resmi. Siaran dibuka di browser; sebagian kamera bisa sedang offline." if self.data else
                            "Wilayah ini belum ada di daftar. Coba “Cari portal kota lain”.")

    def buka_siaran(self):
        if self.tabel.selectedItems():
            buka(self.data[self.tabel.currentRow()][2])

    def cari_lain(self):
        kota = self.saring.text().strip() or self.g.ambil("kejadian", {}).get("kota", "")
        buka("https://www.google.com/search?q=" + quote_plus(f"CCTV online ATCS Dishub {kota} site:go.id"))

    def sekitar(self, nama):
        tempat = self.g.ambil("kejadian", {}).get("tempat")
        if tempat:
            buka("https://www.google.com/maps/search/?api=1&query=" + quote_plus(f"{nama} dekat {tempat}"))
        else:
            QMessageBox.information(self, "Lokasi kosong", "Isi Tempat kejadian di menu Berkas laporan dulu.")

    def surat(self):
        self.tulis_pdf("Surat permohonan CCTV.pdf", cctv.html_surat(
            self.g, self.pengelola.text().strip(), self.titik.text().strip(), self.rentang.text().strip()))


class HalamanOsiris(Halaman):
    def __init__(self, j):
        super().__init__(j, "Peta OSIRIS", "Peta dunia langsung dari osirisai.live: CCTV publik, lalu lintas, cuaca, dan berita.")
        f, t = kartu()
        t.addWidget(label("Buka peta", "bagian"))
        t.addWidget(label("Peta terbuka di jendela sendiri. Bila belum mengarah ke Indonesia, geser petanya atau cari nama kota lewat "
                          "ikon kaca pembesar di sisi kanan. Titik hijau adalah kamera; klik untuk melihatnya.", "sub"))
        baris = QHBoxLayout()
        for i, (kunci, (nama, _)) in enumerate(osiris.TAMPILAN.items()):
            baris.addWidget(tombol(nama, lambda k=kunci: self.buka_peta(k), i == 0))
        baris.addWidget(tombol("Buka di browser", lambda: buka(osiris.TAMPILAN["cctv"][1])))
        baris.addStretch()
        t.addLayout(baris)
        self.status = label("", "sub")
        t.addWidget(self.status)
        self.tata.addWidget(f)
        f, t = kartu()
        t.addWidget(label("Yang perlu diketahui", "bagian"))
        for teks in ("Peta ini tidak bisa menampilkan posisi motor atau pemegang nomor HP.",
                     "Kamera Indonesia di OSIRIS masih sedikit, terutama Semarang. Untuk kota lain, pakai menu CCTV publik.",
                     "OSIRIS adalah layanan pihak ketiga. Yang Anda cari di sana dikirim ke server mereka, jadi jangan masukkan "
                     "NIK, kata sandi, atau nomor laporan polisi. Data kasus di aplikasi ini tidak ikut terkirim.",
                     "Situsnya juga mempromosikan token kripto $OSIRIS. Itu tidak ada hubungannya dengan pencarian barang Anda."):
            t.addWidget(label("•  " + teks))
        self.tata.addWidget(f)
        self.tata.addStretch()

    def buka_peta(self, kunci):
        try:
            osiris.luncurkan(kunci)
        except OSError:
            buka(osiris.TAMPILAN[kunci][1])
            self.status.setText("Jendela gagal dibuat, jadi peta dibuka di browser.")
        else:
            self.status.setText("Membuka peta… jendela baru muncul dalam beberapa detik.")


class HalamanBerkas(Halaman):
    def __init__(self, j):
        super().__init__(j, "Berkas laporan", "Isi data kejadian, lalu buat PDF untuk dibawa ke polisi atau disebarkan.")
        f, t = kartu()
        t.addWidget(label("Data kejadian", "bagian"))
        self.formulir = Formulir(KOLOM_KEJADIAN, self.g.ambil("kejadian", {}), self.g)
        self.formulir.layout().setContentsMargins(0, 0, 0, 0)
        t.addWidget(self.formulir)
        baris = QHBoxLayout()
        baris.addWidget(tombol("Simpan data kejadian", self.simpan, True))
        self.info = label("", "sub")
        baris.addWidget(self.info, 1)
        t.addLayout(baris)
        self.tata.addWidget(f)
        f, t = kartu()
        t.addWidget(label("Buat dokumen", "bagian"))
        t.addWidget(label("Ringkasan kasus berisi data lengkap, jadi berikan hanya kepada petugas. Selebaran aman "
                          "untuk umum karena tidak memuat nomor rangka, mesin, IMEI, atau nomor mencurigakan.", "sub"))
        baris = QHBoxLayout()
        baris.addWidget(tombol("PDF ringkasan kasus", self.ringkasan))
        self.pilih = QComboBox()
        baris.addWidget(self.pilih, 1)
        baris.addWidget(tombol("PDF selebaran", self.selebaran))
        t.addLayout(baris)
        self.tata.addWidget(f)
        f, t = kartu()
        baris = QHBoxLayout()
        baris.addWidget(label(f"Data tersimpan di {self.g.folder}, hanya di komputer ini dan tidak terenkripsi. Salinan harian dibuat otomatis, tanpa foto bukti.", "sub"), 1)
        baris.addWidget(tombol("Pulihkan…", self.pulihkan))
        baris.addWidget(tombol("Buat cadangan…", self.cadangan))
        t.addLayout(baris)
        self.tata.addWidget(f)
        self.tata.addStretch()
        self.awal = self.formulir.mentah()

    def segarkan(self):
        self.pilih.clear()
        for b in self.g.daftar("barang"):
            self.pilih.addItem(b["nama"], b)
        self.info.clear()

    def simpan(self):
        # Hanya menulis bila ada perubahan, supaya data tidak tertimpa isian lama.
        if self.formulir.mentah() != self.awal:
            self.g.atur("kejadian", self.formulir.nilai())
            self.awal = self.formulir.mentah()
        self.info.setText("Tersimpan.")

    def pulihkan(self):
        sumber, _ = QFileDialog.getOpenFileName(self, "Pilih cadangan", "", "ZIP (*.zip)")
        if not sumber:
            return
        kotak = QMessageBox(QMessageBox.Icon.Warning, "Pulihkan dari cadangan?",
                            "Semua data saat ini akan diganti dengan isi cadangan. Data saat ini disimpan dulu sebagai cadangan "
                            "terpisah, jadi masih bisa dikembalikan.", parent=self)
        ya = kotak.addButton("Pulihkan", QMessageBox.ButtonRole.DestructiveRole)
        kotak.addButton("Batal", QMessageBox.ButtonRole.RejectRole)
        kotak.exec()
        if kotak.clickedButton() is not ya:
            return
        self.simpan()
        try:
            pengaman = self.g.pulihkan(sumber)
        except (OSError, ValueError) as e:
            QMessageBox.warning(self, "Pemulihan gagal", str(e))
            return
        QMessageBox.information(self, "Data dipulihkan", f"Data sebelumnya tersimpan di {pengaman}")
        self.jendela.muat_ulang()

    def ringkasan(self):
        self.simpan()
        self.tulis_pdf("Ringkasan kasus.pdf", inti.html_berkas(self.g))

    def selebaran(self):
        self.simpan()
        b, kontak = self.pilih.currentData(), self.g.ambil("kejadian", {}).get("kontak")
        if not b or not kontak:
            QMessageBox.information(self, "Belum lengkap", "Tambahkan barang dan isi Kontak pelapor dulu.")
            return
        self.tulis_pdf("Selebaran.pdf", inti.html_selebaran(self.g, b, kontak))

    def cadangan(self):
        nama = f"Cadangan kehilangan {datetime.now():%Y-%m-%d}.zip"
        tujuan, _ = QFileDialog.getSaveFileName(self, "Simpan cadangan", nama, "ZIP (*.zip)")
        if not tujuan:
            return
        try:
            self.g.cadangkan(tujuan)
        except OSError as e:
            QMessageBox.warning(self, "Cadangan gagal dibuat", str(e))
        else:
            QMessageBox.information(self, "Cadangan selesai", f"Tersimpan di {tujuan}")


class Dokumen(QTextDocument):
    def loadResource(self, tipe, url):
        # Foto HP sering menyimpan arah putar di EXIF; QTextDocument mengabaikannya.
        if url.isLocalFile():
            baca = QImageReader(url.toLocalFile())
            baca.setAutoTransform(True)
            gambar = baca.read()
            if max(gambar.width(), gambar.height()) > 1600:  # cukup tajam untuk cetak, tanpa membuat PDF membengkak
                gambar = gambar.scaled(1600, 1600, Qt.AspectRatioMode.KeepAspectRatio, Qt.TransformationMode.SmoothTransformation)
            return gambar
        return super().loadResource(tipe, url)


def cetak_pdf(isi, tujuan):
    try:
        with open(tujuan, "ab"):
            pass
    except OSError:
        return False
    tulis = QPdfWriter(tujuan)
    tulis.setResolution(96)
    tulis.setPageLayout(QPageLayout(QPageSize(QPageSize.PageSizeId.A4), QPageLayout.Orientation.Portrait,
                                    QMarginsF(15, 15, 15, 15), QPageLayout.Unit.Millimeter))
    dok = Dokumen()
    dok.setDocumentMargin(6)  # tanpa jarak, tepi foto dari halaman berikutnya bocor sebagai garis tipis
    dok.setHtml(isi)
    dok.setPageSize(tulis.pageLayout().paintRectPixels(96).size().toSizeF())
    dok.print(tulis)
    return True


NAVIGASI = [
    ("Kasus", [("Ringkasan", "ringkasan"), ("Barang hilang", "barang"), ("Petunjuk", "petunjuk"), ("Nomor telepon", "nomor")]),
    ("Pencarian", [("Cari internet", "internet"), ("Cari barang", "cari"), ("OSINT", "osint"), ("CCTV publik", "cctv"), ("Peta OSIRIS", "peta")]),
    ("Laporan", [("Berkas laporan", "berkas")]),
]


class Jendela(QMainWindow):
    def __init__(self, gudang):
        super().__init__()
        self.g = gudang
        self.setWindowTitle("Pelacak Kehilangan")
        self.resize(1200, 820)
        self.setMinimumSize(960, 600)
        self.sinyal_versi = Sinyal()
        self.sinyal_versi.selesai.connect(self.hasil_pembaruan)
        self.palet = jalan.Palet(self, self.isi_palet)
        QShortcut(QKeySequence("Ctrl+K"), self, self.buka_palet)
        self.bangun()

    def bangun(self):
        barang = HalamanTabel(
            self, "Barang hilang", "Catat nomor identitas selengkap mungkin. Nomor itulah bukti kepemilikan terkuat.",
            "barang", "barang", KOLOM_BARANG,
            [("Barang", lambda d: d["nama"]), ("Plat", lambda d: d.get("plat")),
             ("Rangka / IMEI / seri", lambda d: d.get("rangka") or d.get("imei") or d.get("seri")),
             ("Nilai", lambda d: inti.rupiah(d.get("nilai"))), ("Status", lambda d: d.get("status"))],
            "Belum ada barang. Mulai dengan menambahkan sepeda motor Anda.")
        nomor = HalamanTabel(
            self, "Nomor telepon", "Catat nomor yang terkait. Operator dibaca dari prefiks; lokasi pemilik nomor hanya bisa "
            "diminta polisi kepada operator. Hindari situs yang menjual jasa lacak nomor.",
            "nomor", "nomor", KOLOM_NOMOR,
            [("Nomor", lambda d: d["nomor"]), ("Operator", lambda d: inti.operator(d["nomor"])),
             ("Keterkaitan", lambda d: d.get("kaitan")), ("Catatan", lambda d: d.get("catatan"))],
            "Belum ada nomor.",
            [("Salin dan cek di AduanNomor", self.cek_nomor),
             ("Cari di Google", lambda d: buka("https://www.google.com/search?q=" + quote_plus(
                 f'"{d["nomor"]}" OR "+62{d["nomor"][1:]}"')))])
        petunjuk = HalamanTabel(
            self, "Petunjuk", "Kumpulkan penampakan, rekaman, dan iklan yang mencurigakan beserta buktinya.",
            "petunjuk", "petunjuk", KOLOM_PETUNJUK,
            [("Judul", lambda d: d["judul"]), ("Waktu", lambda d: d.get("waktu")), ("Lokasi", lambda d: d.get("lokasi")),
             ("Sumber", lambda d: d.get("sumber")), ("Keyakinan", lambda d: d.get("keyakinan"))],
            "Belum ada petunjuk.",
            [("Lihat di peta", self.peta), ("Buka tautan", self.tautan)])
        petunjuk.pasang_linimasa()
        self.halaman = [("Ringkasan", HalamanRingkasan(self)), ("Barang hilang", barang), ("Nomor telepon", nomor),
                        ("Petunjuk", petunjuk), ("Cari barang", HalamanCari(self)),
                        ("OSINT", HalamanOsint(self)), ("CCTV publik", HalamanCctv(self)),
                        ("Peta OSIRIS", HalamanOsiris(self)),
                        ("Cari internet", HalamanInternet(self)),
                        ("Berkas laporan", HalamanBerkas(self))]
        self.menu = QListWidget()
        self.menu.setObjectName("menu")
        self.menu.setIconSize(QSize(20, 20))
        self.menu.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.tumpuk = QStackedWidget()
        for _, h in self.halaman:
            gulir = QScrollArea()
            gulir.setWidgetResizable(True)
            gulir.setFrameShape(QFrame.Shape.NoFrame)
            gulir.setWidget(h)
            self.tumpuk.addWidget(gulir)
        urutan = {nama: i for i, (nama, _) in enumerate(self.halaman)}
        self.butir = {}
        for kelompok, isi in NAVIGASI:
            kepala = QListWidgetItem(kelompok)
            kepala.setFlags(Qt.ItemFlag.NoItemFlags)
            self.menu.addItem(kepala)
            for nama, gambar in isi:
                b = QListWidgetItem(tema.ikon(gambar, "#9AA5AD", tema.MARKA), nama)
                b.setData(Qt.ItemDataRole.UserRole, urutan[nama])
                self.menu.addItem(b)
                self.butir[nama] = b
        self.menu.itemSelectionChanged.connect(self.pindah)
        samping = QFrame()
        samping.setObjectName("samping")
        samping.setFixedWidth(226)
        kolom = QVBoxLayout(samping)
        kolom.setContentsMargins(14, 22, 14, 14)
        kolom.setSpacing(6)
        merek = QHBoxLayout()
        merek.setContentsMargins(8, 0, 0, 0)
        merek.setSpacing(10)
        lambang = QLabel()
        gambar = tema.ikon_aplikasi(64)
        gambar.setDevicePixelRatio(2)
        lambang.setPixmap(gambar)
        merek.addWidget(lambang)
        merek.addWidget(label("Pelacak\nKehilangan", "merek"), 1)
        kolom.addLayout(merek)
        kolom.addWidget(self.menu, 1)
        self.tombol_versi = tombol(f"Versi {versi.VERSI}. Cek pembaruan", self.cek_pembaruan)
        self.tombol_versi.setObjectName("tautan")
        kolom.addWidget(self.tombol_versi)
        pusat = QWidget()
        tata = QHBoxLayout(pusat)
        tata.setContentsMargins(0, 0, 0, 0)
        tata.setSpacing(0)
        tata.addWidget(samping)
        kanan = QVBoxLayout()
        kanan.setSpacing(0)
        atas = QFrame()
        atas.setObjectName("atas")
        baris = QHBoxLayout(atas)
        baris.setContentsMargins(32, 14, 32, 2)
        cepat = tombol("Cari halaman, barang, plat, nomor, atau petunjuk    (Ctrl+K)", self.buka_palet, ikon="cari")
        cepat.setObjectName("cariCepat")
        cepat.setMaximumWidth(620)
        cepat.setCursor(Qt.CursorShape.PointingHandCursor)
        baris.addWidget(cepat, 1)
        baris.addStretch()
        kanan.addWidget(atas)
        kanan.addWidget(self.tumpuk, 1)
        tata.addLayout(kanan, 1)
        self.setCentralWidget(pusat)
        self.buka_halaman("Ringkasan")

    def buka_palet(self):
        self.palet.buka()

    def buka_catatan(self, halaman, id_):
        """Buka halaman daftar dan sorot catatan yang dipilih."""
        self.buka_halaman(halaman)
        h = dict(self.halaman)[halaman]
        h.segarkan()
        h.tabel.selectRow(next((i for i, d in enumerate(h.data) if d["id"] == id_), -1))

    def tambah_catatan(self, halaman):
        self.buka_halaman(halaman)
        dict(self.halaman)[halaman].tambah()

    def isi_palet(self, teks):
        """Daftar (judul, keterangan, kata_kunci, aksi). Kata kunci None berarti selalu tampil."""
        hasil = [(nama, "Halaman", nama.lower(), lambda n=nama: self.buka_halaman(n)) for nama, _ in self.halaman]
        for jenis, halaman, judul in (("barang", "Barang hilang", "nama"), ("petunjuk", "Petunjuk", "judul"),
                                      ("nomor", "Nomor telepon", "nomor")):
            for d in self.g.daftar(jenis):
                kunci = " ".join(str(v) for k, v in d.items() if k not in ("id", "lampiran") and v).lower()
                ket = " · ".join(x for x in (halaman, d.get("plat") or d.get("lokasi") or d.get("kaitan")) if x)
                hasil.append((d[judul], ket, kunci, lambda h=halaman, i=d["id"]: self.buka_catatan(h, i)))
        for halaman, satuan in (("Barang hilang", "barang"), ("Petunjuk", "petunjuk"), ("Nomor telepon", "nomor")):
            hasil.append((f"Tambah {satuan}", "Aksi", f"tambah {satuan} baru", lambda h=halaman: self.tambah_catatan(h)))
        if teks:
            jenis = osint.kenali(teks)
            barang = jenis in (None, "Nama / nama toko") or (jenis == "Username" and not teks.startswith("@"))
            hasil.append((f"Cari “{teks}” di internet", "Langsung menjalankan pencarian", None,
                          lambda: self.cari_internet(teks, jelajah.JENIS_BARANG if barang else jenis)))
            if jenis and jenis != "Tautan / iklan":
                hasil.append((f"Telusuri “{teks}” di OSINT", jenis, None, lambda: self.telusuri_osint(teks, jenis)))
        return hasil

    def telusuri_osint(self, nilai, jenis):
        """Teruskan jejak dari halaman lain ke OSINT."""
        o = dict(self.halaman)["OSINT"]
        self.buka_halaman("OSINT")
        if o.pekerja:
            QMessageBox.information(self, "Masih berjalan", "Pemindai OSINT masih bekerja. Tunggu selesai, lalu klik jejaknya lagi.")
            return
        o.isian.setText(nilai)
        o.jenis.setCurrentText(jenis)
        o.telusuri()

    def cari_internet(self, nilai, jenis):
        h = dict(self.halaman)["Cari internet"]
        self.buka_halaman("Cari internet")
        if not h.pekerja:
            h.isi(nilai, jenis)
            h.cari()

    def buka_halaman(self, nama):
        self.menu.setCurrentItem(self.butir[nama])

    def pindah(self):
        terpilih = self.menu.selectedItems()
        if not terpilih:
            return
        i = terpilih[0].data(Qt.ItemDataRole.UserRole)
        self.halaman[i][1].segarkan()
        self.tumpuk.setCurrentIndex(i)

    def cek_pembaruan(self):
        self.tombol_versi.setEnabled(False)
        self.tombol_versi.setText("Memeriksa…")

        def jalan():
            try:
                hasil = versi.terbaru()
            except Exception:  # jaringan putus atau GitHub membatasi: cukup dilaporkan sebagai tidak bisa diperiksa
                hasil = ""
            self.sinyal_versi.selesai.emit(hasil)

        threading.Thread(target=jalan, daemon=True).start()

    def hasil_pembaruan(self, terbaru):
        self.tombol_versi.setEnabled(True)
        self.tombol_versi.setText(f"Versi {versi.VERSI}. Cek pembaruan")
        if not terbaru:
            QMessageBox.information(self, "Belum bisa diperiksa", "GitHub tidak bisa dihubungi. Periksa koneksi internet, lalu coba lagi.")
        elif versi.angka(terbaru) > versi.angka(versi.VERSI):
            kotak = QMessageBox(QMessageBox.Icon.Information, "Ada versi baru",
                                f"Versi {terbaru} sudah tersedia. Anda memakai {versi.VERSI}. Data Anda tetap terbaca di versi baru.", parent=self)
            ya = kotak.addButton("Buka halaman unduhan", QMessageBox.ButtonRole.AcceptRole)
            kotak.addButton("Nanti", QMessageBox.ButtonRole.RejectRole)
            kotak.exec()
            if kotak.clickedButton() is ya:
                buka(versi.HALAMAN_RILIS)
        else:
            QMessageBox.information(self, "Sudah terbaru", f"Anda memakai versi terbaru, {versi.VERSI}.")

    def muat_ulang(self):
        """Bangun ulang semua halaman dari data yang baru dipulihkan."""
        self.hentikan_pekerja()
        self.centralWidget().hide()
        self.bangun()

    def hentikan_pekerja(self):
        for _, h in self.halaman:
            if getattr(h, "pekerja", None):
                h.hentikan()
                h.thread_kerja.join(10)

    def closeEvent(self, e):
        self.hentikan_pekerja()
        try:
            self.halaman[-1][1].simpan()
        except Exception as galat:
            catat_galat(type(galat), galat, galat.__traceback__)
            if QMessageBox.question(self, "Data kejadian belum tersimpan", f"{galat}\n\nTetap tutup aplikasi?") != QMessageBox.StandardButton.Yes:
                e.ignore()
                return
        e.accept()

    def cek_nomor(self, d):
        QApplication.clipboard().setText(d["nomor"])
        buka("https://aduannomor.id")

    def peta(self, d):
        if d.get("lokasi"):
            buka("https://www.google.com/maps/search/?api=1&query=" + quote_plus(d["lokasi"]))
        else:
            QMessageBox.information(self, "Lokasi kosong", "Isi lokasi petunjuk ini dulu.")

    def tautan(self, d):
        if d.get("tautan"):
            buka(d["tautan"])
        else:
            QMessageBox.information(self, "Tautan kosong", "Petunjuk ini belum punya tautan.")


def siapkan_aplikasi():
    app = QApplication(sys.argv)
    tema.pasang(app)
    return app


def catat_galat(jenis, nilai, jejak):
    """Simpan rincian galat ke berkas. Mengembalikan letaknya, atau None bila folder tidak bisa ditulis."""
    berkas = inti.folder_data() / "galat.txt"
    try:
        berkas.parent.mkdir(parents=True, exist_ok=True)
        with berkas.open("a", encoding="utf-8") as f:
            f.write(f"--- {datetime.now():%Y-%m-%d %H:%M:%S}\n" + "".join(traceback.format_exception(jenis, nilai, jejak)))
    except OSError:
        return None
    return berkas


def pasang_penjaga():
    """Tanpa ini, satu galat tak terduga di PyQt langsung menutup aplikasi tanpa pesan."""
    sedang = []

    def tangani(jenis, nilai, jejak):
        berkas = catat_galat(jenis, nilai, jejak)
        if sedang:
            return
        sedang.append(1)
        try:
            QMessageBox.warning(QApplication.activeWindow(), "Terjadi kesalahan",
                                f"Perintah tadi gagal: {nilai or jenis.__name__}\n\nData Anda aman dan aplikasi tetap bisa dipakai."
                                + (f" Rinciannya dicatat di {berkas}." if berkas else ""))
        finally:
            sedang.clear()

    sys.excepthook = tangani
    threading.excepthook = lambda a: catat_galat(a.exc_type, a.exc_value, a.exc_traceback)


def buka_gudang():
    """Buka data. Bila berkasnya rusak, tawarkan menyimpannya lalu mulai baru. None berarti pengguna memilih keluar."""
    try:
        return inti.Gudang()
    except inti.DataRusak:
        salinan = inti.daftar_salinan()
        kotak = QMessageBox(QMessageBox.Icon.Warning, "Data tidak bisa dibuka",
                            f"Berkas data di {inti.folder_data()} rusak dan tidak bisa dibaca. Berkas itu tetap disimpan, apa pun pilihan Anda.\n\n"
                            + ("Aplikasi punya salinan otomatis yang bisa langsung dipakai." if salinan else
                               "Anda bisa mulai dengan data kosong. Bila punya cadangan, pulihkan lewat menu Berkas laporan."))
        pakai = kotak.addButton(f"Pakai salinan {salinan[0].stem[5:]}", QMessageBox.ButtonRole.AcceptRole) if salinan else None
        ya = kotak.addButton("Mulai dengan data kosong", QMessageBox.ButtonRole.AcceptRole)
        kotak.setEscapeButton(kotak.addButton("Keluar", QMessageBox.ButtonRole.RejectRole))
        kotak.exec()
        if kotak.clickedButton() not in (ya, pakai):
            return None
        inti.sisihkan_data_rusak()
        if pakai and kotak.clickedButton() is pakai:
            inti.pakai_salinan(salinan[0])
        return inti.Gudang()


def utama():
    app = siapkan_aplikasi()
    pasang_penjaga()
    try:
        inti.folder_data().mkdir(parents=True, exist_ok=True)
        kunci = QLockFile(str(inti.folder_data() / "sedang-dibuka.lock"))
        kunci.setStaleLockTime(0)
        if not kunci.tryLock(200) and kunci.error() == QLockFile.LockError.LockFailedError:
            QMessageBox.information(None, "Sudah terbuka", "Pelacak Kehilangan sudah terbuka di jendela lain.")
            return 0
        g = buka_gudang()
        if g is None:
            return 1
    except Exception as e:
        QMessageBox.critical(None, "Data tidak bisa dibuka", f"{inti.folder_data()}\n\n{e}")
        return 1
    try:
        g.salin_otomatis()
    except Exception as e:  # gagal menyalin tidak boleh menghalangi aplikasi terbuka
        catat_galat(type(e), e, e.__traceback__)
    j = Jendela(g)
    j.show()
    kode = app.exec()
    g.tutup()
    return kode


if __name__ == "__main__":
    sys.exit(utama())
