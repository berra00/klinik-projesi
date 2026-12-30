import hashlib
import re
from datetime import datetime

from bson import ObjectId
from bson.errors import InvalidId

from db.baglanti import db_al


def koleksiyon():
    return db_al()["kullanicilar"]


def ad_soyad_normalize(ad_soyad: str) -> str:
    temiz = re.sub(r"\s+", " ", (ad_soyad or "").strip())
    return temiz.casefold()


def sifre_hashle(sifre: str) -> str:
    return hashlib.sha256(sifre.encode("utf-8")).hexdigest()


def kullanici_belgesi_olustur(
    ad_soyad: str,
    sifre: str,
    rol: str,
    brans: str = "",
) -> dict:
    temiz_ad = re.sub(r"\s+", " ", (ad_soyad or "").strip())
    return {
        "ad_soyad": temiz_ad,
        "ad_soyad_norm": ad_soyad_normalize(temiz_ad),
        "sifre_hash": sifre_hashle(sifre),
        "rol": rol.strip().lower(),
        "brans": brans.strip(),
        "aktif": True,
        "olusturma_tarihi": datetime.utcnow(),
    }


def varsayilan_kullanicilari_olustur() -> None:
    kol = koleksiyon()
    varsayilanlar = [
        kullanici_belgesi_olustur("Ayşe Yılmaz", "1234", "sekreter"),
        kullanici_belgesi_olustur("Zeynep Karahan", "1234", "sekreter"),
        kullanici_belgesi_olustur("Mehmet Demir", "1234", "doktor", "Dahiliye"),
        kullanici_belgesi_olustur("Elif Kaya", "1234", "doktor", "Kardiyoloji"),
        kullanici_belgesi_olustur("Ahmet Yılmaz", "1234", "doktor", "Göz Hastalıkları"),
        kullanici_belgesi_olustur(
            "Zeynep Demir", "1234", "doktor", "Çocuk Sağlığı ve Hastalıkları"
        ),
        kullanici_belgesi_olustur("Burak Şahin", "1234", "doktor", "Ortopedi"),
    ]
    for kayit in varsayilanlar:
        kol.update_one(
            {"ad_soyad_norm": kayit["ad_soyad_norm"]},
            {"$setOnInsert": kayit},
            upsert=True,
        )


def giris_dogrula(ad_soyad: str, sifre: str) -> dict | None:
    norm = ad_soyad_normalize(ad_soyad)
    if not norm or not sifre:
        return None

    kullanici = koleksiyon().find_one(
        {
            "aktif": {"$ne": False},
            "$or": [
                {"ad_soyad_norm": norm},
                {
                    "ad_soyad": {
                        "$regex": f"^{re.escape(ad_soyad.strip())}$",
                        "$options": "i",
                    }
                },
            ],
        }
    )
    if not kullanici:
        return None

    if kullanici.get("sifre_hash") != sifre_hashle(sifre):
        return None

    kullanici["_id"] = str(kullanici["_id"])
    kullanici.pop("sifre_hash", None)
    return kullanici


def doktorlari_listele() -> list[dict]:
    kayitlar = list(
        koleksiyon()
        .find({"rol": "doktor", "aktif": {"$ne": False}})
        .sort("ad_soyad", 1)
    )
    for k in kayitlar:
        k["_id"] = str(k["_id"])
        k.pop("sifre_hash", None)
    return kayitlar


def kullanici_ekle(
    ad_soyad: str,
    sifre: str,
    rol: str,
    brans: str = "",
) -> str:
    doc = kullanici_belgesi_olustur(ad_soyad, sifre, rol, brans)
    res = koleksiyon().insert_one(doc)
    return str(res.inserted_id)


def kullanici_pasif_yap(kullanici_id: str) -> bool:
    try:
        oid = ObjectId(str(kullanici_id))
    except (InvalidId, TypeError):
        return False

    res = koleksiyon().update_one(
        {"_id": oid},
        {"$set": {"aktif": False}},
    )
    return res.matched_count > 0