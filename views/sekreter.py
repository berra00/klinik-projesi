import sys
from pathlib import Path

from PyQt5 import uic
from PyQt5.QtCore import QDate, Qt, QTime
from PyQt5.QtWidgets import (
    QApplication,
    QComboBox,
    QDateEdit,
    QHeaderView,
    QLabel,
    QLineEdit,
    QMainWindow,
    QMessageBox,
    QPushButton,
    QStackedWidget,
    QTableWidget,
    QTableWidgetItem,
    QTimeEdit,
    QVBoxLayout,
    QWidget,
)

PROJE_KOK = Path(__file__).resolve().parent.parent
if str(PROJE_KOK) not in sys.path:
    sys.path.insert(0, str(PROJE_KOK))

from db.hasta_servis import (
    hasta_ekle,
    hasta_guncelle,
    hasta_sil,
    hastalari_listele,
)
from db.kullanici_servis import doktorlari_listele
from db.randevu_servis import (
    aylik_randevu_istatistigi,
    haftalik_randevu_istatistigi,
    randevu_durum_guncelle,
    randevu_ekle,
    randevu_guncelle,
    randevu_sil,
    randevulari_listele,
    ust_bar_sayaclari,
)
from theme.stil import font_yukle, stil_uygula
from views.grafik_widget import HaftalikRandevuGrafik

UI_YOLU = PROJE_KOK / "ui" / "sekreter.ui"


def cikis_yap(pencere: QMainWindow) -> None:
    from views.login import GirisPenceresi

    pencere.login_penceresi = GirisPenceresi(getattr(pencere, "aile_adi", None))
    pencere.login_penceresi.show()
    pencere.close()


def buton_bagla(btn: QPushButton | None, slot, checkable: bool | None = None) -> None:
    if btn is None:
        return
    if checkable is not None:
        btn.setCheckable(checkable)
    try:
        btn.clicked.disconnect()
    except TypeError:
        pass
    btn.clicked.connect(slot)


def tablo_sinyallerini_bagla(tbl: QTableWidget | None, secim_slot, satir_slot) -> None:
    if tbl is None:
        return
    for sinyal in (tbl.itemSelectionChanged, tbl.cellClicked):
        try:
            sinyal.disconnect()
        except TypeError:
            pass
    tbl.itemSelectionChanged.connect(secim_slot)
    tbl.cellClicked.connect(lambda row, _col: satir_slot(row))


def randevu_saat_aralikta_mi(qtime: QTime) -> bool:
    sabah = QTime(9, 0) <= qtime <= QTime(12, 0)
    ogleden_sonra = QTime(13, 0) <= qtime <= QTime(17, 0)
    return sabah or ogleden_sonra


def doktor_etiketi(doktor: dict) -> str:
    ad = (doktor.get("ad_soyad") or "").strip()
    if ad and not ad.casefold().startswith("dr."):
        ad = f"Dr. {ad}"
    brans = (doktor.get("brans") or "").strip()
    return f"{ad} - {brans}" if brans else ad


class SekreterPenceresi(QMainWindow):
    def __init__(
        self,
        aile_adi: str | None = None,
        aktif_kullanici: dict | None = None,
    ):
        super().__init__()
        self.aile_adi = aile_adi
        self.aktif_kullanici = aktif_kullanici
        self.login_penceresi = None
        self.secili_hasta_id: str | None = None
        self.secili_randevu_id: str | None = None

        if UI_YOLU.exists():
            uic.loadUi(str(UI_YOLU), self)

        self.setWindowTitle("Sanitas Klinik - Sekreter Paneli")
        stil_uygula(self, aile_adi)
        self.grafik_kur()
        self.tablolari_yapilandir()

        self.tarih_saat_varsayilanlari()
        self.menu_baglantilarini_kur()
        self.crud_baglantilarini_kur()
        self.verileri_yenile()

    def grafik_kur(self) -> None:
        widget_grafik = self.findChild(QWidget, "widgetGrafik")
        if widget_grafik is None:
            return
        layout = widget_grafik.layout()
        if layout is None:
            layout = QVBoxLayout(widget_grafik)
            layout.setContentsMargins(0, 0, 0, 0)
        if not hasattr(self, "grafik_randevu"):
            self.grafik_randevu = HaftalikRandevuGrafik(
                widget_grafik, varsayilan_mod="haftalik"
            )
            self.grafik_randevu.setMinimumHeight(440)
            self.grafik_randevu.mod_degisti.connect(lambda _mod: self.verileri_yenile())
            layout.addWidget(self.grafik_randevu)

    def grafik_yenile(self, randevular: list[dict] | None = None) -> None:
        if not hasattr(self, "grafik_randevu"):
            return
        kayitlar = randevular if randevular is not None else randevulari_listele()
        bekleyen = sum(1 for r in kayitlar if r.get("durum") == "bekliyor")
        tamamlanan = sum(1 for r in kayitlar if r.get("durum") == "tamamlandi")
        iptal = sum(1 for r in kayitlar if r.get("durum") == "iptal")
        dagilim = {
            "Bekliyor": bekleyen,
            "Tamamlandı": tamamlanan,
            "İptal": iptal,
        }
        self.grafik_randevu.ozet_kartlari_guncelle(
            bekleyen=bekleyen,
            toplam=len(kayitlar),
            tamamlanan=tamamlanan,
            iptal=iptal,
        )
        try:
            mod = self.grafik_randevu.mod()
            veriler = (
                aylik_randevu_istatistigi(6)
                if mod == "aylik"
                else haftalik_randevu_istatistigi(6)
            )
            self.grafik_randevu.guncelle(
                veriler,
                mod=mod,
                alt_baslik="Tüm Klinik",
                durum_dagilimi=dagilim,
            )
        except Exception as exc:
            print("GRAFIK HATASI:", exc)

    def tablolari_yapilandir(self) -> None:
        for tbl in self.findChildren(QTableWidget):
            tbl.setWordWrap(False)
            tbl.setTextElideMode(Qt.ElideRight)

            h_header = tbl.horizontalHeader()
            h_header.setHighlightSections(False)
            h_header.setStretchLastSection(False)

            if tbl.objectName() == "tblRandevuListesi":
                h_header.setSectionResizeMode(0, QHeaderView.Stretch)
                h_header.setSectionResizeMode(1, QHeaderView.Stretch)
                h_header.setSectionResizeMode(2, QHeaderView.Fixed)
                h_header.setSectionResizeMode(3, QHeaderView.Fixed)
                tbl.setColumnWidth(2, 118)
                tbl.setColumnWidth(3, 72)
            else:
                h_header.setSectionResizeMode(QHeaderView.Stretch)

            v_header = tbl.verticalHeader()
            v_header.setVisible(False)
            v_header.setSectionResizeMode(QHeaderView.Fixed)
            v_header.setDefaultSectionSize(36)

    def hasta_guncelle_olayi(self) -> None:
        hasta_id = self.secili_id_veya_satir(
            self.secili_hasta_id, "tblHastaListesi", self.satir_hasta_al
        )
        if not hasta_id:
            QMessageBox.warning(self, "Seçim Yok", "Lütfen güncellenecek hastayı seçin.")
            return

        ad = (self.findChild(QLineEdit, "txtHastaAdSoyad") or QLineEdit()).text().strip()
        tc = (self.findChild(QLineEdit, "txtHastaTc") or QLineEdit()).text().strip()
        tel = (self.findChild(QLineEdit, "txtHastaTel") or QLineEdit()).text().strip()
        adres = (self.findChild(QLineEdit, "txtHastaAdres") or QLineEdit()).text().strip()

        if not ad or not tc:
            QMessageBox.warning(self, "Eksik Bilgi", "Ad Soyad ve T.C. No zorunludur.")
            return

        alanlar = {
            "ad_soyad": ad,
            "tc_no": tc,
            "telefon": tel,
            "adres": adres,
        }
        try:
            if not hasta_guncelle(hasta_id, alanlar):
                QMessageBox.warning(
                    self,
                    "Güncellenemedi",
                    f"Kayıt bulunamadı (ID: {hasta_id}).",
                )
                return
            self.secili_hasta_id = hasta_id
            self.verileri_yenile()
            QMessageBox.information(self, "Güncellendi", "Hasta bilgileri güncellendi.")
        except Exception as exc:
            QMessageBox.critical(self, "Hata", f"Hasta güncellenemedi:\n{exc}")

    def tarih_saat_varsayilanlari(self) -> None:
        bugun = QDate.currentDate()
        date_edit = self.findChild(QDateEdit, "dateRandevu")
        if date_edit is not None:
            date_edit.setDisplayFormat("dd.MM.yyyy")
            date_edit.setCalendarPopup(True)
            date_edit.setMinimumDate(bugun)
            if date_edit.date() < bugun:
                date_edit.setDate(bugun)

        time_edit = self.findChild(QTimeEdit, "timeRandevu")
        if time_edit is not None:
            time_edit.setDisplayFormat("HH:mm")
            if not randevu_saat_aralikta_mi(time_edit.time()):
                time_edit.setTime(QTime(9, 0))

    def randevu_zamanini_dogrula(
        self,
        date_edit: QDateEdit | None,
        time_edit: QTimeEdit | None,
    ) -> tuple[str, str] | None:
        bugun = QDate.currentDate()
        qdate = date_edit.date() if date_edit is not None else bugun
        qtime = time_edit.time() if time_edit is not None else QTime(9, 0)

        if qdate < bugun:
            QMessageBox.warning(
                self,
                "Geçersiz Tarih",
                "Geçmiş tarihe randevu alınamaz. Bugün veya sonrası bir tarih seçin.",
            )
            return None

        if not randevu_saat_aralikta_mi(qtime):
            QMessageBox.warning(
                self,
                "Çalışma Saatleri Dışı",
                "Randevular yalnızca 09:00-12:00 ve 13:00-17:00 saatleri arasında alınabilir.",
            )
            return None

        return qdate.toString("yyyy-MM-dd"), qtime.toString("HH:mm")

    def sayfa_ac(self, sayfa_adi: str, aktif_buton: QPushButton | None) -> None:
        stack = self.findChild(QStackedWidget, "stackedIcerik")
        hedef = self.findChild(QWidget, sayfa_adi)
        if stack is None or hedef is None:
            return

        stack.setCurrentWidget(hedef)

        for btn_adi in ("btnAnasayfa", "btnHastalar", "btnRandevular"):
            btn = self.findChild(QPushButton, btn_adi)
            if btn is None:
                continue
            aktif = btn is aktif_buton
            if btn.isCheckable():
                btn.setChecked(aktif)
            btn.setProperty("aktif", aktif)
            st = btn.style()
            st.unpolish(btn)
            st.polish(btn)
            btn.update()

        self.verileri_yenile()

    def menu_baglantilarini_kur(self) -> None:
        eslesmeler = (
            ("btnAnasayfa", "pageGrafik"),
            ("btnHastalar", "pageHastalar"),
            ("btnRandevular", "pageRandevular"),
        )
        ilk_buton = None
        for btn_adi, sayfa_adi in eslesmeler:
            btn = self.findChild(QPushButton, btn_adi)
            if btn is None:
                continue
            if ilk_buton is None:
                ilk_buton = btn
            buton_bagla(
                btn,
                lambda checked, s=sayfa_adi, b=btn: self.sayfa_ac(s, b),
                checkable=True,
            )

        buton_bagla(
            self.findChild(QPushButton, "btnCikis"),
            lambda: cikis_yap(self),
            checkable=False,
        )

        self.sayfa_ac("pageGrafik", ilk_buton)

    def crud_baglantilarini_kur(self) -> None:
        lbl_personel = self.findChild(QLabel, "lblPersonel")
        if lbl_personel is not None:
            ad = (self.aktif_kullanici or {}).get("ad_soyad")
            lbl_personel.setText(f"Personel : {ad}" if ad else "Personel : Sekreter")

        tablo_sinyallerini_bagla(
            self.findChild(QTableWidget, "tblHastaListesi"),
            self.hasta_secildi,
            self.satir_hasta_al,
        )
        tablo_sinyallerini_bagla(
            self.findChild(QTableWidget, "tblRandevuListesi"),
            self.randevu_secildi,
            self.satir_randevu_al,
        )

        baglantilar = (
            ("btnHastaEkle", self.hasta_ekle_olayi),
            ("btnHastaGuncelle", self.hasta_guncelle_olayi),
            ("btnHastaFormTemizle", self.hasta_formu_temizle),
            ("btnHastaSil", self.hasta_sil_olayi),
            ("btnHastaListesiSil", self.hasta_listesi_sil_olayi),
            ("btnRandevuEkle", self.randevu_ekle_olayi),
            ("btnRandevulariTemizle", self.randevu_formu_temizle),
            ("btnRandevuIptal", self.randevu_iptal_olayi),
            ("btnRandevuGuncelle", self.randevu_guncelle_olayi),
        )
        for btn_adi, slot in baglantilar:
            buton_bagla(self.findChild(QPushButton, btn_adi), slot)

    def satir_verisi_al(self, tablo_adi: str, row: int):
        tbl = self.findChild(QTableWidget, tablo_adi)
        if tbl is None or row < 0:
            return None, None
        item0 = tbl.item(row, 0)
        if item0 is None:
            return None, None
        veri = item0.data(Qt.UserRole)
        if isinstance(veri, dict):
            kayit_id = str(veri["_id"]) if veri.get("_id") else None
            return veri, kayit_id
        if isinstance(veri, str):
            return None, veri
        return None, item0.text()

    def secili_id_veya_satir(self, mevcut_id: str | None, tablo_adi: str, satir_al) -> str | None:
        if mevcut_id:
            return mevcut_id
        tbl = self.findChild(QTableWidget, tablo_adi)
        if tbl is not None and tbl.currentRow() >= 0:
            satir_al(tbl.currentRow())
        return getattr(
            self,
            "secili_hasta_id" if tablo_adi == "tblHastaListesi" else "secili_randevu_id",
        )

    def hasta_formu_temizle(self) -> None:
        self.secili_hasta_id = None
        for ad in ("txtHastaAdSoyad", "txtHastaTc", "txtHastaTel", "txtHastaAdres"):
            w = self.findChild(QLineEdit, ad)
            if w is not None:
                w.clear()

    def randevu_formu_temizle(self) -> None:
        self.secili_randevu_id = None
        for ad in ("cmbHastalar", "cmbDoktorlar"):
            cmb = self.findChild(QComboBox, ad)
            if cmb is not None and cmb.count() > 0:
                cmb.setCurrentIndex(0)

    def satir_hasta_al(self, row: int) -> None:
        veri, kayit_id = self.satir_verisi_al("tblHastaListesi", row)
        if kayit_id is None and veri is None:
            return
        self.secili_hasta_id = kayit_id
        if not isinstance(veri, dict):
            return

        alan_eslesme = (
            ("txtHastaAdSoyad", "ad_soyad"),
            ("txtHastaTc", "tc_no"),
            ("txtHastaTel", "telefon"),
            ("txtHastaAdres", "adres"),
        )
        for widget_adi, anahtar in alan_eslesme:
            w = self.findChild(QLineEdit, widget_adi)
            if w is not None:
                w.setText(veri.get(anahtar, ""))

    def hasta_secildi(self) -> None:
        tbl = self.findChild(QTableWidget, "tblHastaListesi")
        if tbl is not None and tbl.currentRow() >= 0:
            self.satir_hasta_al(tbl.currentRow())

    def satir_randevu_al(self, row: int) -> None:
        veri, kayit_id = self.satir_verisi_al("tblRandevuListesi", row)
        if kayit_id is None and veri is None:
            return
        self.secili_randevu_id = kayit_id
        if not isinstance(veri, dict):
            return

        date_edit = self.findChild(QDateEdit, "dateRandevu")
        if date_edit is not None and veri.get("tarih"):
            qdate = QDate.fromString(str(veri["tarih"]), "yyyy-MM-dd")
            if qdate.isValid():
                date_edit.setDate(qdate)

        time_edit = self.findChild(QTimeEdit, "timeRandevu")
        if time_edit is not None and veri.get("saat"):
            qtime = QTime.fromString(str(veri["saat"]), "HH:mm")
            if qtime.isValid():
                time_edit.setTime(qtime)

    def randevu_secildi(self) -> None:
        tbl = self.findChild(QTableWidget, "tblRandevuListesi")
        if tbl is not None and tbl.currentRow() >= 0:
            self.satir_randevu_al(tbl.currentRow())

    def hasta_ekle_olayi(self) -> None:
        ad = (self.findChild(QLineEdit, "txtHastaAdSoyad") or QLineEdit()).text().strip()
        tc = (self.findChild(QLineEdit, "txtHastaTc") or QLineEdit()).text().strip()
        tel = (self.findChild(QLineEdit, "txtHastaTel") or QLineEdit()).text().strip()
        adres = (self.findChild(QLineEdit, "txtHastaAdres") or QLineEdit()).text().strip()

        if not ad or not tc:
            QMessageBox.warning(self, "Eksik Bilgi", "Ad Soyad ve T.C. No zorunludur.")
            return

        try:
            hasta_ekle(ad, tc, tel, adres)
            self.hasta_formu_temizle()
            self.verileri_yenile()
        except Exception as exc:
            QMessageBox.critical(self, "Hata", f"Hasta eklenemedi:\n{exc}")

    def hasta_sil_olayi(self) -> None:
        hasta_id = self.secili_id_veya_satir(
            self.secili_hasta_id, "tblHastaListesi", self.satir_hasta_al
        )
        if not hasta_id:
            QMessageBox.warning(self, "Seçim Yok", "Lütfen silinecek hastayı seçin.")
            return
        try:
            hasta_sil(hasta_id)
            self.hasta_formu_temizle()
            self.verileri_yenile()
        except Exception as exc:
            QMessageBox.critical(self, "Hata", f"Hasta silinemedi:\n{exc}")

    def hasta_listesi_sil_olayi(self) -> None:
        hastalar = hastalari_listele()
        if not hastalar:
            return
        onay = QMessageBox.question(
            self,
            "Onay",
            "Tüm hasta kayıtlarını silmek istediğinize emin misiniz?",
            QMessageBox.Yes | QMessageBox.No,
            QMessageBox.No,
        )
        if onay != QMessageBox.Yes:
            return
        try:
            for h in hastalar:
                if h.get("_id"):
                    hasta_sil(h["_id"])
            self.hasta_formu_temizle()
            self.verileri_yenile()
        except Exception as exc:
            QMessageBox.critical(self, "Hata", f"Hasta listesi silinemedi:\n{exc}")

    def randevu_ekle_olayi(self) -> None:
        cmb_hasta = self.findChild(QComboBox, "cmbHastalar")
        cmb_doktor = self.findChild(QComboBox, "cmbDoktorlar")
        date_edit = self.findChild(QDateEdit, "dateRandevu")
        time_edit = self.findChild(QTimeEdit, "timeRandevu")

        if (
            cmb_hasta is None
            or cmb_doktor is None
            or cmb_hasta.count() == 0
            or cmb_doktor.count() == 0
        ):
            QMessageBox.warning(self, "Eksik Bilgi", "Hasta ve doktor seçimi gerekli.")
            return

        zaman = self.randevu_zamanini_dogrula(date_edit, time_edit)
        if zaman is None:
            return
        tarih, saat = zaman

        hasta = cmb_hasta.currentData() or {}
        doktor = cmb_doktor.currentData() or {}

        try:
            randevu_ekle(
                hasta_id=hasta.get("_id", ""),
                hasta_ad=hasta.get("ad_soyad", cmb_hasta.currentText()),
                doktor_id=doktor.get("_id", ""),
                doktor_ad=doktor.get("ad_soyad", cmb_doktor.currentText()),
                telefon=hasta.get("telefon", ""),
                tarih=tarih,
                saat=saat,
            )
            self.verileri_yenile()
        except ValueError as exc:
            QMessageBox.warning(self, "Randevu Çakışması", str(exc))
        except Exception as exc:
            QMessageBox.critical(self, "Hata", f"Randevu eklenemedi:\n{exc}")

    def randevu_guncelle_olayi(self) -> None:
        randevu_id = self.secili_id_veya_satir(
            self.secili_randevu_id, "tblRandevuListesi", self.satir_randevu_al
        )
        if not randevu_id:
            QMessageBox.warning(self, "Seçim Yok", "Lütfen güncellenecek randevuyu seçin.")
            return

        date_edit = self.findChild(QDateEdit, "dateRandevu")
        time_edit = self.findChild(QTimeEdit, "timeRandevu")
        cmb_doktor = self.findChild(QComboBox, "cmbDoktorlar")

        zaman = self.randevu_zamanini_dogrula(date_edit, time_edit)
        if zaman is None:
            return
        tarih, saat = zaman

        alanlar = {"tarih": tarih, "saat": saat}
        if cmb_doktor is not None and cmb_doktor.currentData():
            doktor = cmb_doktor.currentData()
            alanlar["doktor_id"] = doktor.get("_id", "")
            alanlar["doktor_ad"] = doktor.get("ad_soyad", cmb_doktor.currentText())

        try:
            randevu_guncelle(randevu_id, alanlar)
            self.verileri_yenile()
        except Exception as exc:
            QMessageBox.critical(self, "Hata", f"Randevu güncellenemedi:\n{exc}")

    def randevu_iptal_olayi(self) -> None:
        randevu_id = self.secili_id_veya_satir(
            self.secili_randevu_id, "tblRandevuListesi", self.satir_randevu_al
        )
        if not randevu_id:
            QMessageBox.warning(
                self, "Seçim Yok", "Lütfen iptal edilecek randevuyu seçin."
            )
            return

        try:
            if not randevu_durum_guncelle(randevu_id, "iptal"):
                QMessageBox.warning(
                    self,
                    "Güncellenemedi",
                    "Randevu kaydı MongoDB'de bulunamadı.",
                )
                return
            self.verileri_yenile()
        except Exception as exc:
            QMessageBox.critical(self, "Hata", f"Randevu iptal edilemedi:\n{exc}")

    def tablo_doldur(
        self, tablo_adi: str, kayitlar: list[dict], sutun_alanlari: tuple[str, ...]
    ) -> None:
        tbl = self.findChild(QTableWidget, tablo_adi)
        if tbl is None:
            return
        tbl.blockSignals(True)
        tbl.setRowCount(len(kayitlar))
        for satir, kayit in enumerate(kayitlar):
            for sutun, anahtar in enumerate(sutun_alanlari):
                item = QTableWidgetItem(str(kayit.get(anahtar, "")))
                if sutun == 0:
                    item.setData(Qt.UserRole, kayit)
                tbl.setItem(satir, sutun, item)
            tbl.setRowHeight(satir, 36)
        tbl.blockSignals(False)

    def combo_doldur(self, combo_adi: str, kayitlar: list[dict], etiket_fn) -> None:
        cmb = self.findChild(QComboBox, combo_adi)
        if cmb is None:
            return
        onceki_id = (cmb.currentData() or {}).get("_id")
        cmb.clear()
        for kayit in kayitlar:
            cmb.addItem(etiket_fn(kayit), kayit)
        if onceki_id:
            for i in range(cmb.count()):
                if (cmb.itemData(i) or {}).get("_id") == onceki_id:
                    cmb.setCurrentIndex(i)
                    break

    def verileri_yenile(self) -> None:
        try:
            sayac = ust_bar_sayaclari()
            for lbl_adi, anahtar in (
                ("lblRandevular", "randevular"),
                ("lblHastalar", "aktif_hasta"),
                ("lblDoktorlar", "doktorlar"),
            ):
                lbl = self.findChild(QLabel, lbl_adi)
                if lbl is not None:
                    lbl.setText(str(sayac.get(anahtar, 0)))
        except Exception:
            return

        hastalar = hastalari_listele()
        self.tablo_doldur(
            "tblHastaListesi", hastalar, ("ad_soyad", "tc_no", "telefon")
        )
        self.combo_doldur(
            "cmbHastalar",
            hastalar,
            lambda h: f"{h.get('ad_soyad', '')} ({h.get('tc_no', '')})",
        )

        doktorlar = doktorlari_listele()
        self.combo_doldur("cmbDoktorlar", doktorlar, doktor_etiketi)

        randevular = randevulari_listele()
        for r in randevular:
            ad = (r.get("doktor_ad") or "").strip()
            if ad and not ad.casefold().startswith("dr."):
                r["doktor_ad"] = f"Dr. {ad}"

        self.tablo_doldur(
            "tblRandevuListesi",
            randevular,
            ("hasta_ad", "doktor_ad", "telefon", "saat"),
        )
        self.grafik_yenile(randevular)


def main():
    app = QApplication([])
    aile_adi = font_yukle(app, punto=8)
    pencere = SekreterPenceresi(aile_adi)
    pencere.show()
    app.exec_()


if __name__ == "__main__":
    main()