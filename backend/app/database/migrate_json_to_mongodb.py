"""
Safe, non-destructive utility to migrate local JSON fallback storage files
(backend/app/database/storage/*.json) into MongoDB Atlas without overwriting
or deleting existing MongoDB or JSON records.

Usage:
    python -m backend.app.database.migrate_json_to_mongodb --dry-run
    python -m backend.app.database.migrate_json_to_mongodb
"""

import argparse
import asyncio
import json
import os
from datetime import datetime, timezone
from backend.app.core.config import settings
from backend.app.database.connection import DATA_DIR, db_manager


async def migrate_json_to_mongodb(dry_run: bool = False) -> dict:
    await db_manager.connect()
    if db_manager.is_fallback or db_manager.db is None:
        raise RuntimeError(
            "Cannot migrate to MongoDB: live MongoDB Atlas connection is not active. "
            "Verify MONGODB_URI and network access in backend/.env first."
        )

    summary = {"dryRun": dry_run, "collections": {}, "totalInserted": 0, "totalSkipped": 0}
    if not os.path.isdir(DATA_DIR):
        print(f"No JSON storage directory found at {DATA_DIR}.")
        return summary

    for filename in sorted(os.listdir(DATA_DIR)):
        if not filename.endswith(".json"):
            continue
        coll_name = filename[:-5]
        file_path = os.path.join(DATA_DIR, filename)
        try:
            with open(file_path, "r", encoding="utf-8") as f:
                docs = json.load(f)
            if not isinstance(docs, list):
                continue
        except Exception as exc:
            print(f"[SKIP] Could not parse {filename}: {exc}")
            continue

        mongo_coll = db_manager.db[coll_name]
        inserted = 0
        skipped = 0

        for doc in docs:
            if not isinstance(doc, dict) or "_id" not in doc:
                skipped += 1
                continue
            existing = await mongo_coll.find_one({"_id": doc["_id"]})
            if existing:
                skipped += 1
                continue
            if coll_name == "users" and doc.get("email"):
                by_email = await mongo_coll.find_one({"email": str(doc["email"]).strip().lower()})
                if by_email:
                    skipped += 1
                    continue

            if not dry_run:
                doc_to_insert = doc.copy()
                doc_to_insert.setdefault("migratedAt", datetime.now(timezone.utc).isoformat())
                await mongo_coll.insert_one(doc_to_insert)
            inserted += 1

        summary["collections"][coll_name] = {"inserted": inserted, "skipped": skipped, "sourceCount": len(docs)}
        summary["totalInserted"] += inserted
        summary["totalSkipped"] += skipped
        print(f"[MIGRATE] {coll_name}: {inserted} to insert, {skipped} already present (source={len(docs)}).")

    await db_manager.disconnect()
    return summary


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Safely migrate local JSON fallback data into MongoDB Atlas.")
    parser.add_argument("--dry-run", action="store_true", help="Inspect counts without writing to MongoDB.")
    args = parser.parse_args()
    asyncio.run(migrate_json_to_mongodb(dry_run=args.dry_run))
