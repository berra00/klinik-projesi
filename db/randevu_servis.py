import calendar
from datetime import datetime, timedelta

from bson.errors import InvalidId
from bson.objectid import ObjectId

from db.baglanti import db_al

AY_KISALTMALARI = {
    1: "Oca",
    2: "Şub",
    3: "Mar",
    4: "Nis",
    5: "May",
    6: "Haz",
    7: "Tem",
    8: "Ağu",
    9: "Eyl",
    10: "Eki",
    11: "Kas",
    12: "Ara",
}


def koleksiyon():
    return db_al()["randevular"]


def doktor_filtre_ekle(
    filtre: dict,
    doktor_id: str | None = None,
    doktor_ad: str | None = None,
) -> None:
    kosullar = []
    if doktor_id:
        kosullar.append({"doktor_id": str(doktor_id)})
    if doktor_ad and doktor_ad.strip():
        kosullar.append({"doktor_ad": doktor_ad.strip()})

    if len(kosullar) == 1:
        filtre.update(kosullar[0])
    elif len(kosullar) > 1:
        filtre["$or"] = kosullar


def tarih_ayristir(tarih_deger) -> datetime.date | None:
    if not tarih_deger:
        return None
    if isinstance(tarih_deger, datetime):
        return tarih_deger.date()
    try:
        return datetime.strptime(str(tarih_deger)[:10], "%Y-%m-%d").date()
    except ValueError:
        return None


def cakisma_var_mi(
    doktor_id: str,
    tarih: str,
    saat: str,
    haric_id: str | None = None,
) -> bool:
    filtre = {
        "doktor_id": doktor_id,
        "tarih": tarih,
        "saat": saat,
        "durum": {"$ne": "iptal"},
    }
    if haric_id:
        try:
            filtre["_id"] = {"$ne": ObjectId(str(haric_id))}
        except (InvalidId, TypeError):
            pass
    return koleksiyon().count_documents(filtre) > 0


def ay_ici_gunluk_randevu_istatistigi(
    yil: int | None = None,
    ay: int | None = None,
    doktor_id: str | None = None,
    doktor_ad: str | None = None,
) -> list[dict]:
    bugun = datetime.now().date()
    hedef_yil = yil or bugun.year
    hedef_ay = ay or bugun.month

    gun_sayisi = calendar.monthrange(hedef_yil, hedef_ay)[1]
    sayac: dict[int, dict] = {
        gun: {"gun": f"{gun:02d}.{hedef_ay:02d}", "adet": 0}
        for gun in range(1, gun_sayisi + 1)
    }

    filtre: dict = {"aktif": {"$ne": False}, "durum": {"$ne": "iptal"}}
    doktor_filtre_ekle(filtre, doktor_id=doktor_id, doktor_ad=doktor_ad)

    for kayit in koleksiyon().find(filtre):
        tarih = tarih_ayristir(kayit.get("tarih"))
        if tarih is None:
            continue
        if tarih.year == hedef_yil and tarih.month == hedef_ay:
            sayac[tarih.day]["adet"] += 1

    return list(sayac.values())


def aylik_randevu_istatistigi(
    ay_sayisi: int = 6,
    doktor_id: str | None = None,
    doktor_ad: str | None = None,
) -> list[dict]:
    bugun = datetime.now().date()
    yil = bugun.year
    ay = bugun.month

    ay_anahtarlari: list[tuple[int, int]] = []
    for _ in range(max(1, ay_sayisi)):
        ay_anahtarlari.append((yil, ay))
        ay -= 1
        if ay == 0:
            ay = 12
            yil -= 1
    ay_anahtarlari.reverse()

    sayac: dict[tuple[int, int], dict] = {
        anahtar: {
            "ay": f"{AY_KISALTMALARI[anahtar[1]]} {str(anahtar[0])[2:]}",
            "adet": 0,
        }
        for anahtar in ay_anahtarlari
    }

    filtre: dict = {"aktif": {"$ne": False}, "durum": {"$ne": "iptal"}}
    doktor_filtre_ekle(filtre, doktor_id=doktor_id, doktor_ad=doktor_ad)

    for kayit in koleksiyon().find(filtre):
        tarih = tarih_ayristir(kayit.get("tarih"))
        if tarih is None:
            continue
        anahtar = (tarih.year, tarih.month)
        if anahtar in sayac:
            sayac[anahtar]["adet"] += 1

    return list(sayac.values())


def haftalik_randevu_istatistigi(
    hafta_sayisi: int = 6,
    doktor_id: str | None = None,
    doktor_ad: str | None = None,
) -> list[dict]:
    bugun = datetime.now().date()
    bu_hafta_basi = bugun - timedelta(days=bugun.weekday())
    baslangic = bu_hafta_basi - timedelta(weeks=hafta_sayisi - 1)

    sayac: dict[tuple[int, int], dict] = {}
    for i in range(hafta_sayisi):
        hafta_basi = baslangic + timedelta(weeks=i)
        yil, hafta, _ = hafta_basi.isocalendar()
        etiket = hafta_basi.strftime("%d.%m")
        sayac[(yil, hafta)] = {"hafta": etiket, "adet": 0}

    filtre: dict = {"aktif": {"$ne": False}, "durum": {"$ne": "iptal"}}
    doktor_filtre_ekle(filtre, doktor_id=doktor_id, doktor_ad=doktor_ad)

    for kayit in koleksiyon().find(filtre):
        tarih = tarih_ayristir(kayit.get("tarih"))
        if tarih is None:
            continue
        yil, hafta, _ = tarih.isocalendar()
        if (yil, hafta) in sayac:
            sayac[(yil, hafta)]["adet"] += 1

    return list(sayac.values())


def randevu_durum_guncelle(
    randevu_id: str,
    durum: str,
    notlar: str | None = None,
) -> bool:
    try:
        oid = ObjectId(str(randevu_id))
    except (InvalidId, TypeError):
        return False

    guncel = {"durum": durum}
    if notlar is not None:
        guncel["notlar"] = notlar

    res = koleksiyon().update_one({"_id": oid}, {"$set": guncel})
    return res.matched_count > 0


def randevu_sil(randevu_id: str) -> bool:
    try:
        oid = ObjectId(str(randevu_id))
    except (InvalidId, TypeError):
        return False

    res = koleksiyon().delete_one({"_id": oid})
    return res.deleted_count > 0


def randevu_ekle(
    hasta_id: str,
    hasta_ad: str,
    doktor_id: str,
    doktor_ad: str,
    telefon: str,
    tarih: str,
    saat: str,
) -> str:
    if cakisma_var_mi(doktor_id, tarih, saat):
        raise ValueError("Seçilen doktor için bu tarih ve saatte randevu mevcut.")
    doc = {
        "hasta_id": hasta_id,
        "hasta_ad": hasta_ad,
        "doktor_id": doktor_id,
        "doktor_ad": doktor_ad,
        "telefon": telefon,
        "tarih": tarih,
        "saat": saat,
        "durum": "bekliyor",
        "notlar": "",
        "olusturma_tarihi": datetime.utcnow(),
    }
    return str(koleksiyon().insert_one(doc).inserted_id)


def randevu_guncelle(randevu_id: str, alanlar: dict) -> bool:
    if not alanlar:
        return False
    try:
        oid = ObjectId(str(randevu_id))
    except (InvalidId, TypeError):
        return False

    izinli_alanlar = {
        k: v
        for k, v in alanlar.items()
        if k
        in {
            "hasta_id",
            "hasta_ad",
            "doktor_id",
            "doktor_ad",
            "telefon",
            "tarih",
            "saat",
            "durum",
            "notlar",
        }
    }
    if not izinli_alanlar:
        return False
    res = koleksiyon().update_one({"_id": oid}, {"$set": izinli_alanlar})
    return res.matched_count > 0


def randevulari_listele(arama: str = "") -> list[dict]:
    filtre: dict = {}
    q = (arama or "").strip()
    if q:
        filtre["$or"] = [
            {"hasta_ad": {"$regex": q, "$options": "i"}},
            {"doktor_ad": {"$regex": q, "$options": "i"}},
            {"tarih": {"$regex": q, "$options": "i"}},
            {"durum": {"$regex": q, "$options": "i"}},
        ]
    kayitlar = list(koleksiyon().find(filtre).sort([("tarih", 1), ("saat", 1)]))
    for k in kayitlar:
        k["_id"] = str(k["_id"])
    return kayitlar


def ust_bar_sayaclari() -> dict[str, int]:
    db = db_al()
    return {
        "randevular": db["randevular"].count_documents({"durum": {"$ne": "iptal"}}),
        "aktif_hasta": db["hastalar"].count_documents({"aktif": {"$ne": False}}),
        "doktorlar": db["kullanicilar"].count_documents(
            {"rol": "doktor", "aktif": {"$ne": False}}
        ),
    }


def doktor_randevulu_hasta_anahtarlari(
    doktor_id: str | None = None,
    doktor_ad: str | None = None,
) -> tuple[set[str], set[str]]:
    filtre: dict = {"durum": {"$ne": "iptal"}}
    doktor_filtre_ekle(filtre, doktor_id=doktor_id, doktor_ad=doktor_ad)

    hasta_idler: set[str] = set()
    hasta_adlari: set[str] = set()

    for kayit in koleksiyon().find(filtre, {"hasta_id": 1, "hasta_ad": 1}):
        hid = str(kayit.get("hasta_id") or "").strip()
        had = str(kayit.get("hasta_ad") or "").strip().casefold()
        if hid:
            hasta_idler.add(hid)
        if had:
            hasta_adlari.add(had)

    return hasta_idler, hasta_adlari


def doktor_hastayla_randevusu_var_mi(
    doktor_id: str | None,
    doktor_ad: str | None,
    hasta_id: str | None,
    hasta_ad: str | None = None,
) -> bool:
    hasta_idler, hasta_adlari = doktor_randevulu_hasta_anahtarlari(
        doktor_id=doktor_id,
        doktor_ad=doktor_ad,
    )
    hid = str(hasta_id or "").strip()
    had = str(hasta_ad or "").strip().casefold()
    return (bool(hid) and hid in hasta_idler) or (bool(had) and had in hasta_adlari)


def doktor_randevularini_listele(
    doktor_id: str | None = None,
    doktor_ad: str | None = None,
) -> list[dict]:
    filtre: dict = {}
    doktor_filtre_ekle(filtre, doktor_id=doktor_id, doktor_ad=doktor_ad)

    kayitlar = list(koleksiyon().find(filtre).sort([("tarih", 1), ("saat", 1)]))
    for k in kayitlar:
        k["_id"] = str(k["_id"])
    return kayitlar