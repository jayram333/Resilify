import asyncio
import json
import os
import re
import tempfile
import uuid
from typing import Dict, List, Optional
from pymongo import AsyncMongoClient
from app.core.config import settings, is_placeholder_value

# Local development fallback store directory (use writable temp directory on read-only serverless runtimes)
DATA_DIR = os.path.join(os.path.dirname(__file__), "storage")
try:
    os.makedirs(DATA_DIR, exist_ok=True)
except OSError:
    DATA_DIR = os.path.join(tempfile.gettempdir(), "resilify_storage")
    os.makedirs(DATA_DIR, exist_ok=True)


class UnifiedAsyncCursor:
    """
    Non-awaitable asynchronous cursor interface matching PyMongo Async's AsyncCursor:
      cursor = collection.find(query, ...)
      docs = await cursor.to_list(length=100)
    Supports .sort(), .skip(), .limit(), async iteration, and await .to_list().
    """

    def __init__(self, pymongo_cursor=None, fallback_items: Optional[List[dict]] = None):
        self._pymongo_cursor = pymongo_cursor
        self._items = fallback_items if fallback_items is not None else []

    def sort(self, sort_spec, direction=None):
        if self._pymongo_cursor is not None:
            if direction is not None:
                self._pymongo_cursor = self._pymongo_cursor.sort(sort_spec, direction)
            else:
                self._pymongo_cursor = self._pymongo_cursor.sort(sort_spec)
        else:
            specs = (
                [(sort_spec, direction)]
                if isinstance(sort_spec, str) and direction is not None
                else list(sort_spec)
            )
            for field, dir_val in reversed(specs):
                self._items.sort(key=lambda x: str(x.get(field, "")), reverse=(dir_val < 0))
        return self

    def skip(self, n: int):
        if self._pymongo_cursor is not None:
            self._pymongo_cursor = self._pymongo_cursor.skip(n)
        elif n > 0:
            self._items = self._items[n:]
        return self

    def limit(self, n: int):
        if self._pymongo_cursor is not None:
            if n > 0:
                self._pymongo_cursor = self._pymongo_cursor.limit(n)
        elif n > 0:
            self._items = self._items[:n]
        return self

    def __aiter__(self):
        if self._pymongo_cursor is not None:
            return self._pymongo_cursor.__aiter__()
        self._iter = iter(self._items)
        return self

    async def __anext__(self):
        if self._pymongo_cursor is not None:
            return await self._pymongo_cursor.__anext__()
        try:
            return next(self._iter)
        except StopIteration:
            raise StopAsyncIteration

    async def to_list(self, length: Optional[int] = None) -> List[dict]:
        if self._pymongo_cursor is not None:
            docs = await self._pymongo_cursor.to_list(length=length)
            for d in docs:
                if "_id" in d:
                    d["_id"] = str(d["_id"])
            return docs
        return self._items[:length] if length is not None else self._items


class PyMongoCollectionAdapter:
    """
    Async adapter over PyMongo AsyncCollection ensuring uniform return values
    and full interface compatibility with FallbackCollection.
    """

    def __init__(self, pymongo_coll):
        self._coll = pymongo_coll

    async def create_index(self, keys, **kwargs):
        return await self._coll.create_index(keys, **kwargs)

    def find(self, query: dict = None, sort: list = None, limit: int = 0, skip: int = 0) -> UnifiedAsyncCursor:
        cursor = self._coll.find(query or {})
        if sort:
            cursor = cursor.sort(sort)
        if skip > 0:
            cursor = cursor.skip(skip)
        if limit > 0:
            cursor = cursor.limit(limit)
        return UnifiedAsyncCursor(pymongo_cursor=cursor)

    async def find_one(self, query: dict, sort: list = None) -> Optional[dict]:
        if sort:
            doc = await self._coll.find_one(query or {}, sort=sort)
        else:
            doc = await self._coll.find_one(query or {})
        if doc and "_id" in doc:
            doc["_id"] = str(doc["_id"])
        return doc

    async def insert_one(self, doc: dict):
        doc_copy = doc.copy()
        if "_id" not in doc_copy:
            doc_copy["_id"] = str(uuid.uuid4())
        res = await self._coll.insert_one(doc_copy)
        if not getattr(res, "acknowledged", True):
            raise RuntimeError("Database write was not acknowledged.")
        return res

    async def update_one(self, query: dict, update: dict, upsert: bool = False) -> bool:
        res = await self._coll.update_one(query or {}, update, upsert=upsert)
        return bool(res.modified_count or res.upserted_id or res.matched_count)

    async def update_many(self, query: dict, update: dict) -> int:
        res = await self._coll.update_many(query or {}, update)
        return int(res.modified_count)

    async def delete_one(self, query: dict) -> int:
        res = await self._coll.delete_one(query or {})
        return int(res.deleted_count)

    async def delete_many(self, query: dict) -> int:
        res = await self._coll.delete_many(query or {})
        return int(res.deleted_count)

    async def count_documents(self, query: dict = None) -> int:
        return int(await self._coll.count_documents(query or {}))

    async def aggregate(self, pipeline: list):
        return await self._coll.aggregate(pipeline)


class FallbackCollection:
    """
    File-backed JSON collection adapter matching PyMongo Async's non-awaited find()
    and async CRUD interface for explicit local development fallback mode.
    """

    def __init__(self, name: str):
        self.name = name
        self.file_path = os.path.join(DATA_DIR, f"{name}.json")
        self._load()

    def _load(self):
        if os.path.exists(self.file_path):
            try:
                with open(self.file_path, "r", encoding="utf-8") as f:
                    self.docs = json.load(f)
            except Exception:
                self.docs = []
        else:
            self.docs = []

    def _save(self):
        with open(self.file_path, "w", encoding="utf-8") as f:
            json.dump(self.docs, f, indent=2, default=str)

    @classmethod
    def _match_doc(cls, doc: dict, query: dict) -> bool:
        if not query:
            return True
        for k, v in query.items():
            if k == "$or" and isinstance(v, list):
                if not any(cls._match_doc(doc, sub_q) for sub_q in v):
                    return False
                continue
            if k == "$and" and isinstance(v, list):
                if not all(cls._match_doc(doc, sub_q) for sub_q in v):
                    return False
                continue

            doc_val = doc.get(k)
            if isinstance(v, dict):
                if "$regex" in v:
                    pattern = str(v["$regex"])
                    flags = re.IGNORECASE if "i" in str(v.get("$options", "")) else 0
                    if doc_val is None or not re.search(pattern, str(doc_val), flags):
                        return False
                for op, op_val in v.items():
                    if op in ("$regex", "$options"):
                        continue
                    if op == "$gte" and not (doc_val is not None and doc_val >= op_val):
                        return False
                    elif op == "$lte" and not (doc_val is not None and doc_val <= op_val):
                        return False
                    elif op == "$gt" and not (doc_val is not None and doc_val > op_val):
                        return False
                    elif op == "$lt" and not (doc_val is not None and doc_val < op_val):
                        return False
                    elif op == "$in" and doc_val not in op_val:
                        return False
                    elif op == "$ne" and doc_val == op_val:
                        return False
                    elif op == "$exists":
                        exists = k in doc and doc[k] is not None
                        if bool(op_val) != exists:
                            return False
            else:
                if doc_val != v:
                    return False
        return True

    async def create_index(self, keys, **kwargs):
        return f"fallback_idx_{self.name}"

    async def find_one(self, query: dict, sort: list = None) -> Optional[dict]:
        self._load()
        matches = [doc.copy() for doc in self.docs if self._match_doc(doc, query)]
        if not matches:
            return None
        if sort:
            for field, direction in reversed(sort):
                matches.sort(key=lambda x: str(x.get(field, "")), reverse=(direction < 0))
        return matches[0]

    def find(self, query: dict = None, sort: list = None, limit: int = 0, skip: int = 0) -> UnifiedAsyncCursor:
        self._load()
        results = [doc.copy() for doc in self.docs if self._match_doc(doc, query)]

        if sort:
            for field, direction in reversed(sort):
                results.sort(key=lambda x: str(x.get(field, "")), reverse=(direction < 0))

        if skip > 0:
            results = results[skip:]

        if limit > 0:
            results = results[:limit]

        return UnifiedAsyncCursor(fallback_items=results)

    async def insert_one(self, doc: dict):
        self._load()
        doc_copy = doc.copy()
        if "_id" not in doc_copy:
            doc_copy["_id"] = str(uuid.uuid4())
        self.docs.append(doc_copy)
        self._save()

        class InsertResult:
            def __init__(self, inserted_id):
                self.inserted_id = inserted_id

        return InsertResult(doc_copy["_id"])

    async def update_one(self, query: dict, update: dict, upsert: bool = False) -> bool:
        self._load()
        for idx, doc in enumerate(self.docs):
            if self._match_doc(doc, query):
                if "$set" in update:
                    self.docs[idx].update(update["$set"])
                if "$inc" in update:
                    for field, delta in update["$inc"].items():
                        self.docs[idx][field] = self.docs[idx].get(field, 0) + delta
                self._save()
                return True

        if upsert:
            new_doc = {}
            for k, v in query.items():
                if not str(k).startswith("$") and not isinstance(v, dict):
                    new_doc[k] = v
            if "$setOnInsert" in update:
                new_doc.update(update["$setOnInsert"])
            if "$set" in update:
                new_doc.update(update["$set"])
            if "_id" not in new_doc:
                new_doc["_id"] = str(uuid.uuid4())
            self.docs.append(new_doc)
            self._save()
            return True
        return False

    async def update_many(self, query: dict, update: dict) -> int:
        self._load()
        modified = 0
        for idx, doc in enumerate(self.docs):
            if self._match_doc(doc, query):
                if "$set" in update:
                    self.docs[idx].update(update["$set"])
                if "$inc" in update:
                    for field, delta in update["$inc"].items():
                        self.docs[idx][field] = self.docs[idx].get(field, 0) + delta
                modified += 1
        if modified > 0:
            self._save()
        return modified

    async def delete_one(self, query: dict) -> int:
        self._load()
        for idx, doc in enumerate(self.docs):
            if self._match_doc(doc, query):
                self.docs.pop(idx)
                self._save()
                return 1
        return 0

    async def delete_many(self, query: dict) -> int:
        self._load()
        before_count = len(self.docs)
        self.docs = [
            doc for doc in self.docs
            if not self._match_doc(doc, query)
        ]
        self._save()
        return before_count - len(self.docs)

    async def count_documents(self, query: dict = None) -> int:
        self._load()
        if not query:
            return len(self.docs)
        return sum(1 for doc in self.docs if self._match_doc(doc, query))


class DatabaseManager:
    """
    Manages official PyMongo Async (AsyncMongoClient) connection lifecycle,
    MongoDB Atlas ping verification, index creation, and controlled local JSON fallback.
    """

    def __init__(self):
        self.client: Optional[AsyncMongoClient] = None
        self.db = None
        self.is_fallback = False
        self.db_status = "disconnected"
        self.last_error: Optional[str] = None
        self._fallback_collections: Dict[str, FallbackCollection] = {}

    @staticmethod
    def _sanitize_error(err: Exception) -> str:
        msg = str(err)
        return re.sub(r"://[^@]+@", "://***:***@", msg)

    async def _handle_connection_failure(self, reason: str, exc: Optional[Exception] = None):
        self.last_error = reason
        if self.client is not None:
            try:
                await self.client.aclose()
            except Exception:
                pass
            self.client = None
        self.db = None

        is_prod = settings.APP_ENV == "production"
        if is_prod or not settings.ALLOW_JSON_FALLBACK:
            self.is_fallback = False
            self.db_status = "unhealthy"
            print(f"[DB ERROR] MongoDB connection required but unavailable: {reason}")
            raise RuntimeError(
                f"MongoDB connection failed and JSON fallback is disabled (APP_ENV={settings.APP_ENV}). Detail: {reason}"
            ) from exc

        self.is_fallback = True
        self.db_status = "fallback_store"
        print(f"[DB WARNING] MongoDB unavailable ({reason}). Using local development JSON fallback store.")

    async def connect(self):
        # Reuse existing verified live MongoDB connection rather than opening duplicate clients
        if self.client is not None and not self.is_fallback and self.db is not None:
            return

        uri = settings.MONGODB_URI
        if is_placeholder_value(uri):
            await self._handle_connection_failure("MONGODB_URI is not configured with live MongoDB Atlas credentials")
            return

        try:
            # Official PyMongo AsyncMongoClient with compression disabled initially
            self.client = AsyncMongoClient(
                uri,
                serverSelectionTimeoutMS=10000,
                connectTimeoutMS=10000,
                socketTimeoutMS=15000,
            )
            await asyncio.wait_for(self.client.admin.command("ping"), timeout=12.0)
            self.db = self.client[settings.DATABASE_NAME]
            self.is_fallback = False
            self.db_status = "mongodb"
            self.last_error = None
            print(f"[DB] Connected to MongoDB successfully (database='{settings.DATABASE_NAME}').")
            await self.ensure_indexes()
        except Exception as exc:
            sanitized = self._sanitize_error(exc)
            await self._handle_connection_failure(sanitized, exc)

    async def disconnect(self):
        if self.client is not None:
            try:
                await self.client.aclose()
                print("[DB] PyMongo AsyncMongoClient closed cleanly.")
            except Exception:
                pass
            self.client = None
        self.db = None
        self.db_status = "disconnected"

    async def _has_duplicates(self, collection_name: str, key_fields: List[str]) -> bool:
        if self.db is None:
            return False
        try:
            group_id = {f: f"${f}" for f in key_fields}
            pipeline = [
                {"$group": {"_id": group_id, "count": {"$sum": 1}}},
                {"$match": {"count": {"$gt": 1}}},
                {"$limit": 1},
            ]
            cursor = await self.db[collection_name].aggregate(pipeline)
            dupes = await cursor.to_list(length=1)
            return len(dupes) > 0
        except Exception:
            return False

    async def ensure_indexes(self):
        if self.is_fallback or self.db is None:
            return
        try:
            users = self.db["users"]
            if not await self._has_duplicates("users", ["email"]):
                await users.create_index([("email", 1)], unique=True, name="idx_users_email_unique")
            else:
                print("[DB WARNING] Duplicate emails detected in 'users'; skipping unique email index without deleting existing records.")
                await users.create_index([("email", 1)], name="idx_users_email")
            await users.create_index([("role", 1), ("accountStatus", 1)], name="idx_users_role_status")
            await users.create_index([("createdAt", -1)], name="idx_users_created_at")

            pending = self.db["pending_registrations"]
            if not await self._has_duplicates("pending_registrations", ["email"]):
                await pending.create_index([("email", 1)], unique=True, name="idx_pending_email_unique")
            await pending.create_index([("expiresAtDate", 1)], expireAfterSeconds=0, name="idx_pending_ttl")

            reg_otps = self.db["email_verification_otps"]
            await reg_otps.create_index([("email", 1), ("used", 1)], name="idx_reg_otp_lookup")
            await reg_otps.create_index([("expiresAtDate", 1)], expireAfterSeconds=0, name="idx_reg_otp_ttl")

            pwd_otps = self.db["password_reset_otps"]
            await pwd_otps.create_index([("email", 1), ("used", 1)], name="idx_pwd_otp_lookup")
            await pwd_otps.create_index([("expiresAtDate", 1)], expireAfterSeconds=0, name="idx_pwd_otp_ttl")

            otp_limits = self.db["otp_rate_limits"]
            await otp_limits.create_index([("email", 1), ("purpose", 1)], name="idx_otp_ratelimit_lookup")
            await otp_limits.create_index([("expiresAtDate", 1)], expireAfterSeconds=0, name="idx_otp_ratelimit_ttl")

            privacy_prefs = self.db["privacy_settings"]
            await privacy_prefs.create_index([("userId", 1)], name="idx_privacy_user_id")

            usage = self.db["usage_records"]
            await usage.create_index([("userId", 1)], name="idx_usage_user_id")
            await usage.create_index([("userId", 1), ("date", -1)], name="idx_usage_user_date")
            await usage.create_index(
                [("userId", 1), ("deviceId", 1), ("packageName", 1), ("date", 1)],
                name="idx_usage_idempotent_sync",
            )

            devices = self.db["mobile_devices"]
            if not await self._has_duplicates("mobile_devices", ["userId", "deviceId"]):
                await devices.create_index([("userId", 1), ("deviceId", 1)], unique=True, name="idx_devices_user_device")
            else:
                await devices.create_index([("userId", 1), ("deviceId", 1)], name="idx_devices_user_device_nonuniq")

            limits = self.db["app_usage_limits"]
            await limits.create_index([("userId", 1), ("packageName", 1)], name="idx_limits_user_pkg")

            alerts = self.db["usage_alert_events"]
            await alerts.create_index(
                [("userId", 1), ("deviceId", 1), ("packageName", 1), ("date", 1), ("alertType", 1), ("dailyLimitMinutes", 1)],
                name="idx_alerts_dedup_v2",
            )
            await alerts.create_index([("userId", 1), ("createdAt", -1)], name="idx_alerts_user_recent")

            for cname in ("sentiment_analyses", "cyberbullying_analyses", "wellbeing_scores", "recommendations"):
                await self.db[cname].create_index([("userId", 1), ("createdAt", -1)], name=f"idx_{cname}_user_date")

            fcm_tokens = self.db["fcm_tokens"]
            await fcm_tokens.create_index([("userId", 1), ("deviceId", 1)], name="idx_fcm_user_device")
            await fcm_tokens.create_index([("fcmToken", 1)], name="idx_fcm_token_lookup")

            notifs = self.db["notifications"]
            await notifs.create_index([("userId", 1), ("createdAt", -1)], name="idx_notifications_user_date")

            audit_logs = self.db["admin_audit_logs"]
            await audit_logs.create_index([("createdAt", -1)], name="idx_admin_audit_created_at")

            print("[DB] MongoDB indexes verified successfully.")
        except Exception as e:
            print(f"[DB WARNING] Index creation notice (existing data preserved): {self._sanitize_error(e)}")

    async def ensure_single_admin_index(self):
        """Enforce atomic MongoDB uniqueness for at most one role='admin' user document."""
        if self.is_fallback or self.db is None:
            return
        try:
            users = self.db["users"]
            admin_count = await users.count_documents({"role": "admin"})
            if admin_count <= 1:
                await users.create_index(
                    [("role", 1)],
                    unique=True,
                    partialFilterExpression={"role": "admin"},
                    name="idx_single_admin_unique",
                )
            else:
                print("[DB WARNING] Multiple role='admin' accounts present prior to migration; deferring unique constraint.")
        except Exception as e:
            print(f"[DB WARNING] Single-admin index notice: {self._sanitize_error(e)}")

    def get_collection(self, name: str):
        if not self.is_fallback and self.db is not None:
            return PyMongoCollectionAdapter(self.db[name])
        if settings.APP_ENV == "production" or not settings.ALLOW_JSON_FALLBACK:
            raise RuntimeError(
                "MongoDB database connection is not active and JSON fallback is disabled."
            )
        if name not in self._fallback_collections:
            self._fallback_collections[name] = FallbackCollection(name)
        return self._fallback_collections[name]


db_manager = DatabaseManager()
