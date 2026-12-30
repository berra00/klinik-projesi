from pathlib import Path
from PyQt5.QtCore import QDate, QPointF, Qt, QTime
from PyQt5.QtGui import QColor, QFont, QFontDatabase, QIcon, QPainter, QPen, QPixmap
from PyQt5.QtWidgets import (
    QAbstractItemView,
    QApplication,
    QComboBox,
    QDateEdit,
    QFrame,
    QHBoxLayout,
    QHeaderView,
    QLabel,
    QLineEdit,
    QProxyStyle,
    QPushButton,
    QStackedWidget,
    QStyle,
    QTableWidget,
    QTextEdit,
    QTimeEdit,
    QWidget,
)

THEME_DIR = Path(__file__).resolve().parent
PROJE_KOK = THEME_DIR.parent

RENKLER = {
    "bg": "rgb(248, 246, 247)",
    "icerik": "#fcfbfc",
    "kart": "#fcfbfc",
    "buton": "#3d5263",
    "buton_yazi": "#e4eaef",
    "buton_hover": "#4c657a",
    "buton_pressed": "#2d3e4b",
    "kenar": "#8a99a6",
    "kenar_koyu": "#6f8293",
    "rozet_kenar": "#b8c4ce",
    "rozet_hover_bg": "#f1f4f7",
    "tablo_hover_bg": "#eef3f6",
    "tablo_secili_bg": "#dce7ee",
    "tablo_secili_yazi": "#1f2d3a",
    "metin": "#1f2933",
    "stacked_buton": "#567187",
    "stacked_buton_yazi": "#e4eaef",
    "stacked_buton_hover": "#7294B0",
    "stacked_buton_pressed": "#235457",
    "aktif_buton": "#243340",
    "aktif_buton_kenar": "#1b2731",
}


class OkProxyStyle(QProxyStyle):
    def drawPrimitive(self, element, option, painter, widget=None):
        super().drawPrimitive(element, option, painter, widget)
        if element in (
            QStyle.PE_IndicatorArrowDown,
            QStyle.PE_IndicatorArrowUp,
        ):
            painter.save()
            painter.setRenderHint(QPainter.Antialiasing, True)
            pen = QPen(QColor(RENKLER["buton"]), 1.7, Qt.SolidLine, Qt.RoundCap, Qt.RoundJoin)
            painter.setPen(pen)
            r = option.rect
            cx = r.center().x()
            cy = r.center().y()
            if element == QStyle.PE_IndicatorArrowDown:
                painter.drawLine(QPointF(cx - 3.2, cy - 1.5), QPointF(cx, cy + 2.0))
                painter.drawLine(QPointF(cx, cy + 2.0), QPointF(cx + 3.2, cy - 1.5))
            else:
                painter.drawLine(QPointF(cx - 3.2, cy + 1.5), QPointF(cx, cy - 2.0))
                painter.drawLine(QPointF(cx, cy - 2.0), QPointF(cx + 3.2, cy + 1.5))
            painter.restore()


def ok_dosyalarini_hazirla() -> tuple[str, str]:
    onbellek = THEME_DIR / ".cache"
    onbellek.mkdir(parents=True, exist_ok=True)

    asagi_yol = onbellek / "arrow_down.png"
    yukari_yol = onbellek / "arrow_up.png"

    def ok_ciz(yon: str, hedef: Path) -> None:
        pm = QPixmap(12, 12)
        pm.fill(Qt.transparent)
        p = QPainter(pm)
        p.setRenderHint(QPainter.Antialiasing, True)
        p.setPen(
            QPen(
                QColor(RENKLER["buton"]),
                1.8,
                Qt.SolidLine,
                Qt.RoundCap,
                Qt.RoundJoin,
            )
        )
        if yon == "asagi":
            p.drawLine(QPointF(2.5, 4.2), QPointF(6.0, 8.0))
            p.drawLine(QPointF(6.0, 8.0), QPointF(9.5, 4.2))
        else:
            p.drawLine(QPointF(2.5, 7.8), QPointF(6.0, 4.0))
            p.drawLine(QPointF(6.0, 4.0), QPointF(9.5, 7.8))
        p.end()
        pm.save(str(hedef), "PNG")

    ok_ciz("asagi", asagi_yol)
    ok_ciz("yukari", yukari_yol)

    return asagi_yol.as_posix(), yukari_yol.as_posix()


def ok_ikonu_olustur(yon: str, renk_hex: str = "#3d5263", boyut: int = 12) -> QIcon:
    pm = QPixmap(boyut, boyut)
    pm.fill(Qt.transparent)
    p = QPainter(pm)
    p.setRenderHint(QPainter.Antialiasing, True)
    pen = QPen(QColor(renk_hex), 1.6, Qt.SolidLine, Qt.RoundCap, Qt.RoundJoin)
    p.setPen(pen)
    mid = boyut / 2.0
    if yon == "asagi":
        p.drawLine(QPointF(mid - 3.2, mid - 1.5), QPointF(mid, mid + 2.0))
        p.drawLine(QPointF(mid, mid + 2.0), QPointF(mid + 3.2, mid - 1.5))
    elif yon == "yukari":
        p.drawLine(QPointF(mid - 3.2, mid + 1.5), QPointF(mid, mid - 2.0))
        p.drawLine(QPointF(mid, mid - 2.0), QPointF(mid + 3.2, mid + 1.5))
    p.end()
    return QIcon(pm)


def font_yukle(app: QApplication, punto: int = 8):
    adaylar = [
        THEME_DIR / "fonts" / "Outfit-Light.ttf",
        THEME_DIR / "fonts" / "static" / "Outfit-Light.ttf",
        THEME_DIR / "fonts" / "Outfit-Regular.ttf",
        THEME_DIR / "fonts" / "static" / "Outfit-Regular.ttf",
        PROJE_KOK / "assets" / "fonts" / "Outfit-Regular.ttf",
    ]
    for yol in adaylar:
        if yol.exists():
            font_id = QFontDatabase.addApplicationFont(str(yol))
            if font_id != -1:
                aileler = QFontDatabase.applicationFontFamilies(font_id)
                if aileler:
                    aile_adi = aileler[0]
                    app.setFont(QFont(aile_adi, punto))
                    return aile_adi
    return None


def font_uygula(pencere, aile_adi: str | None, punto: int = 8):
    font = QApplication.font()
    if aile_adi:
        font.setFamily(aile_adi)
    font.setPointSize(punto)
    pencere.setFont(font)
    for widget in pencere.findChildren(QWidget):
        widget.setFont(font)


def buton_stili_zorla(pencere, qss_buton: str) -> None:
    font = pencere.font()
    aile = font.family()
    font_kurali = f'font-family: "{aile}";' if aile else ""

    qss_stacked_buton = f"""
        QPushButton {{
            background-color: {RENKLER["stacked_buton"]};
            color: {RENKLER["stacked_buton_yazi"]};
            border: 1px solid {RENKLER["stacked_buton"]};
            border-radius: 8px;
            font-size: 8pt;
            font-weight: bold;
            padding: 5px 10px;
            {font_kurali}
        }}
        QPushButton:hover {{
            background-color: {RENKLER["stacked_buton_hover"]};
            border-color: {RENKLER["stacked_buton_hover"]};
        }}
        QPushButton:pressed {{
            background-color: {RENKLER["stacked_buton_pressed"]};
            border-color: {RENKLER["stacked_buton_pressed"]};
        }}
        QPushButton:disabled {{
            background-color: #8c98a3;
            color: #eef2f5;
        }}
    """

    stack = pencere.findChild(QStackedWidget, "stackedIcerik")
    stack_butonlar = set(stack.findChildren(QPushButton)) if stack is not None else set()

    for btn in pencere.findChildren(QPushButton):
        btn.setStyleSheet(qss_stacked_buton if btn in stack_butonlar else qss_buton)
        btn.setFlat(False)
        if btn.minimumHeight() > 34 or btn.minimumHeight() == 0:
            btn.setMinimumHeight(24)


def input_qss_olustur(font_kurali: str) -> str:
    arrow_down, arrow_up = ok_dosyalarini_hazirla()
    return f"""
        QLineEdit, QTextEdit {{
            background-color: #ffffff;
            color: {RENKLER["metin"]};
            border: 1px solid {RENKLER["kenar"]};
            border-radius: 7px;
            padding: 3px 7px;
            font-size: 8pt;
            {font_kurali}
        }}
        QLineEdit:hover, QTextEdit:hover {{
            border-color: {RENKLER["kenar_koyu"]};
        }}
        QComboBox {{
            background-color: #ffffff;
            color: {RENKLER["metin"]};
            border: 1px solid {RENKLER["kenar"]};
            border-radius: 7px;
            padding: 2px 24px 2px 8px;
            min-height: 22px;
            font-size: 8pt;
            {font_kurali}
        }}
        QComboBox:hover {{
            border-color: {RENKLER["kenar_koyu"]};
        }}
        QComboBox::drop-down {{
            subcontrol-origin: border;
            subcontrol-position: top right;
            width: 20px;
            border: none;
            border-left: 1px solid #dce2e7;
            border-top-right-radius: 6px;
            border-bottom-right-radius: 6px;
            background-color: transparent;
        }}
        QComboBox::down-arrow {{
            image: url("{arrow_down}");
            width: 10px;
            height: 10px;
        }}
        QComboBox QAbstractItemView {{
            background-color: #ffffff;
            color: {RENKLER["metin"]};
            border: 1px solid {RENKLER["kenar"]};
            border-radius: 7px;
            selection-background-color: {RENKLER["buton"]};
            selection-color: {RENKLER["buton_yazi"]};
        }}
        QDateEdit, QTimeEdit {{
            background-color: #ffffff;
            color: {RENKLER["metin"]};
            border: 1px solid {RENKLER["kenar"]};
            border-radius: 7px;
            padding: 2px 22px 2px 8px;
            min-height: 22px;
            font-size: 8pt;
            {font_kurali}
        }}
        QDateEdit:hover, QTimeEdit:hover {{
            border-color: {RENKLER["kenar_koyu"]};
        }}
        QDateEdit QLineEdit, QTimeEdit QLineEdit {{
            background-color: transparent;
            border: none;
            border-radius: 0px;
            padding: 0px;
            margin: 0px;
        }}
        QDateEdit::drop-down {{
            subcontrol-origin: border;
            subcontrol-position: top right;
            width: 20px;
            border: none;
            border-left: 1px solid #dce2e7;
            border-top-right-radius: 6px;
            border-bottom-right-radius: 6px;
            background-color: transparent;
        }}
        QDateEdit::down-arrow {{
            image: url("{arrow_down}");
            width: 10px;
            height: 10px;
        }}
        QTimeEdit::up-button, QTimeEdit::down-button {{
            subcontrol-origin: border;
            width: 18px;
            border: none;
            border-left: 1px solid #dce2e7;
            background-color: transparent;
        }}
        QTimeEdit::up-button {{
            subcontrol-position: top right;
            border-top-right-radius: 6px;
            border-bottom: 1px solid #e6ebf0;
        }}
        QTimeEdit::down-button {{
            subcontrol-position: bottom right;
            border-bottom-right-radius: 6px;
        }}
        QTimeEdit::up-arrow {{
            image: url("{arrow_up}");
            width: 9px;
            height: 9px;
        }}
        QTimeEdit::down-arrow {{
            image: url("{arrow_down}");
            width: 9px;
            height: 9px;
        }}
        QComboBox::drop-down:hover,
        QDateEdit::drop-down:hover,
        QTimeEdit::up-button:hover,
        QTimeEdit::down-button:hover {{
            background-color: {RENKLER["tablo_hover_bg"]};
        }}
    """


def input_stillerini_zorla(pencere, qss_input: str) -> None:
    ikon_asagi = ok_ikonu_olustur("asagi", RENKLER["buton"], boyut=12)
    ikon_yukari = ok_ikonu_olustur("yukari", RENKLER["buton"], boyut=12)

    for w in pencere.findChildren((QLineEdit, QComboBox, QDateEdit, QTimeEdit, QTextEdit)):
        w.setAttribute(Qt.WA_StyledBackground, True)
        w.setStyleSheet(qss_input)

        if isinstance(w, QComboBox):
            w.setIconSize(ikon_asagi.pixmap(12, 12).size())
        elif isinstance(w, (QDateEdit, QTimeEdit)):
            le = w.lineEdit()
            if le is not None:
                le.setStyleSheet(
                    "background: transparent; border: none; padding: 0px; margin: 0px;"
                )


def rozet_kutusu_olustur(parent: QWidget, widgetler: list[QWidget], qss_kutu: str) -> QFrame:
    kutu = QFrame(parent)
    kutu.setObjectName("rozetKutu")
    kutu.setAttribute(Qt.WA_StyledBackground, True)
    kutu.setStyleSheet(qss_kutu)

    lay = QHBoxLayout(kutu)
    lay.setContentsMargins(10, 3, 10, 3)
    lay.setSpacing(6)

    for w in widgetler:
        w.setParent(kutu)
        w.setAttribute(Qt.WA_StyledBackground, True)
        w.setStyleSheet(
            f"background-color: transparent; border: none; padding: 0px; color: {RENKLER['metin']};"
        )
        lay.addWidget(w)

    return kutu


def rozet_gruplarini_birlestir(pencere, font_kurali: str) -> None:
    if getattr(pencere, "rozet_gruplari_birlesti", False):
        return

    qss_kutu = f"""
        QFrame#rozetKutu {{
            background-color: {RENKLER["icerik"]};
            border: 1px solid {RENKLER["rozet_kenar"]};
            border-radius: 12px;
            font-size: 8pt;
            {font_kurali}
        }}
        QFrame#rozetKutu:hover {{
            background-color: {RENKLER["rozet_hover_bg"]};
            border-color: {RENKLER["kenar_koyu"]};
        }}
    """

    anahtar_gruplar = (
        ("klinik otomasyon sistemi", "personel"),
        ("randevular",),
        ("aktif hasta",),
        ("doktorlar",),
    )

    for layout in pencere.findChildren(QHBoxLayout):
        parent = layout.parentWidget()
        if parent is None:
            continue

        ogeler = []
        for i in range(layout.count()):
            item = layout.itemAt(i)
            if item is not None and isinstance(item.widget(), QLabel):
                ogeler.append((i, item.widget()))

        if not ogeler:
            continue

        birlesik_metin = " ".join((w.text() or "").strip().lower() for _, w in ogeler)
        if not any(k in birlesik_metin for grup in anahtar_gruplar for k in grup):
            continue

        kullanilan = set()
        degisimler = []

        for pos, (idx, lbl) in enumerate(ogeler):
            if idx in kullanilan:
                continue
            txt = (lbl.text() or "").strip().lower()

            if txt.startswith("klinik otomasyon sistemi"):
                grup = [lbl]
                kullanilan.add(idx)
                if pos + 1 < len(ogeler):
                    n_idx, n_lbl = ogeler[pos + 1]
                    n_txt = (n_lbl.text() or "").strip().lower()
                    if "personel" in n_txt or "sekreter" in n_txt:
                        grup.append(n_lbl)
                        kullanilan.add(n_idx)
                degisimler.append((idx, grup))
                continue

            if any(txt.startswith(k) for k in ("randevular", "aktif hasta", "doktorlar")):
                grup = [lbl]
                kullanilan.add(idx)
                if pos + 1 < len(ogeler):
                    n_idx, n_lbl = ogeler[pos + 1]
                    n_txt = (n_lbl.text() or "").strip()
                    if n_txt.isdigit() or len(n_txt) <= 4:
                        grup.append(n_lbl)
                        kullanilan.add(n_idx)
                degisimler.append((idx, grup))

        if not degisimler:
            continue

        for _, grup in reversed(degisimler):
            ilk_idx = None
            for w in grup:
                idx = layout.indexOf(w)
                if idx != -1:
                    if ilk_idx is None or idx < ilk_idx:
                        ilk_idx = idx
                    layout.removeWidget(w)
            if ilk_idx is not None:
                kutu = rozet_kutusu_olustur(parent, grup, qss_kutu)
                layout.insertWidget(ilk_idx, kutu)

    pencere.rozet_gruplari_birlesti = True


def tablo_stili_zorla(pencere, font_kurali: str) -> None:
    qss_tablo = f"""
        QTableWidget {{
            background-color: #ffffff;
            color: {RENKLER["metin"]};
            border: 1px solid {RENKLER["kenar"]};
            border-radius: 12px;
            gridline-color: #e2e5e8;
            selection-background-color: {RENKLER["tablo_secili_bg"]};
            selection-color: {RENKLER["tablo_secili_yazi"]};
            outline: none;
            font-size: 8pt;
            {font_kurali}
        }}
        QTableWidget:hover {{
            border: 1px solid {RENKLER["kenar_koyu"]};
        }}
        QTableWidget::item {{
            padding: 4px 8px;
            outline: none;
        }}
        QTableWidget::item:hover {{
            background-color: {RENKLER["tablo_hover_bg"]};
        }}
        QTableWidget::item:selected {{
            background-color: {RENKLER["tablo_secili_bg"]};
            color: {RENKLER["tablo_secili_yazi"]};
            outline: none;
        }}
        QTableWidget::item:focus {{
            outline: none;
        }}
        QHeaderView::section {{
            background-color: {RENKLER["kart"]};
            color: {RENKLER["metin"]};
            padding: 5px;
            border: none;
            border-bottom: 1px solid {RENKLER["kenar"]};
            font-size: 8pt;
        }}
        QHeaderView::section:hover {{
            background-color: {RENKLER["tablo_hover_bg"]};
            border-bottom: 1px solid {RENKLER["kenar_koyu"]};
        }}
    """
    for tablo in pencere.findChildren(QTableWidget):
        tablo.setFrameShape(QFrame.NoFrame)
        tablo.setFrameShadow(QFrame.Plain)
        tablo.setWordWrap(False)
        tablo.setTextElideMode(Qt.ElideRight)
        tablo.setSelectionBehavior(QAbstractItemView.SelectRows)
        tablo.setSelectionMode(QAbstractItemView.SingleSelection)
        tablo.setFocusPolicy(Qt.NoFocus)

        h_header = tablo.horizontalHeader()
        h_header.setHighlightSections(False)
        h_header.setStretchLastSection(False)
        h_header.setSectionResizeMode(QHeaderView.Stretch)

        v_header = tablo.verticalHeader()
        v_header.setVisible(False)
        v_header.setSectionResizeMode(QHeaderView.Fixed)
        v_header.setDefaultSectionSize(36)

        tablo.setStyleSheet(qss_tablo)


def aktif_menu_butonu_ayarla(pencere, aktif_btn: QPushButton | None, butonlar: list[QPushButton]) -> None:
    for btn in butonlar:
        aktif = btn is aktif_btn
        btn.setProperty("aktif", aktif)
        btn.setChecked(aktif)
        st = btn.style()
        st.unpolish(btn)
        st.polish(btn)
        btn.update()


def icerik_kutularini_hazirla(pencere) -> None:
    for stack in pencere.findChildren(QStackedWidget):
        stack.setAttribute(Qt.WA_StyledBackground, True)
        stack.setFrameShape(QFrame.NoFrame)
        stack.setFrameShadow(QFrame.Plain)
        for i in range(stack.count()):
            sayfa = stack.widget(i)
            if sayfa is not None:
                sayfa.setAttribute(Qt.WA_StyledBackground, True)

    for frame in pencere.findChildren(QFrame):
        if frame.objectName() in ("frame_login", "frameKart", "frameIcerik"):
            frame.setAttribute(Qt.WA_StyledBackground, True)
            frame.setFrameShape(QFrame.NoFrame)
            frame.setFrameShadow(QFrame.Plain)


def randevu_saat_aralikta_mi(qtime: QTime) -> bool:
    sabah = QTime(9, 0) <= qtime <= QTime(12, 0)
    ogleden_sonra = QTime(13, 0) <= qtime <= QTime(17, 0)
    return sabah or ogleden_sonra


def randevu_zaman_alanlarini_hazirla(pencere, tarih_adi: str = "dateRandevu", saat_adi: str = "timeRandevu") -> None:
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


def stil_uygula(pencere, aile_adi: str | None = None):
    font_uygula(pencere, aile_adi, punto=8)
    icerik_kutularini_hazirla(pencere)
    font_kurali = f'font-family: "{aile_adi}";' if aile_adi else ""
    rozet_gruplarini_birlestir(pencere, font_kurali)

    qss_input = input_qss_olustur(font_kurali)

    qss_buton = f"""
        QPushButton {{
            background-color: {RENKLER["buton"]};
            color: {RENKLER["buton_yazi"]};
            border: 1px solid {RENKLER["buton"]};
            border-radius: 8px;
            font-size: 8pt;
            padding: 5px 10px;
            {font_kurali}
        }}
        QPushButton[aktif="true"] {{
        background-color: {RENKLER["aktif_buton"]};
        border-color: {RENKLER["aktif_buton_kenar"]};
        color: #ffffff;
        }}
        QPushButton:hover {{
            background-color: {RENKLER["buton_hover"]};
            border-color: {RENKLER["buton_hover"]};
        }}
        QPushButton:pressed {{
            background-color: {RENKLER["buton_pressed"]};
            border-color: {RENKLER["buton_pressed"]};
        }}
        QPushButton:disabled {{
            background-color: #8c98a3;
            color: #eef2f5;
        }}
    """

    pencere.setStyleSheet(f"""
        QMainWindow, QWidget {{
            background-color: {RENKLER["bg"]};
            color: {RENKLER["metin"]};
            font-size: 8pt;
            {font_kurali}
        }}
        QFrame#frame_login {{
            background-color: {RENKLER["icerik"]};
            border: 1px solid {RENKLER["kenar"]};
            border-radius: 14px;
            padding: 14px;
        }}
        QFrame#frame_login QLabel,
        QFrame#frame_login QFrame,
        QFrame#frame_login QWidget {{
            background-color: transparent;
        }}
        QFrame#frameSolMenu,
        QFrame#frameUstBar {{
            background-color: {RENKLER["bg"]};
            border: none;
        }}
        QStackedWidget {{
            background-color: {RENKLER["icerik"]};
            border: 1px solid {RENKLER["kenar"]};
            border-radius: 12px;
        }}
        QStackedWidget > QWidget {{
            background-color: transparent;
            border: none;
        }}
        QFrame#frameKart,
        QFrame#frameIcerik {{
            background-color: {RENKLER["icerik"]};
            border: 1px solid {RENKLER["kenar"]};
            border-radius: 12px;
        }}
        QStackedWidget QLabel,
        QFrame#frameKart QLabel,
        QFrame#frameIcerik QLabel {{
            background-color: transparent;
        }}
        {qss_input}
        {qss_buton}
    """)
    app = QApplication.instance()
    if app is not None and not getattr(app, "ok_proxy_takili", False):
        app.setStyle(OkProxyStyle(app.style()))
        app.ok_proxy_takili = True

    input_stillerini_zorla(pencere, qss_input)
    buton_stili_zorla(pencere, qss_buton)
    tablo_stili_zorla(pencere, font_kurali)


login_stili_uygula = stil_uygula
panel_stili_uygula = stil_uygula