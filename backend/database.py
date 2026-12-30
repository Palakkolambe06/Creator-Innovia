"""Atlas connection and shared MongoDB helpers."""
import os

from bson import ObjectId
from fastapi import HTTPException
from pymongo import MongoClient

from app_config import PRODUCTION

if PRODUCTION and not os.getenv("DB_NAME"):
    raise RuntimeError("Set DB_NAME explicitly for the hosted database.")

uri = os.getenv("MONGO_URI")
if not uri:
    raise RuntimeError("MONGO_URI is missing from backend/.env")

client = MongoClient(uri, serverSelectionTimeoutMS=25000)
db = client[os.getenv("DB_NAME") or "creatorinnovia_dev"]


def connect():
    client.admin.command("ping")
    print("MongoDB Connected Successfully!")


def create_indexes():
    db.users.create_index("email", unique=True)
    db.auth_sessions.create_index("expires_at", expireAfterSeconds=0)
    db.auth_sessions.create_index("user_id")
    db.calendar_events.create_index([("owner_id", 1), ("date", 1)])
    db.email_verifications.create_index("expires_at", expireAfterSeconds=0)
    db.auth_attempts.create_index("expires_at", expireAfterSeconds=0)
    db.auth_invites.create_index("expires_at", expireAfterSeconds=0)
    db.auth_invites.create_index([("email",1),("role",1)])
    db.users.create_index([("discoverable",1),("role",1),("niche",1)])
    db.match_requests.create_index("sender_id")
    db.match_requests.create_index("recipient_id")
    db.expenses.create_index("owner_id")
    db.collaborations.create_index("owner_id")
    db.collaborations.create_index("collaborator_id")
    db.tasks.create_index([("owner_id", 1), ("assignee_id", 1)])
    db.team_memberships.create_index(
        [("creator_id", 1), ("member_id", 1)], unique=True
    )
    db.team_memberships.create_index("member_id")
    db.time_logs.create_index([("owner_id", 1), ("member_id", 1)])


def object_id(value):
    if not ObjectId.is_valid(value):
        raise HTTPException(400, "Invalid record ID.")
    return ObjectId(value)


def record(document):
    result = dict(document)
    result["id"] = str(result.pop("_id"))
    return result


def linked_records(documents, names=None, campaign=False):
    """Show current profile names and campaign titles without mutating historical IDs."""
    rows = [record(doc) for doc in documents]
    names = names or {}
    ids = {row.get(key) for row in rows for key in names.values()}
    ids = [ObjectId(v) for v in ids if isinstance(v, str) and ObjectId.is_valid(v)]
    accounts = {str(r["_id"]): r["name"] for r in db.users.find({"_id":{"$in": ids}}, {"name": 1})} if ids else {}
    for row in rows:
        for label, key in names.items():
            row[label] = accounts.get(row.get(key), row.get(label, ""))
    if campaign:
        ids = {row.get("collaboration_id") for row in rows}
        ids = [ObjectId(v) for v in ids if isinstance(v, str) and ObjectId.is_valid(v)]
        campaigns = {str(r["_id"]): r for r in db.collaborations.find({"_id":{"$in":ids}}, {"brand":1,"owner_id":1})} if ids else {}
        for row in rows:
            c = campaigns.get(row.get("collaboration_id"))
            if c and c.get("owner_id") == row.get("owner_id"):
                row["collab"] = c["brand"]
    return rows


if __name__ == "__main__":
    connect()
