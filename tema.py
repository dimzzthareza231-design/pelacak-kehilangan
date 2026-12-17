"""Tema visual: warna rambu jalan Indonesia, ikon garis, plat nomor, dan papan rambu."""
from PyQt6.QtCore import QByteArray, QRectF, QSize, Qt, QTemporaryDir
from PyQt6.QtGui import QColor, QFont, QFontMetricsF, QIcon, QPainter, QPen, QPixmap
from PyQt6.QtSvg import QSvgRenderer
from PyQt6.QtWidgets import QFrame, QSizePolicy, QWidget

RAMBU = "#00573F"
RAMBU_TUA = "#00432F"
MARKA = "#FFC72C"
TINTA = "#17211D"
REDUP = "#5B6862"
GARIS = "#DCE3DF"
HALUS = "#F3F7F5"
PILIH = "#E0ECE6"
MERAH = "#B3261E"
ASPAL = "#20272D"
ASPAL_2 = "#303A42"
BETON = "#EEF0ED"

WARNA_STATUS = {
    "Masih dicari": MERAH, "Terlihat / terlacak": "#B97A00", "Sudah kembali": "#1B7F4F",
    "Belum dicek": "#8A9690", "Mungkin": "#B97A00", "Kuat": "#1B7F4F", "Terbukti salah": "#C3CBC7",
    "Sangat kuat": MERAH, "Perlu dicek": "#B97A00", "Memuat persis": RAMBU, "Lemah": "#C3CBC7",
}

IKON = {
    "ringkasan": '<path d="M4 5h16M4 12h10M4 19h13"/>',
    "barang": '<circle cx="5.5" cy="16.5" r="3"/><circle cx="18.5" cy="16.5" r="3"/><path d="M8.5 16.5h5l2.5-6h-6l-3 3M14 6h2.5l2 10.5"/>',
    "petunjuk": '<path d="M12 21s7-6.2 7-11.5a7 7 0 0 0-14 0C5 14.800 12 21 12 21z"/><circle cx="12" cy="9.500" r="2.500"/>',
    "nomor": '<rect x="7" y="3" width="10" height="18" rx="2"/><path d="M11 17.500h2"/>',
    "cari": '<circle cx="10.500" cy="10.500" r="6.500"/><path d="M15.500 15.500L21 21"/>',
    "osint": '<circle cx="12" cy="12" r="3"/><path d="M2.500 12S6 5.500 12 5.500 21.500 12 21.500 12 18 18.500 12 18.500 2.500 12 2.500 12z"/>',
    "internet": '<circle cx="10" cy="10" r="7"/><path d="M3 10h14M10 3c2.300 2.300 2.800 4.600 2.800 7s-.5 4.700-2.800 7c-2.300-2.300-2.800-4.600-2.800-7S7.700 5.300 10 3zM15.500 15.500L21 21"/>',
    "cctv": '<path d="M3 8.500l13-4 2 6-13 4zM7.500 14l1.500 4.500h5M3 21v-5"/>',
    "peta": '<circle cx="12" cy="12" r="9"/><path d="M3 12h18M12 3c3 3 3.500 6 3.500 9s-.5 6-3.500 9c-3-3-3.500-6-3.500-9S9 6 12 3z"/>',
    "berkas": '<path d="M6 3h8l5 5v13H6zM14 3v5h5M9 13h7M9 17h7"/>',
    "tambah": '<path d="M12 5v14M5 12h14"/>',
    "keluar": '<path d="M14 4h6v6M20 4l-9 9M18 14v6H4V6h6"/>',
    "centang": '<path d="M5 12.500l4.500 4.500L19 7.500"/>',
    "bawah": '<path d="M6 9.500l6 6 6-6"/>',
}


def pixmap(nama, warna=TINTA, ukuran=20, tebal=1.8, skala=2):
    svg = (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" fill="none" stroke="{warna}" '
           f'stroke-width="{tebal}" stroke-linecap="round" stroke-linejoin="round">{IKON[nama]}</svg>')
    p = QPixmap(ukuran * skala, ukuran * skala)
    p.fill(Qt.GlobalColor.transparent)
    lukis = QPainter(p)
    QSvgRenderer(QByteArray(svg.encode())).render(lukis)
    lukis.end()
    p.setDevicePixelRatio(skala)
    return p


def ikon(nama, warna=TINTA, terpilih=None, ukuran=20):
    i = QIcon(pixmap(nama, warna, ukuran))
    if terpilih:
        i.addPixmap(pixmap(nama, terpilih, ukuran, 2.1), QIcon.Mode.Selected)
    return i


def titik(warna):
    """Titik status untuk sel tabel. Teksnya tetap ada, jadi warna bukan satu-satunya penanda."""
    p = QPixmap(28, 28)
    p.fill(Qt.GlobalColor.transparent)
    lukis = QPainter(p)
    lukis.setRenderHint(QPainter.RenderHint.Antialiasing)
    lukis.setPen(Qt.PenStyle.NoPen)
    lukis.setBrush(QColor(warna))
    lukis.drawEllipse(6, 6, 16, 16)
    lukis.end()
    i = QIcon()
    for mode in (QIcon.Mode.Normal, QIcon.Mode.Selected):
        i.addPixmap(p, mode)
    return i


def ikon_aplikasi(ukuran=256):
    """Rambu hijau dengan plat putih, dipakai di jendela dan berkas .exe."""
    p = QPixmap(ukuran, ukuran)
    p.fill(Qt.GlobalColor.transparent)
    lukis = QPainter(p)
    lukis.setRenderHint(QPainter.RenderHint.Antialiasing)
    u = ukuran / 256
    lukis.setPen(Qt.PenStyle.NoPen)
    lukis.setBrush(QColor(RAMBU))
    lukis.drawRoundedRect(QRectF(8 * u, 8 * u, 240 * u, 240 * u), 48 * u, 48 * u)
    lukis.setBrush(Qt.BrushStyle.NoBrush)
    lukis.setPen(QPen(QColor("white"), 14 * u))
    lukis.drawEllipse(QRectF(58 * u, 48 * u, 112 * u, 112 * u))
    lukis.setPen(QPen(QColor(MARKA), 26 * u, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap))
    lukis.drawLine(int(162 * u), int(152 * u), int(200 * u), int(196 * u))
    lukis.setPen(Qt.PenStyle.NoPen)
    lukis.setBrush(QColor("white"))
    lukis.drawRoundedRect(QRectF(80 * u, 88 * u, 68 * u, 32 * u), 6 * u, 6 * u)
    lukis.end()
    return p


class Plat(QWidget):
    """Plat nomor putih seperti yang berlaku sekarang. Barang tanpa plat memakai namanya."""

    def __init__(self):
        super().__init__()
        self.teks = ""
        self.setSizePolicy(QSizePolicy.Policy.Fixed, QSizePolicy.Policy.Fixed)

    def atur(self, teks):
        self.teks = teks
        self.setAccessibleName(f"Plat nomor {teks}")
        self.setVisible(bool(teks))
        self.updateGeometry()
        self.update()

    @staticmethod
    def huruf():
        f = QFont("Bahnschrift")
        f.setPixelSize(38)
        f.setWeight(QFont.Weight.Bold)
        f.setLetterSpacing(QFont.SpacingType.AbsoluteSpacing, 1.5)
        return f

    def sizeHint(self):
        return QSize(int(QFontMetricsF(self.huruf()).horizontalAdvance(self.teks)) + 64, 72)

    def paintEvent(self, _):
        lukis = QPainter(self)
        lukis.setRenderHint(QPainter.RenderHint.Antialiasing)
        kotak = QRectF(self.rect()).adjusted(1, 1, -1, -1)
        lukis.setPen(Qt.PenStyle.NoPen)
        lukis.setBrush(QColor("white"))
        lukis.drawRoundedRect(kotak, 8, 8)
        lukis.setBrush(Qt.BrushStyle.NoBrush)
        lukis.setPen(QPen(QColor(TINTA), 2))
        lukis.drawRoundedRect(kotak.adjusted(4, 4, -4, -4), 5, 5)
        lukis.setPen(QColor(TINTA))
        lukis.setFont(self.huruf())
        lukis.drawText(kotak, Qt.AlignmentFlag.AlignCenter, self.teks)


class Papan(QFrame):
    """Bentang aspal dengan garis marka putus-putus di tepi bawah."""

    def paintEvent(self, _):
        lukis = QPainter(self)
        lukis.setRenderHint(QPainter.RenderHint.Antialiasing)
        kotak = QRectF(self.rect())
        lukis.setPen(Qt.PenStyle.NoPen)
        lukis.setBrush(QColor(ASPAL))
        lukis.drawRoundedRect(kotak, 14, 14)
        lukis.setBrush(QColor(MARKA))
        for x in range(24, self.width() - 44, 46):
            lukis.drawRect(QRectF(x, self.height() - 13, 26, 4))


def gaya(folder):
    """Stylesheet aplikasi. QSS hanya bisa memuat gambar dari berkas, jadi ikon ditulis ke `folder`."""
    pixmap("centang", "#FFFFFF", 16, 3.2, 1).save(f"{folder}/centang.png")
    pixmap("centang", "#FFFFFF", 16, 3.2, 2).save(f"{folder}/centang@2x.png")
    pixmap("bawah", REDUP, 14, 2.4, 1).save(f"{folder}/bawah.png")
    pixmap("bawah", REDUP, 14, 2.4, 2).save(f"{folder}/bawah@2x.png")
    return f"""
* {{ font-family: 'Segoe UI'; font-size: 10pt; color: {TINTA}; }}
QDialog, QMessageBox {{ background: white; }}
QMainWindow, #halaman, QScrollArea, QStackedWidget {{ background: {BETON}; }}
QDialog #halaman, QDialog QScrollArea {{ background: white; }}
QToolTip {{ background: {TINTA}; color: white; border: 0; padding: 5px 8px; }}

#samping {{ background: {ASPAL}; }}
#merek {{ font-family: 'Bahnschrift'; font-size: 14pt; font-weight: 600; color: white; }}
#menu {{ background: transparent; border: 0; outline: 0; }}
#menu::item {{ padding: 5px 9px; border-left: 4px solid transparent; border-radius: 7px; margin: 1px 0; color: #C6CED4; }}
#menu::item:hover:!selected {{ background: {ASPAL_2}; color: white; }}
#menu::item:selected {{ background: {ASPAL_2}; border-left: 4px solid {MARKA}; color: white; font-weight: 600; }}
#menu::item:disabled {{ color: #7F8C96; background: transparent; padding: 8px 9px 2px 9px; }}

#atas {{ background: {BETON}; }}
QPushButton#cariCepat {{ background: white; border: 1px solid {GARIS}; border-radius: 10px; color: {REDUP};
  text-align: left; padding: 9px 14px; }}
QPushButton#cariCepat:hover {{ border-color: {ASPAL}; color: {TINTA}; }}
#palet {{ background: {ASPAL}; border: 1px solid #55616B; }}
#palet QLineEdit {{ font-size: 13pt; padding: 10px 12px; border: 2px solid {MARKA}; }}
#palet QListWidget {{ background: transparent; border: 0; outline: 0; }}
#palet QListWidget::item {{ color: #D5DCE1; border-radius: 7px; padding: 4px 8px; }}
#palet QListWidget::item:selected {{ background: {MARKA}; color: {TINTA}; }}

#judul {{ font-family: 'Bahnschrift'; font-size: 23pt; font-weight: 600; }}
#bagian {{ font-family: 'Bahnschrift'; font-size: 13.5pt; font-weight: 600; }}
#sub {{ color: {REDUP}; }}
#kartu {{ background: white; border: 1px solid {GARIS}; border-radius: 12px; }}
#samping #tautan {{ color: #9AA5AD; font-size: 9pt; }}
#angka {{ font-family: 'Bahnschrift'; font-size: 15pt; font-weight: 600; }}
#kosong {{ background: white; border-radius: 10px; padding: 30px; font-size: 11pt; color: {REDUP}; }}

#papanJudul {{ font-family: 'Bahnschrift'; font-size: 19pt; font-weight: 600; color: white; }}
#papanTeks {{ color: #C6CED4; }}
#hitung {{ font-family: 'Bahnschrift'; font-size: 30pt; font-weight: 600; color: {MARKA}; }}
#langkahTeks {{ font-family: 'Bahnschrift'; font-size: 13.5pt; }}
QPushButton#baris {{ background: transparent; border: 1px solid transparent; border-bottom-color: {GARIS}; border-radius: 0; }}
QPushButton#baris:hover {{ background: {HALUS}; }}
QPushButton#baris:focus {{ border: 1px solid {RAMBU}; }}
QPushButton#marka {{ background: {MARKA}; border: 1px solid {MARKA}; color: {TINTA}; font-weight: 600; }}
QPushButton#marka:hover {{ background: #FFD65E; }}
QPushButton#marka:focus {{ border: 1px solid white; }}

QLineEdit, QPlainTextEdit, QTextBrowser, QComboBox {{ background: white; border: 1px solid #B7C3BD; border-radius: 7px;
  padding: 7px 9px; selection-background-color: {RAMBU}; selection-color: white; }}
QLineEdit:focus, QPlainTextEdit:focus, QComboBox:focus {{ border: 1px solid {RAMBU}; background: #FBFDFC; }}
QLineEdit:disabled, QComboBox:disabled {{ background: {HALUS}; color: #8A9690; }}
QComboBox::drop-down {{ border: 0; width: 30px; }}
QComboBox::down-arrow {{ image: url({folder}/bawah.png); width: 14px; height: 14px; }}
QComboBox QAbstractItemView {{ background: white; border: 1px solid {GARIS}; padding: 4px; outline: 0;
  selection-background-color: {PILIH}; selection-color: {TINTA}; }}
#keluaran {{ font-family: Consolas; font-size: 9pt; background: {HALUS}; border-color: {GARIS}; }}

QPushButton {{ background: white; border: 1px solid #B7C3BD; border-radius: 7px; padding: 8px 15px; }}
QPushButton:hover {{ background: {HALUS}; border-color: #8FA098; }}
QPushButton:pressed {{ background: {PILIH}; }}
QPushButton:focus {{ border: 1px solid {RAMBU}; }}
QPushButton:disabled {{ color: #9BA7A1; border-color: {GARIS}; }}
QPushButton#utama {{ background: {RAMBU}; border-color: {RAMBU}; color: white; font-weight: 600; }}
QPushButton#utama:hover {{ background: {RAMBU_TUA}; }}
QPushButton#utama:focus {{ border: 1px solid {MARKA}; }}
QPushButton#utama:disabled {{ background: #A9C4B9; border-color: #A9C4B9; }}
QPushButton#tautan {{ background: transparent; border: 1px solid transparent; color: {RAMBU}; padding: 6px 4px; text-align: left; }}
QPushButton#tautan:hover {{ text-decoration: underline; }}
QPushButton#tautan:focus {{ border: 1px solid {RAMBU}; }}

QCheckBox {{ spacing: 11px; padding: 6px 2px; }}
QCheckBox::indicator {{ width: 18px; height: 18px; border: 1px solid #8FA098; border-radius: 5px; background: white; }}
QCheckBox::indicator:hover, QCheckBox::indicator:focus {{ border: 1px solid {RAMBU}; }}
QCheckBox::indicator:checked {{ background: {RAMBU}; border-color: {RAMBU}; image: url({folder}/centang.png); }}
QCheckBox:checked {{ color: {REDUP}; }}
QProgressBar {{ background: {PILIH}; border: 0; border-radius: 4px; }}
QProgressBar::chunk {{ background: {RAMBU}; border-radius: 4px; }}

QTableWidget {{ background: white; border: 1px solid {GARIS}; border-radius: 10px; outline: 0; selection-background-color: {PILIH}; selection-color: {TINTA}; }}
QTableWidget::item {{ padding: 0 10px; border-bottom: 1px solid #EAEFEC; }}
QTableWidget::item:selected {{ background: {PILIH}; color: {TINTA}; }}
QHeaderView {{ background: white; }}
QHeaderView::section {{ background: white; color: {REDUP}; border: 0; border-bottom: 1px solid #B7C3BD; padding: 9px 10px; }}
QListWidget {{ background: white; border: 1px solid #B7C3BD; border-radius: 7px; }}

QScrollBar:vertical {{ background: transparent; width: 12px; margin: 2px; }}
QScrollBar::handle:vertical {{ background: #C5D0CA; border-radius: 4px; min-height: 36px; }}
QScrollBar::handle:vertical:hover {{ background: #9FB0A7; }}
QScrollBar:horizontal {{ background: transparent; height: 12px; margin: 2px; }}
QScrollBar::handle:horizontal {{ background: #C5D0CA; border-radius: 4px; min-width: 36px; }}
QScrollBar::add-line, QScrollBar::sub-line, QScrollBar::add-page, QScrollBar::sub-page {{ background: none; border: 0; width: 0; height: 0; }}
"""


def pasang(app):
    """Terapkan tema. Folder ikon dititipkan ke `app` supaya terhapus saat aplikasi ditutup."""
    app.setStyle("Fusion")
    app.styleHints().setColorScheme(Qt.ColorScheme.Light)
    app.folder_tema = QTemporaryDir()
    app.setStyleSheet(gaya(app.folder_tema.path().replace("\\", "/")))
    app.setWindowIcon(QIcon(ikon_aplikasi()))
