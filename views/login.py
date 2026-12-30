import sys
from pathlib import Path

from PyQt5 import uic
from PyQt5.QtCore import Qt
from PyQt5.QtWidgets import (
    QApplication,
    QLabel,
    QLineEdit,
    QMainWindow,
    QMessageBox,
    QPushButton,
)

PROJE_KOK = Path(__file__).resolve().parent.parent
if str(PROJE_KOK) not in sys.path:
    sys.path.insert(0, str(PROJE_KOK))

from db.baglanti import db_al
from db.kullanici_servis import giris_dogrula, varsayilan_kullanicilari_olustur
from theme.stil import font_yukle, stil_uygula

UI_YOLU = PROJE_KOK / "ui" / "login.ui"


def sinyal_yeniden_bagla(sinyal, slot) -> None:
    try:
        sinyal.disconnect()
    except TypeError:
        pass
    sinyal.connect(slot)


class GirisPenceresi(QMainWindow):
    def __init__(self, aile_adi: str | None = None):
        super().__init__()
        self.aile_adi = aile_adi
        self.hedef_pencere = None

        if UI_YOLU.exists():
            uic.loadUi(str(UI_YOLU), self)

        self.setWindowTitle("Sanitas Klinik - Giriş")
        stil_uygula(self, aile_adi)
        self.gorunum_duzenle()
        self.db_hazirla()
        self.baglantilari_kur()

    def gorunum_duzenle(self) -> None:
        # login.ui içinde centralwidget sabitlendiği için pencereyle uyumlu hale getirilir
        merkez = self.centralWidget()
        if merkez is not None:
            merkez.setMinimumSize(self.size())
            merkez.setMaximumSize(self.size())

        lbl_unut = self.findChild(QLabel, "lblSifremiUnuttum")
        if lbl_unut is not None:
            lbl_unut.setCursor(Qt.PointingHandCursor)
            lbl_unut.mousePressEvent = lambda _event: QMessageBox.information(
                self,
                "Şifre Sıfırlama",
                "Şifre sıfırlama için sistem yöneticisi veya sekreterlik ile iletişime geçin.",
            )

    def db_hazirla(self) -> None:
        try:
            db_al()
            varsayilan_kullanicilari_olustur()
        except Exception as exc:
            QMessageBox.critical(
                self,
                "Veritabanı Hatası",
                f"MongoDB bağlantısı kurulamadı:\n{exc}",
            )

    def baglantilari_kur(self) -> None:
        txt_ad = self.findChild(QLineEdit, "txtAdSoyad")
        txt_sifre = self.findChild(QLineEdit, "txtSifre")
        btn_giris = self.findChild(QPushButton, "btnGiris")

        if txt_ad is None or txt_sifre is None or btn_giris is None:
            return

        txt_sifre.setEchoMode(QLineEdit.Password)
        giris_slot = lambda: self.giris_dene(txt_ad, txt_sifre)
        sinyal_yeniden_bagla(btn_giris.clicked, giris_slot)
        sinyal_yeniden_bagla(txt_sifre.returnPressed, giris_slot)

    def rol_penceresi_olustur(self, rol: str, kullanici: dict) -> QMainWindow | None:
        if rol == "sekreter":
            from views.sekreter import SekreterPenceresi

            return SekreterPenceresi(self.aile_adi, aktif_kullanici=kullanici)
        if rol == "doktor":
            from views.doktor import DoktorPenceresi

            return DoktorPenceresi(self.aile_adi, aktif_kullanici=kullanici)
        return None

    def giris_dene(self, txt_ad: QLineEdit, txt_sifre: QLineEdit) -> None:
        ad_soyad = txt_ad.text().strip()
        sifre = txt_sifre.text()

        if not ad_soyad or not sifre:
            QMessageBox.warning(
                self, "Eksik Bilgi", "Lütfen Ad Soyad ve şifre girin."
            )
            return

        try:
            kullanici = giris_dogrula(ad_soyad, sifre)
        except Exception as exc:
            QMessageBox.critical(
                self, "Veritabanı Hatası", f"Giriş sorgusu başarısız:\n{exc}"
            )
            return

        if not kullanici:
            QMessageBox.warning(
                self, "Giriş Başarısız", "Ad Soyad veya şifre hatalı."
            )
            return

        rol = (kullanici.get("rol") or "").strip().lower()
        hedef = self.rol_penceresi_olustur(rol, kullanici)
        if hedef is None:
            QMessageBox.warning(self, "Yetki Hatası", f"Tanımsız rol: {rol}")
            return

        self.hedef_pencere = hedef
        self.hedef_pencere.show()
        self.close()


def main():
    app = QApplication([])
    aile_adi = font_yukle(app, punto=8)
    pencere = GirisPenceresi(aile_adi)
    pencere.show()
    app.exec_()


if __name__ == "__main__":
    main()