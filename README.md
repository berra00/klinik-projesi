# Sanitas Klinik

PyQt5, Qt Designer ve MongoDB (`pymongo`) kullanılarak geliştirilmiş çok ekranlı klinik otomasyon masaüstü uygulaması.

## Özellikler
- **Rol Bazlı Giriş:** Sekreter ve doktor panelleri (`views/login.py`).
- **Sekreter Paneli (`views/sekreter.py`):** Hasta/randevu işlemleri ve randevu tablosu (`tblRandevuListesi`).
- **Doktor Paneli (`views/doktor.py`):** Klinik akış ve tedavi yönetimi.
- **İstatistik ve Grafikler (`views/grafik_widget.py`):** Matplotlib tabanlı grafik bileşenleri.
- **Özel Tema (`theme/stil.py`):** QSS tabanlı arayüz ve kart düzeni.

## Proje Yapısı
- `assets/` — Yazı tipleri (`Outfit`) ve logo varlıkları
- `db/` — MongoDB bağlantı ve servis katmanı (`baglanti.py`, `hasta_servis.py`, `kullanici_servis.py`, `randevu_servis.py`, `tedavi_servis.py`)
- `theme/` — Stil ve tema tanımları (`stil.py`)
- `ui/` — Qt Designer arayüz dosyaları (`login.ui`, `sekreter.ui`, `doktor.ui`)
- `views/` — Ekran kontrolcüleri ve grafik bileşenleri

## Kurulum ve Çalıştırma
1. Gerekli paketleri kurun:
   ```bash
   pip install PyQt5 pymongo matplotlib