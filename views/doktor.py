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
    QTextEdit,
    QTimeEdit,
    QVBoxLayout,
    QWidget,
)

PROJE_KOK = Path(__file__).resolve().parent.parent
if str(PROJE_KOK) not in sys.path:
    sys.path.insert(0, str(PROJE_KOK))

from db.hasta_servis import hastalari_listele
from db.randevu_servis import (
    aylik_randevu_istatistigi,
    doktor_hastayla_randevusu_var_mi,
    doktor_randevularini_listele,
    doktor_randevulu_hasta_anahtarlari,
    haftalik_randevu_istatistigi,
    ust_bar_sayaclari,
)
from db.tedavi_servis import (
    tedavi_ekle,
    tedavi_guncelle,
    tedavi_sil,
    tedavileri_listele,
)
from theme.stil import font_yukle, stil_uygula
from views.grafik_widget import HaftalikRandevuGrafik

UI_YOLU = PROJE_KOK / "ui" / "doktor.ui"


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


def randevu_saat_aralikta_mi(qtime: QTime) -> bool:
    sabah = QTime(9, 0) <= qtime <= QTime(12, 0)
    ogleden_sonra = QTime(13, 0) <= qtime <= QTime(17, 0)
    return sabah or ogleden_sonra


def randevu_zaman_alanlarini_hazirla(
    pencere: QMainWindow,
    tarih_adi: str = "dateRandevu",
    saat_adi: str = "timeRandevu",
) -> None:
    bugun = QDate.currentDate()
    date_edit = pencere.findChild(QDateEdit, tarih_adi)
    if date_edit is not None:
        date_edit.setDisplayFormat("dd.MM.yyyy")
        date_edit.setCalendarPopup(True)
        date_edit.setMinimumDate(bugun)
        if date_edit.date() < bugun:
            date_edit.setDate(bugun)

    time_edit = pencere.findChild(QTimeEdit, saat_adi)
    if time_edit is not None:
        time_edit.setDisplayFormat("HH:mm")
        if not randevu_saat_aralikta_mi(time_edit.time()):
            time_edit.setTime(QTime(9, 0))


def doktor_unvanli_ad(ad_soyad: str | None) -> str:
    ad = (ad_soyad or "").strip()
    if ad and not ad.casefold().startswith("dr."):
        return f"Dr. {ad}"
    return ad


class DoktorPenceresi(QMainWindow):
    def __init__(
        self,
        aile_adi: str | None = None,
        aktif_kullanici: dict | None = None,
    ):
        super().__init__()
        self.aile_adi = aile_adi
        self.aktif_kullanici = aktif_kullanici
        self.login_penceresi = None
        self.secili_tedavi_id: str | None = None

        if UI_YOLU.exists():
            uic.loadUi(str(UI_YOLU), self)

        self.setWindowTitle("Sanitas Klinik - Doktor Paneli")
        stil_uygula(self, aile_adi)
        self.grafik_kur()

        self.tablolari_yapilandir()
        randevu_zaman_alanlarini_hazirla(self)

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
            self.grafik_randevu.mod_degisti.connect(lambda _mod: self.grafik_yenile())
            layout.addWidget(self.grafik_randevu)

    def grafik_yenile(self, randevular: list[dict] | None = None) -> None:
        if not hasattr(self, "grafik_randevu"):
            return
        aktif = self.aktif_kullanici or {}
        doktor_id = aktif.get("_id")
        doktor_ad = aktif.get("ad_soyad")

        kayitlar = (
            randevular
            if randevular is not None
            else (
                doktor_randevularini_listele(doktor_id, doktor_ad)
                if (doktor_id or doktor_ad)
                else []
            )
        )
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
            if mod == "aylik":
                veriler = aylik_randevu_istatistigi(
                    6,
                    doktor_id=doktor_id,
                    doktor_ad=doktor_ad,
                )
            else:
                veriler = haftalik_randevu_istatistigi(
                    6,
                    doktor_id=doktor_id,
                    doktor_ad=doktor_ad,
                )
            etiket = doktor_unvanli_ad(doktor_ad) or "Doktor"
            self.grafik_randevu.guncelle(
                veriler,
                mod=mod,
                alt_baslik=etiket,
                durum_dagilimi=dagilim,
            )
        except Exception as exc:
            print("DOKTOR GRAFIK HATASI:", exc)

    def randevulu_hastalari_filtrele(
        self,
        hastalar: list[dict],
        randevular: list[dict],
    ) -> list[dict]:
        aktif = self.aktif_kullanici or {}
        hasta_idler, hasta_adlari = doktor_randevulu_hasta_anahtarlari(
            doktor_id=aktif.get("_id"),
            doktor_ad=aktif.get("ad_soyad"),
        )

        for r in randevular:
            if r.get("durum") == "iptal":
                continue
            hid = str(r.get("hasta_id") or "").strip()
            had = str(r.get("hasta_ad") or "").strip().casefold()
            if hid:
                hasta_idler.add(hid)
            if had:
                hasta_adlari.add(had)

        filtreli: list[dict] = []
        for h in hastalar:
            hid = str(h.get("_id") or "").strip()
            had = str(h.get("ad_soyad") or "").strip().casefold()
            if (hid and hid in hasta_idler) or (had and had in hasta_adlari):
                filtreli.append(h)
        return filtreli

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

    def tablolari_yapilandir(self) -> None:
        for tbl in self.findChildren(QTableWidget):
            tbl.setWordWrap(False)
            tbl.setTextElideMode(Qt.ElideRight)

            h_header = tbl.horizontalHeader()
            h_header.setHighlightSections(False)
            h_header.setStretchLastSection(False)
            h_header.setSectionResizeMode(QHeaderView.Stretch)

            v_header = tbl.verticalHeader()
            v_header.setVisible(False)
            v_header.setSectionResizeMode(QHeaderView.Fixed)
            v_header.setDefaultSectionSize(36)

    def sayfa_ac(self, sayfa_adi: str, aktif_buton: QPushButton | None) -> None:
        stack = self.findChild(QStackedWidget, "stackedIcerik")
        hedef = self.findChild(QWidget, sayfa_adi)
        if stack is None or hedef is None:
            return

        stack.setCurrentWidget(hedef)

        for btn_adi in ("btnAnasayfa", "btnHastalar", "btnRandevular", "btnTedaviRecete"):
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
            ("btnTedaviRecete", "pageTedaviRecete"),
        )
        ilk_btn = None
        for btn_adi, sayfa_adi in eslesmeler:
            btn = self.findChild(QPushButton, btn_adi)
            if btn is None:
                continue
            if ilk_btn is None:
                ilk_btn = btn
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

        self.sayfa_ac("pageGrafik", ilk_btn)

    def crud_baglantilarini_kur(self) -> None:
        lbl_personel = self.findChild(QLabel, "lblPersonel")
        if lbl_personel is not None:
            ad = doktor_unvanli_ad((self.aktif_kullanici or {}).get("ad_soyad"))
            lbl_personel.setText(f"Personel : {ad}" if ad else "Personel Doktor")

        tbl_tedavi = self.findChild(QTableWidget, "tblTedaviler")
        if tbl_tedavi is not None:
            try:
                tbl_tedavi.itemSelectionChanged.disconnect()
            except TypeError:
                pass
            tbl_tedavi.itemSelectionChanged.connect(self.tedavi_secildi)

        baglantilar = (
            ("btnTedaviEkle", self.tedavi_ekle_olayi),
            ("btnTedaviTemizle", self.formu_temizle),
            ("btnTedaviSil", self.tedavi_sil_olayi),
            ("btnTedaviGuncelle", self.tedavi_guncelle_olayi),
        )
        for btn_adi, slot in baglantilar:
            buton_bagla(self.findChild(QPushButton, btn_adi), slot)

    def formu_temizle(self) -> None:
        self.secili_tedavi_id = None
        for ad in ("txtIlac", "txtTani"):
            w = self.findChild(QLineEdit, ad)
            if w is not None:
                w.clear()
        not_kutusu = self.findChild(QTextEdit, "txtMuayeneNotu")
        if not_kutusu is not None:
            not_kutusu.clear()
        cmb = self.findChild(QComboBox, "cmbHastalar")
        if cmb is not None and cmb.count() > 0:
            cmb.setCurrentIndex(0)

    def tedavi_secildi(self) -> None:
        tbl = self.findChild(QTableWidget, "tblTedaviler")
        if tbl is None or not tbl.selectedItems():
            return
        row = tbl.currentRow()
        item0 = tbl.item(row, 0)
        if item0 is None:
            return
        veri = item0.data(Qt.UserRole) or {}
        self.secili_tedavi_id = veri.get("_id")

        cmb = self.findChild(QComboBox, "cmbHastalar")
        if cmb is not None:
            hasta_id = veri.get("hasta_id")
            for i in range(cmb.count()):
                h = cmb.itemData(i) or {}
                if h.get("_id") == hasta_id:
                    cmb.setCurrentIndex(i)
                    break

        for widget_adi, anahtar in (("txtIlac", "ilac"), ("txtTani", "tani")):
            txt = self.findChild(QLineEdit, widget_adi)
            if txt is not None:
                txt.setText(veri.get(anahtar, ""))

        txt_not = self.findChild(QTextEdit, "txtMuayeneNotu")
        if txt_not is not None:
            txt_not.setPlainText(veri.get("muayene_notu", ""))

    def tedavi_ekle_olayi(self) -> None:
        cmb = self.findChild(QComboBox, "cmbHastalar")
        txt_ilac = self.findChild(QLineEdit, "txtIlac")
        txt_tani = self.findChild(QLineEdit, "txtTani")
        txt_not = self.findChild(QTextEdit, "txtMuayeneNotu")

        hasta = cmb.currentData() if cmb is not None else None
        ilac = txt_ilac.text().strip() if txt_ilac is not None else ""
        tani = txt_tani.text().strip() if txt_tani is not None else ""
        notlar = txt_not.toPlainText().strip() if txt_not is not None else ""

        if not hasta or not ilac or not tani:
            QMessageBox.warning(self, "Eksik Bilgi", "Hasta, ilaç ve tanı zorunludur.")
            return

        aktif = self.aktif_kullanici or {}
        hasta_id = str(hasta.get("_id") or "")
        hasta_ad = str(hasta.get("ad_soyad") or "")

        if not doktor_hastayla_randevusu_var_mi(
            doktor_id=aktif.get("_id"),
            doktor_ad=aktif.get("ad_soyad"),
            hasta_id=hasta_id,
            hasta_ad=hasta_ad,
        ):
            QMessageBox.warning(
                self,
                "Randevu Kaydı Yok",
                "Yalnızca daha önce randevusu bulunan hastalara reçete/tedavi yazabilirsiniz.",
            )
            return

        try:
            tedavi_ekle(
                hasta_id=hasta_id,
                hasta_ad=hasta_ad,
                doktor_id=aktif.get("_id", ""),
                doktor_ad=aktif.get("ad_soyad", ""),
                ilac=ilac,
                tani=tani,
                muayene_notu=notlar,
            )
            self.formu_temizle()
            self.verileri_yenile()
        except Exception as exc:
            QMessageBox.critical(self, "Hata", f"Tedavi eklenemedi:\n{exc}")

    def tedavi_guncelle_olayi(self) -> None:
        if not self.secili_tedavi_id:
            QMessageBox.warning(self, "Seçim Yok", "Lütfen güncellenecek tedaviyi seçin.")
            return

        cmb = self.findChild(QComboBox, "cmbHastalar")
        txt_ilac = self.findChild(QLineEdit, "txtIlac")
        txt_tani = self.findChild(QLineEdit, "txtTani")
        txt_not = self.findChild(QTextEdit, "txtMuayeneNotu")
        hasta = cmb.currentData() if cmb is not None else None

        aktif = self.aktif_kullanici or {}
        if hasta:
            hasta_id = str(hasta.get("_id") or "")
            hasta_ad = str(hasta.get("ad_soyad") or "")
            if not doktor_hastayla_randevusu_var_mi(
                doktor_id=aktif.get("_id"),
                doktor_ad=aktif.get("ad_soyad"),
                hasta_id=hasta_id,
                hasta_ad=hasta_ad,
            ):
                QMessageBox.warning(
                    self,
                    "Randevu Kaydı Yok",
                    "Yalnızca randevusu bulunan hastalar için tedavi kaydı güncelleyebilirsiniz.",
                )
                return

        alanlar = {
            "ilac": txt_ilac.text().strip() if txt_ilac is not None else "",
            "tani": txt_tani.text().strip() if txt_tani is not None else "",
            "muayene_notu": txt_not.toPlainText().strip() if txt_not is not None else "",
        }
        if hasta:
            alanlar["hasta_id"] = hasta.get("_id", "")
            alanlar["hasta_ad"] = hasta.get("ad_soyad", "")

        try:
            tedavi_guncelle(self.secili_tedavi_id, alanlar)
            self.verileri_yenile()
        except Exception as exc:
            QMessageBox.critical(self, "Hata", f"Tedavi güncellenemedi:\n{exc}")

    def tedavi_sil_olayi(self) -> None:
        if not self.secili_tedavi_id:
            QMessageBox.warning(self, "Seçim Yok", "Lütfen silinecek tedaviyi seçin.")
            return
        try:
            tedavi_sil(self.secili_tedavi_id)
            self.formu_temizle()
            self.verileri_yenile()
        except Exception as exc:
            QMessageBox.critical(self, "Hata", f"Tedavi silinemedi:\n{exc}")

    def tablo_doldur(
        self,
        tablo_adi: str,
        kayitlar: list[dict],
        sutun_alanlari: tuple[str, ...],
        veri_ekle: bool = False,
    ) -> None:
        tbl = self.findChild(QTableWidget, tablo_adi)
        if tbl is None:
            return
        tbl.blockSignals(True)
        tbl.setRowCount(len(kayitlar))
        for satir, kayit in enumerate(kayitlar):
            for sutun, anahtar in enumerate(sutun_alanlari):
                item = QTableWidgetItem(str(kayit.get(anahtar, "")))
                if veri_ekle and sutun == 0:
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
            pass

        hastalar = hastalari_listele()
        self.tablo_doldur(
            "tblHastalar", hastalar, ("ad_soyad", "tc_no", "telefon")
        )

        aktif = self.aktif_kullanici or {}
        doktor_id = aktif.get("_id")
        doktor_ad = aktif.get("ad_soyad")
        randevular = (
            doktor_randevularini_listele(doktor_id, doktor_ad)
            if (doktor_id or doktor_ad)
            else []
        )

        randevulu_hastalar = self.randevulu_hastalari_filtrele(hastalar, randevular)
        self.combo_doldur(
            "cmbHastalar",
            randevulu_hastalar,
            lambda h: f"{h.get('ad_soyad', '')} ({h.get('tc_no', '')})",
        )

        self.tablo_doldur(
            "tblRandevular", randevular, ("hasta_ad", "tarih", "saat")
        )

        tedaviler = tedavileri_listele(doktor_id or None)
        self.tablo_doldur(
            "tblTedaviler",
            tedaviler,
            ("hasta_ad", "ilac", "tani"),
            veri_ekle=True,
        )
        self.grafik_yenile(randevular)


def main():
    app = QApplication([])
    aile_adi = font_yukle(app, punto=8)
    pencere = DoktorPenceresi(aile_adi)
    pencere.show()
    app.exec_()


if __name__ == "__main__":
    main()