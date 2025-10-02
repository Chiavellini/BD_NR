"""
Requisitos:
- pymongo
- python-dotenv
"""
import pathlib
import os
from pymongo import MongoClient, UpdateOne
from dotenv import load_dotenv

# Cargar config/env_vars.env (sube dos niveles desde este archivo y entra a config)
env_path = pathlib.Path(__file__).parent.parent / "config" / "env_vars.env"
load_dotenv(env_path)

MONGO_URI = os.getenv("MONGO_URI", "mongodb://localhost:27017")
DB_NAME = "bmv"

_client = MongoClient(MONGO_URI)
db = _client[DB_NAME]


def upsert_many(collection: str, docs: list[dict], keys: list[str]) -> None:
    if not docs:
        return
    bulk = []
    for d in docs:
        filt = {k: d[k] for k in keys}
        bulk.append(UpdateOne(filt, {"$set": d}, upsert=True))
    if bulk:
        db[collection].bulk_write(bulk)
