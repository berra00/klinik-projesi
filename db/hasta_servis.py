from datetime import datetime
from bson import ObjectId
from bson.errors import InvalidId
from db.baglanti import db_al


def koleksiyon():
    return db_al()["hastalar"]


def hasta_ekle(ad_soyad: str, tc_no: str, telefon: str, adres: str = "") -> str:
    doc = {
        "ad_soyad": ad_soyad.strip(),
        "tc_no": tc_no.strip(),
        "telefon": telefon.strip(),
        "adres": adres.strip(),
        "aktif": True,
        "olusturma_tarihi": datetime.utcnow(),
    }
    res = koleksiyon().insert_one(doc)
    return str(res.inserted_id)


def hastalari_listele(arama: str = "") -> list[dict]:
    filtre = {"aktif": {"$ne": False}}
    q = arama.strip()
    if q:
        filtre["$or"] = [
            {"ad_soyad": {"$regex": q, "$options": "i"}},
            {"tc_no": {"$regex": q, "$options": "i"}},
            {"telefon": {"$regex": q, "$options": "i"}},
        ]
    kayitlar = list(koleksiyon().find(filtre).sort("ad_soyad", 1))
    for k in kayitlar:
        k["_id"] = str(k["_id"])
    return kayitlar


def hasta_guncelle(hasta_id: str, alanlar: dict) -> bool:
    try:
        oid = ObjectId(str(hasta_id))
    except (InvalidId, TypeError):
        return False

    res = koleksiyon().update_one(
        {"_id": oid},
        {"$set": alanlar},
    )
    return res.matched_count > 0


def hasta_sil(hasta_id: str) -> bool:
    try:
        oid = ObjectId(str(hasta_id))
    except (InvalidId, TypeError):
        return False
    res = koleksiyon().delete_one({"_id": oid})
    return res.deleted_count > 0