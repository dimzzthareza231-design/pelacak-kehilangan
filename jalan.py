"""Komponen interaktif: jalan berpatok, linimasa petunjuk, jalur pencarian, dan pencarian cepat."""
import ctypes
import re
import sys
from datetime import datetime, timedelta

from PyQt6.QtCore import QEasingCurve, QEvent, QPointF, QRectF, QSize, Qt, QTimer, QVariantAnimation, pyqtSignal
from PyQt6.QtGui import QColor, QFont, QPainter, QPen
from PyQt6.QtWidgets import QDialog, QLineEdit, QListWidget, QListWidgetItem, QProgressBar, QSizePolicy, QToolTip, QVBoxLayout, QWidget

import jelajah
import tema


def boleh_bergerak():
    """Ikuti setelan Windows "Efek animasi"; di sistem lain animasi tetap jalan."""
    if sys.platform != "win32":
        return True
    nyala = ctypes.c_int(1)
    ctypes.windll.user32.SystemParametersInfoW(0x1042, 0, ctypes.byref(nyala), 0)  # SPI_GETCLIENTAREAANIMATION
    return bool(nyala.value)


def waktu_hilang(teks):
    """Waktu kejadian dari isian bebas. Tanpa jam dianggap awal hari; None bila tanggalnya tidak terbaca."""
    hari = jelajah.tanggal_kejadian(teks)
    if not hari:
        return None
    jam = re.search(r"(?<![\d.:/-])([01]?\d|2[0-3])[.:]([0-5]\d)(?![\d.:/-])", teks)
    return datetime(hari.year, hari.month, hari.day, int(jam[1]) if jam else 0, int(jam[2]) if jam else 0)


def lama(sejak, kini=None):
    """'6 hari 04:12:33'. Waktu yang belum lewat ditulis nol."""
    d = max(timedelta(0), (kini or datetime.now()) - sejak)
    j, sisa = divmod(d.seconds, 3600)
    m, s = divmod(sisa, 60)
    return f"{d.days} hari {j:02}:{m:02}:{s:02}"


def _huruf(px, tebal=QFont.Weight.DemiBold):
    f = QFont("Bahnschrift")
    f.setPixelSize(px)
    f.setWeight(tebal)
    return f


class Jalan(QWidget):
    """Satu patok kilometer per langkah. Klik atau panah kiri/kanan memilih; Spasi menandai."""

    dipilih = pyqtSignal(int)
    ditandai = pyqtSignal(int)

    def __init__(self, nama):
        super().__init__()
        self.nama, self.beres, self.pilih, self.posisi, self.sorot = nama, [False] * len(nama), 0, 0.0, -1
        self.setMinimumHeight(128)
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)
        self.setMouseTracking(True)
        self.setFocusPolicy(Qt.FocusPolicy.StrongFocus)
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.gerak = QVariantAnimation(self)
        self.gerak.setDuration(700)
        self.gerak.setEasingCurve(QEasingCurve.Type.InOutCubic)
        self.gerak.valueChanged.connect(self._geser)

    def _geser(self, nilai):
        self.posisi = nilai
        self.update()

    def atur(self, beres, pilih):
        self.beres, self.pilih = list(beres), pilih
        tujuan = float(next((i for i, b in enumerate(self.beres) if not b), len(self.beres) - 1))
        self.gerak.stop()
        if self.isVisible() and boleh_bergerak() and tujuan != self.posisi:
            self.gerak.setStartValue(float(self.posisi))
            self.gerak.setEndValue(tujuan)
            self.gerak.start()
        else:
            self.posisi = tujuan
        self.setAccessibleName(f"Langkah {pilih + 1} dari {len(self.nama)}: {self.nama[pilih]}. "
                               f"{'Selesai' if self.beres[pilih] else 'Belum selesai'}.")
        self.update()

    def x_patok(self, i):
        tepi = 34
        return tepi + (self.width() - 2 * tepi) * i / max(1, len(self.nama) - 1)

    def patok_di(self, x):
        return min(range(len(self.nama)), key=lambda i: abs(self.x_patok(i) - x))

    def mousePressEvent(self, e):
        self.dipilih.emit(self.patok_di(e.position().x()))

    def mouseDoubleClickEvent(self, e):
        self.ditandai.emit(self.patok_di(e.position().x()))

    def mouseMoveEvent(self, e):
        i = self.patok_di(e.position().x())
        if i != self.sorot:
            self.sorot = i
            QToolTip.showText(e.globalPosition().toPoint(), f"{i + 1}. {self.nama[i]}", self)
            self.update()

    def leaveEvent(self, _):
        self.sorot = -1
        self.update()

    def keyPressEvent(self, e):
        if e.key() in (Qt.Key.Key_Left, Qt.Key.Key_Right):
            arah = 1 if e.key() == Qt.Key.Key_Right else -1
            self.dipilih.emit(max(0, min(len(self.nama) - 1, self.pilih + arah)))
        elif e.key() == Qt.Key.Key_Space:
            self.ditandai.emit(self.pilih)
        else:
            super().keyPressEvent(e)

    def paintEvent(self, _):
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        aspal = QRectF(0, 82, self.width(), 40)
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(QColor(tema.ASPAL))
        p.drawRoundedRect(aspal, 10, 10)
        tengah = aspal.center().y()
        x_motor = self.x_patok(self.posisi)
        garis = QPen(QColor("#66727C"), 3, Qt.PenStyle.CustomDashLine, Qt.PenCapStyle.FlatCap)
        garis.setDashPattern([5, 4])
        p.setPen(garis)
        p.drawLine(QPointF(14, tengah), QPointF(self.width() - 14, tengah))
        p.setPen(QPen(QColor(tema.MARKA), 4))  # bagian jalan yang sudah dilalui
        p.drawLine(QPointF(14, tengah), QPointF(x_motor, tengah))

        for i, beres in enumerate(self.beres):
            x, angkat = self.x_patok(i), 5 if i in (self.pilih, self.sorot) else 0
            badan = QRectF(x - 15, 36 - angkat, 30, 46 + angkat)
            p.setPen(QPen(QColor(tema.TINTA if i == self.pilih else "#AEB6B1"), 2 if i == self.pilih else 1))
            p.setBrush(QColor("white"))
            p.drawRoundedRect(badan, 9, 9)
            topi = QRectF(badan.x(), badan.y(), badan.width(), 15)
            p.setPen(Qt.PenStyle.NoPen)
            p.setBrush(QColor(tema.RAMBU if beres else tema.MARKA))
            p.drawRoundedRect(topi, 9, 9)
            p.drawRect(topi.adjusted(0, 8, 0, 0))
            p.setPen(QColor(tema.TINTA))
            p.setFont(_huruf(17))
            p.drawText(badan.adjusted(0, 13, 0, 0), Qt.AlignmentFlag.AlignCenter, str(i + 1))
        if self.hasFocus():
            p.setPen(QPen(QColor(tema.RAMBU), 2, Qt.PenStyle.DotLine))
            p.setBrush(Qt.BrushStyle.NoBrush)
            p.drawRoundedRect(QRectF(self.x_patok(self.pilih) - 20, 26, 40, 60), 10, 10)

        p.setPen(QPen(QColor("white"), 2))
        p.setBrush(QColor(tema.MARKA))
        p.drawEllipse(QPointF(x_motor, tengah), 17, 17)
        p.drawPixmap(QPointF(x_motor - 11, tengah - 11), tema.pixmap("barang", tema.TINTA, 22, 2.0))


class Linimasa(QWidget):
    """Petunjuk disebar menurut waktunya, dari hari kejadian sampai sekarang. Klik titik untuk memilih barisnya."""

    dipilih = pyqtSignal(int)

    def __init__(self):
        super().__init__()
        self.titik, self.awal, self.akhir, self.pilih = [], None, None, -1
        self.setFixedHeight(104)
        self.setMouseTracking(True)
        self.setAccessibleName("Linimasa petunjuk")

    def atur(self, data, awal=None):
        self.titik = []
        for i, d in enumerate(data):
            try:
                w = datetime.strptime(d.get("waktu") or "", "%Y-%m-%d %H:%M")
            except ValueError:
                continue
            self.titik.append((w, i, d))
        self.titik.sort(key=lambda t: t[0])
        semua = [t[0] for t in self.titik] + ([awal] if awal else [])
        self.kejadian = awal
        self.awal = min(semua, default=None)
        self.akhir = max(semua + [datetime.now()], default=None)
        self.pilih = -1
        self.setVisible(bool(self.titik))
        self.update()

    def x(self, waktu):
        rentang = (self.akhir - self.awal).total_seconds() or 1
        return 24 + (self.width() - 48) * (waktu - self.awal).total_seconds() / rentang

    def posisi(self):
        """(x, y, nomor baris, data); titik yang berdekatan ditumpuk ke atas."""
        hasil = []
        for w, i, d in self.titik:
            x, y = self.x(w), 62
            while any(abs(x - a) < 17 and y == b for a, b, *_ in hasil) and y > 12:
                y -= 17
            hasil.append((x, y, i, d))
        return hasil

    def kena(self, p):
        return next(((i, d) for x, y, i, d in self.posisi() if abs(p.x() - x) <= 9 and abs(p.y() - y) <= 9), None)

    def mousePressEvent(self, e):
        ada = self.kena(e.position())
        if ada:
            self.dipilih.emit(ada[0])

    def mouseMoveEvent(self, e):
        ada = self.kena(e.position())
        self.setCursor(Qt.CursorShape.PointingHandCursor if ada else Qt.CursorShape.ArrowCursor)
        if ada:
            d = ada[1]
            QToolTip.showText(e.globalPosition().toPoint(),
                              "\n".join(x for x in (d["judul"], d.get("waktu"), d.get("lokasi"), d.get("keyakinan")) if x), self)
        else:
            QToolTip.hideText()

    def paintEvent(self, _):
        if not self.titik:
            return
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        p.setPen(QPen(QColor(tema.ASPAL), 4, cap=Qt.PenCapStyle.RoundCap))
        p.drawLine(24, 76, self.width() - 24, 76)
        p.setFont(_huruf(12, QFont.Weight.Normal))
        p.setPen(QColor(tema.REDUP))
        kiri = "Hari kejadian" if self.kejadian and self.kejadian == self.awal else f"{self.awal:%d-%m-%Y}"
        p.drawText(QRectF(14, 84, 200, 18), Qt.AlignmentFlag.AlignLeft, kiri)
        p.drawText(QRectF(self.width() - 214, 84, 200, 18), Qt.AlignmentFlag.AlignRight, "Sekarang")
        if self.kejadian:
            p.setPen(QPen(QColor(tema.MERAH), 3))
            x = self.x(self.kejadian)
            p.drawLine(QPointF(x, 67), QPointF(x, 83))
        for x, y, i, d in self.posisi():
            p.setPen(QPen(QColor(tema.TINTA if i == self.pilih else "white"), 2.5))
            p.setBrush(QColor(tema.WARNA_STATUS.get(d.get("keyakinan"), "#8A9690")))
            p.drawEllipse(QPointF(x, y), 8 if i == self.pilih else 7, 8 if i == self.pilih else 7)


class JalurCari(QProgressBar):
    """Bilah kemajuan berupa jalan; garis markanya berjalan selama pencarian."""

    def __init__(self):
        super().__init__()
        self.geser = 0
        self.setTextVisible(False)
        self.setFixedHeight(22)
        self.detak = QTimer(self)
        self.detak.timeout.connect(self._maju)

    def _maju(self):
        self.geser = (self.geser + 2) % 24
        self.update()

    def showEvent(self, e):
        if boleh_bergerak():
            self.detak.start(50)
        super().showEvent(e)

    def hideEvent(self, e):
        self.detak.stop()
        super().hideEvent(e)

    def paintEvent(self, _):
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(QColor(tema.ASPAL))
        p.drawRoundedRect(QRectF(self.rect()), 7, 7)
        bagian = max(0, self.value()) / max(1, self.maximum())
        lebar = (self.width() - 22) * bagian
        p.setClipRect(QRectF(0, 0, self.width(), self.height()))
        p.setBrush(QColor("#66727C"))
        for x in range(-24 + self.geser, self.width(), 24):
            p.drawRect(QRectF(x, self.height() / 2 - 1.5, 12, 3))
        p.setBrush(QColor(tema.MARKA))
        p.drawRoundedRect(QRectF(4, self.height() / 2 - 2, lebar, 4), 2, 2)
        p.drawEllipse(QPointF(11 + lebar, self.height() / 2), 8, 8)


class Palet(QDialog):
    """Pencarian cepat (Ctrl+K). `sumber(teks)` mengembalikan daftar (judul, keterangan, kata_kunci, aksi)."""

    def __init__(self, induk, sumber):
        super().__init__(induk, Qt.WindowType.Popup | Qt.WindowType.FramelessWindowHint)
        self.sumber, self.isi_daftar = sumber, []
        self.setObjectName("palet")
        self.ketik = QLineEdit()
        self.ketik.setPlaceholderText("Halaman, barang, plat, nomor HP, atau petunjuk")
        self.daftar = QListWidget()
        self.daftar.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        tata = QVBoxLayout(self)
        tata.setContentsMargins(10, 10, 10, 10)
        tata.addWidget(self.ketik)
        tata.addWidget(self.daftar)
        self.ketik.textChanged.connect(self.saring)
        self.ketik.returnPressed.connect(self.jalankan)
        self.daftar.itemClicked.connect(lambda: self.jalankan())
        self.ketik.installEventFilter(self)

    def buka(self):
        induk = self.parentWidget()
        lebar = min(640, induk.width() - 80)
        self.resize(lebar, min(440, induk.height() - 140))
        self.move(induk.mapToGlobal(induk.rect().topLeft()) + QPointF((induk.width() - lebar) / 2, 70).toPoint())
        self.ketik.clear()
        self.saring()
        self.show()
        self.ketik.setFocus()

    def saring(self):
        teks = self.ketik.text().strip()
        kata = teks.lower().split()
        rapat = re.sub(r"\s", "", teks.lower())
        self.isi_daftar = [x for x in self.sumber(teks)
                           if x[2] is None or all(k in x[2] for k in kata) or (rapat and rapat in re.sub(r"\s", "", x[2]))]
        self.daftar.clear()
        for judul, ket, _, _ in self.isi_daftar:
            b = QListWidgetItem(f"{judul}\n{ket}")
            b.setSizeHint(QSize(0, 48))
            self.daftar.addItem(b)
        self.daftar.setCurrentRow(0)

    def eventFilter(self, objek, e):
        if e.type() == QEvent.Type.KeyPress and e.key() in (Qt.Key.Key_Up, Qt.Key.Key_Down):
            n = self.daftar.count()
            if n:
                self.daftar.setCurrentRow((self.daftar.currentRow() + (1 if e.key() == Qt.Key.Key_Down else -1)) % n)
            return True
        return super().eventFilter(objek, e)

    def jalankan(self):
        i = self.daftar.currentRow()
        if 0 <= i < len(self.isi_daftar):
            self.close()
            self.isi_daftar[i][3]()
