from datetime import datetime
from bson import ObjectId
from bson.errors import InvalidId
from db.baglanti import db_al


def koleksiyon():
    return db_al()["tedaviler"]


def tedavi_ekle(
    hasta_id: str,
    hasta_ad: str,
    doktor_id: str,
    doktor_ad: str,
    ilac: str,
    tani: str,
    muayene_notu: str = "",
) -> str:
    doc = {
        "hasta_id": hasta_id,
        "hasta_ad": hasta_ad.strip(),
        "doktor_id": doktor_id,
        "doktor_ad": doktor_ad.strip(),
        "ilac": ilac.strip(),
        "tani": tani.strip(),
        "muayene_notu": muayene_notu.strip(),
        "olusturma_tarihi": datetime.utcnow(),
    }
    res = koleksiyon().insert_one(doc)
    return str(res.inserted_id)


def tedavileri_listele(doktor_id: str | None = None) -> list[dict]:
    filtre = {"doktor_id": doktor_id} if doktor_id else {}
    kayitlar = list(koleksiyon().find(filtre).sort("olusturma_tarihi", -1))
    for k in kayitlar:
        k["_id"] = str(k["_id"])
    return kayitlar


def tedavi_guncelle(tedavi_id: str, alanlar: dict) -> bool:
    try:
        oid = ObjectId(str(tedavi_id))
    except (InvalidId, TypeError):
        return False

    izinli = {
        k: v
        for k, v in alanlar.items()
        if k in {"hasta_id", "hasta_ad", "ilac", "tani", "muayene_notu"}
    }
    if not izinli:
        return False
    res = koleksiyon().update_one({"_id": oid}, {"$set": izinli})
    return res.modified_count > 0


def tedavi_sil(tedavi_id: str) -> bool:
    try:
        oid = ObjectId(str(tedavi_id))
    except (InvalidId, TypeError):
        return False
    res = koleksiyon().delete_one({"_id": oid})
    return res.deleted_count > 0