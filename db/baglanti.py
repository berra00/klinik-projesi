from pymongo import ASCENDING, MongoClient
from pymongo.errors import PyMongoError

MONGO_URI = "mongodb://localhost:27017"
DB_ADI = "sanitas_klinik"

CLIENT: MongoClient | None = None


def db_al():
    global CLIENT
    if CLIENT is None:
        CLIENT = MongoClient(MONGO_URI, serverSelectionTimeoutMS=3000)
        indexleri_hazirla(CLIENT[DB_ADI])
    return CLIENT[DB_ADI]


def indexleri_hazirla(db) -> None:
    try:
        db["kullanicilar"].drop_index("kullanici_adi_1")
    except PyMongoError:
        pass

    try:
        db["kullanicilar"].create_index([("ad_soyad_norm", ASCENDING)], unique=True)
        db["hastalar"].create_index([("tc_no", ASCENDING)], unique=True)
        db["randevular"].create_index(
            [("doktor_id", ASCENDING), ("tarih", ASCENDING), ("saat", ASCENDING)]
        )
    except PyMongoError:
        pass