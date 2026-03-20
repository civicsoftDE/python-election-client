from config import DB_CONFIG
from model.database import Database


def persist(table: str, data: dict):
    columns = ", ".join(data.keys())
    params = tuple(data.values())
    placeholders = ", ".join(["%s"] * len(data))

    query = f"INSERT INTO {table} ({columns}) VALUES ({placeholders})"

    with Database(**DB_CONFIG) as db:
        db.execute_query(query, params)


def find_one_by(table: str, data: dict):
    conditions = " AND ".join([f"{key} = %s" for key in data.keys()])
    params = tuple(data.values())

    query = f"SELECT * FROM {table} WHERE {conditions}"

    with Database(**DB_CONFIG) as db:
        return db.execute_query_one(query, params)
