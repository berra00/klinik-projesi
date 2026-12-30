import numpy as np
from matplotlib.backends.backend_qt5agg import FigureCanvasQTAgg
from matplotlib.figure import Figure
from matplotlib.ticker import MaxNLocator
from PyQt5.QtCore import QRectF, Qt, pyqtSignal
from PyQt5.QtGui import QColor, QFont, QPainter, QPen
from PyQt5.QtWidgets import (
    QComboBox,
    QFrame,
    QGridLayout,
    QHBoxLayout,
    QLabel,
    QVBoxLayout,
    QWidget,
)

DURUM_RENKLERI = {
    "Bekliyor": "#26a69a",
    "Tamamlandı": "#3898ec",
    "İptal": "#e06c65",
    "Kayıtlı": "#4a6b7c",
}


class HalkaKartWidget(QFrame):
    def __init__(self, baslik: str, renk: str, parent=None) -> None:
        super().__init__(parent)
        self.baslik = baslik
        self.renk = QColor(renk)
        self.deger = "0"
        self.setMinimumSize(140, 128)
        self.setStyleSheet("background: transparent; border: none;")

    def deger_ayarla(self, deger: str | int) -> None:
        self.deger = str(deger)
        self.update()

    def paintEvent(self, event) -> None:
        painter = QPainter(self)
        painter.setRenderHint(QPainter.Antialiasing)

        painter.setPen(self.renk)
        f_baslik = QFont()
        f_baslik.setPointSize(9)
        f_baslik.setBold(True)
        painter.setFont(f_baslik)
        painter.drawText(
            QRectF(0, 2, self.width(), 22),
            Qt.AlignCenter,
            self.baslik,
        )

        cap = min(self.width() - 24, self.height() - 36, 86)
        cap = max(cap, 56)
        x = (self.width() - cap) / 2
        y = 28

        pen = QPen(self.renk, 4.2)
        pen.setCapStyle(Qt.RoundCap)
        painter.setPen(pen)
        painter.drawEllipse(QRectF(x, y, cap, cap))

        painter.setPen(QColor("#2c3e4c"))
        f_deger = QFont()
        f_deger.setPointSize(13)
        f_deger.setBold(True)
        painter.setFont(f_deger)
        painter.drawText(
            QRectF(x, y, cap, cap),
            Qt.AlignCenter,
            self.deger,
        )


class HaftalikRandevuGrafik(QWidget):
    mod_degisti = pyqtSignal(str)

    def __init__(self, parent=None, varsayilan_mod: str = "haftalik") -> None:
        super().__init__(parent)
        self.mod_degeri = (
            varsayilan_mod if varsayilan_mod in ("haftalik", "aylik") else "haftalik"
        )
        self.son_veriler: list[dict] = []
        self.son_dagilim: dict[str, int] = {}
        self.son_alt_baslik: str = ""

        ana = QVBoxLayout(self)
        ana.setContentsMargins(6, 6, 6, 6)
        ana.setSpacing(10)

        ust_kart = QFrame()
        ust_kart.setStyleSheet(
            """
            QFrame {
                background-color: #ffffff;
                border: 1px solid #d5e8e6;
                border-radius: 10px;
            }
            """
        )
        ust_layout = QVBoxLayout(ust_kart)
        ust_layout.setContentsMargins(14, 10, 14, 10)
        ust_layout.setSpacing(6)

        ust_baslik_satir = QHBoxLayout()
        sol_baslik = QVBoxLayout()
        lbl_t = QLabel("İşlem Analizi")
        lbl_t.setStyleSheet(
            "font-size: 11pt; font-weight: 700; color: #2c3e4c; border: none;"
        )
        self.lbl_alt = QLabel("Tüm Klinik")
        self.lbl_alt.setStyleSheet(
            "font-size: 8.5pt; color: #7a919e; border: none;"
        )
        sol_baslik.addWidget(lbl_t)
        sol_baslik.addWidget(self.lbl_alt)

        self.cmb_mod = QComboBox()
        self.cmb_mod.addItem("Haftalık", "haftalik")
        self.cmb_mod.addItem("Aylık", "aylik")
        self.cmb_mod.setCurrentIndex(0 if self.mod_degeri == "haftalik" else 1)
        self.cmb_mod.setStyleSheet(
            """
            QComboBox {
                background-color: #f4fbfa;
                border: 1px solid #cbe4e1;
                border-radius: 6px;
                padding: 4px 10px;
                color: #2c3e4c;
            }
            """
        )
        self.cmb_mod.currentIndexChanged.connect(self.mod_secildi)

        ust_baslik_satir.addLayout(sol_baslik)
        ust_baslik_satir.addStretch()
        ust_baslik_satir.addWidget(self.cmb_mod)
        ust_layout.addLayout(ust_baslik_satir)

        kpi_grid = QGridLayout()
        kpi_grid.setSpacing(8)
        self.kart_bekleyen = HalkaKartWidget("Bekleyen Randevu", DURUM_RENKLERI["Bekliyor"])
        self.kart_toplam = HalkaKartWidget("Dönem Randevu", "#4a6b7c")
        self.kart_tamamlanan = HalkaKartWidget("Tamamlanan", DURUM_RENKLERI["Tamamlandı"])
        self.kart_iptal = HalkaKartWidget("İptal / Diğer", DURUM_RENKLERI["İptal"])

        for i, kart in enumerate(
            (
                self.kart_bekleyen,
                self.kart_toplam,
                self.kart_tamamlanan,
                self.kart_iptal,
            )
        ):
            kpi_grid.addWidget(kart, 0, i)
        ust_layout.addLayout(kpi_grid)
        ana.addWidget(ust_kart)

        alt_satir = QHBoxLayout()
        alt_satir.setSpacing(10)

        sol_kart = QFrame()
        sol_kart.setStyleSheet(
            """
            QFrame {
                background-color: #ffffff;
                border: 1px solid #d5e8e6;
                border-radius: 10px;
            }
            """
        )
        sol_layout = QVBoxLayout(sol_kart)
        sol_layout.setContentsMargins(10, 8, 10, 8)
        self.fig_alan = Figure(figsize=(5.6, 2.8), dpi=100)
        self.fig_alan.patch.set_facecolor("#ffffff")
        self.canvas_alan = FigureCanvasQTAgg(self.fig_alan)
        sol_layout.addWidget(self.canvas_alan)

        sag_kart = QFrame()
        sag_kart.setStyleSheet(
            """
            QFrame {
                background-color: #ffffff;
                border: 1px solid #d5e8e6;
                border-radius: 10px;
            }
            """
        )
        sag_layout = QVBoxLayout(sag_kart)
        sag_layout.setContentsMargins(10, 8, 10, 8)
        self.fig_pasta = Figure(figsize=(3.8, 2.8), dpi=100)
        self.fig_pasta.patch.set_facecolor("#ffffff")
        self.canvas_pasta = FigureCanvasQTAgg(self.fig_pasta)
        sag_layout.addWidget(self.canvas_pasta)

        alt_satir.addWidget(sol_kart, stretch=3)
        alt_satir.addWidget(sag_kart, stretch=2)
        ana.addLayout(alt_satir, stretch=1)

        self.guncelle([])

    def mod(self) -> str:
        return self.mod_degeri

    def mod_secildi(self) -> None:
        secilen = self.cmb_mod.currentData()
        if secilen in ("haftalik", "aylik") and secilen != self.mod_degeri:
            self.mod_degeri = secilen
            self.mod_degisti.emit(self.mod_degeri)

    def ozet_kartlari_guncelle(
        self,
        bekleyen: int = 0,
        toplam: int = 0,
        tamamlanan: int = 0,
        iptal: int = 0,
    ) -> None:
        self.kart_bekleyen.deger_ayarla(bekleyen)
        self.kart_toplam.deger_ayarla(toplam)
        self.kart_tamamlanan.deger_ayarla(tamamlanan)
        self.kart_iptal.deger_ayarla(iptal)

    def guncelle(
        self,
        veriler: list[dict] | None,
        mod: str | None = None,
        alt_baslik: str | None = None,
        durum_dagilimi: dict[str, int] | None = None,
    ) -> None:
        if mod in ("haftalik", "aylik"):
            self.mod_degeri = mod
            self.cmb_mod.blockSignals(True)
            self.cmb_mod.setCurrentIndex(0 if mod == "haftalik" else 1)
            self.cmb_mod.blockSignals(False)

        if alt_baslik is not None:
            self.son_alt_baslik = alt_baslik
        if self.son_alt_baslik:
            self.lbl_alt.setText(self.son_alt_baslik)

        kayitlar = veriler or []
        self.son_veriler = kayitlar
        if durum_dagilimi is not None:
            self.son_dagilim = durum_dagilimi

        etiketler = [
            str(v.get("ay") or v.get("hafta") or "")
            if self.mod_degeri == "aylik"
            else str(v.get("hafta") or v.get("ay") or "")
            for v in kayitlar
        ]
        adetler = [int(v.get("adet", 0) or 0) for v in kayitlar]
        if not etiketler:
            etiketler = ["-"]
            adetler = [0]

        self.fig_alan.clear()
        ax = self.fig_alan.add_subplot(111)
        ax.set_facecolor("#ffffff")

        x = np.arange(len(etiketler), dtype=float)
        y = np.array(adetler, dtype=float)
        if len(x) >= 3:
            x_smooth = np.linspace(x.min(), x.max(), 200)
            y_smooth = np.interp(x_smooth, x, y)
        else:
            x_smooth, y_smooth = x, y

        ax.plot(x_smooth, y_smooth, color="#2a9d8f", linewidth=2.2)
        ax.fill_between(x_smooth, y_smooth, color="#c8ede8", alpha=0.55)
        ax.scatter(x, y, color="#1f7a70", s=24, zorder=3)

        ax.set_title(
            "Aylık Randevu Analizi" if self.mod_degeri == "aylik" else "Haftalık Randevu Analizi",
            loc="left",
            fontsize=10,
            fontweight="bold",
            color="#2c3e4c",
            pad=10,
        )
        ax.set_xticks(x)
        ax.set_xticklabels(etiketler, fontsize=8, color="#5a707d")
        ax.yaxis.set_major_locator(MaxNLocator(integer=True))
        ax.set_ylim(0, max(1, int(y.max()) + 1))
        ax.grid(axis="y", linestyle="--", alpha=0.35, color="#c7dedc")
        for spine in ("top", "right"):
            ax.spines[spine].set_visible(False)

        self.fig_alan.subplots_adjust(left=0.12, right=0.97, top=0.84, bottom=0.20)
        self.canvas_alan.draw_idle()

        self.fig_pasta.clear()
        ax_p = self.fig_pasta.add_subplot(111)
        ax_p.set_facecolor("#ffffff")

        dagilim = {
            k: int(v)
            for k, v in (self.son_dagilim or {}).items()
            if int(v or 0) > 0
        }
        if not dagilim:
            toplam_adet = sum(adetler)
            dagilim = {"Kayıtlı": toplam_adet if toplam_adet > 0 else 1}

        etiket_p = list(dagilim.keys())
        deger_p = list(dagilim.values())
        yedek_renkler = ["#26a69a", "#4a6b7c", "#3898ec", "#e06c65", "#76a5af"]
        renkler = [
            DURUM_RENKLERI.get(k, yedek_renkler[i % len(yedek_renkler)])
            for i, k in enumerate(etiket_p)
        ]

        wedges, _ = ax_p.pie(
            deger_p,
            colors=renkler,
            startangle=90,
            center=(0.45, 0.5),
            radius=0.92,
            wedgeprops=dict(width=0.58, edgecolor="#ffffff", linewidth=1.2),
        )
        ax_p.set_title(
            "Randevu Durum Analizi",
            loc="left",
            fontsize=10,
            fontweight="bold",
            color="#2c3e4c",
            pad=10,
        )
        ax_p.legend(
            wedges,
            [f"{k} ({v})" for k, v in zip(etiket_p, deger_p)],
            loc="center left",
            bbox_to_anchor=(0.98, 0.5),
            frameon=False,
            fontsize=8,
            borderaxespad=0.2,
        )

        self.fig_pasta.subplots_adjust(left=0.04, right=0.66, top=0.84, bottom=0.10)
        self.canvas_pasta.draw_idle()