"""Small SQLite-backed Mongo-style document store for local development.

It implements only the MongoDB operations used by this project. It is not a
replacement for MongoDB Atlas in production. Documents are pickled into a
SQLite file under instance/ so local work survives app restarts.
"""
from __future__ import annotations

import os
import pickle
import sqlite3
import threading
from contextlib import contextmanager
from copy import deepcopy
from pathlib import Path
from typing import Any

from bson import ObjectId


class InsertOneResult:
    def __init__(self, inserted_id):
        self.inserted_id = inserted_id


class UpdateResult:
    def __init__(self, matched_count=0, modified_count=0, upserted_id=None):
        self.matched_count = matched_count
        self.modified_count = modified_count
        self.upserted_id = upserted_id


class DeleteResult:
    def __init__(self, deleted_count=0):
        self.deleted_count = deleted_count


def _get_path(document: dict, path: str):
    """Resolve dotted Mongo paths, including paths through arrays."""
    parts = path.split(".")

    def walk(value, remaining):
        if not remaining:
            return value
        part = remaining[0]
        if isinstance(value, list):
            found = []
            for item in value:
                result = walk(item, remaining)
                if isinstance(result, list):
                    found.extend(result)
                elif result is not _MISSING:
                    found.append(result)
            return found if found else _MISSING
        if not isinstance(value, dict) or part not in value:
            return _MISSING
        return walk(value[part], remaining[1:])

    return walk(document, parts)


_MISSING = object()


def _values_equal(actual, expected):
    if isinstance(actual, list):
        return any(_values_equal(item, expected) for item in actual)
    return actual == expected


def _compare(actual, operator, expected):
    if actual is _MISSING:
        return operator == "$ne"
    values = actual if isinstance(actual, list) else [actual]
    if operator == "$ne":
        return all(value != expected for value in values)
    if operator == "$in":
        return any(value in expected for value in values)
    if operator == "$nin":
        return all(value not in expected for value in values)
    if operator == "$exists":
        return (actual is not _MISSING) is bool(expected)
    checks = {"$lt": lambda a, b: a < b, "$lte": lambda a, b: a <= b,
              "$gt": lambda a, b: a > b, "$gte": lambda a, b: a >= b}
    if operator in checks:
        for value in values:
            try:
                if checks[operator](value, expected):
                    return True
            except (TypeError, ValueError):
                continue
        return False
    return False


def _eval_expr(expression, document):
    if isinstance(expression, str) and expression.startswith("$"):
        value = _get_path(document, expression[1:])
        return None if value is _MISSING else value
    if isinstance(expression, list):
        return [_eval_expr(item, document) for item in expression]
    if isinstance(expression, dict):
        if "$ifNull" in expression:
            value, fallback = expression["$ifNull"]
            resolved = _eval_expr(value, document)
            return fallback if resolved is None else resolved
        if "$subtract" in expression:
            left, right = expression["$subtract"]
            return (_eval_expr(left, document) or 0) - (_eval_expr(right, document) or 0)
        if "$gt" in expression:
            left, right = expression["$gt"]
            return _eval_expr(left, document) > _eval_expr(right, document)
        if "$lt" in expression:
            left, right = expression["$lt"]
            return _eval_expr(left, document) < _eval_expr(right, document)
        if "$gte" in expression:
            left, right = expression["$gte"]
            return _eval_expr(left, document) >= _eval_expr(right, document)
        if "$lte" in expression:
            left, right = expression["$lte"]
            return _eval_expr(left, document) <= _eval_expr(right, document)
    return expression


def _matches(document: dict, query: dict | None):
    if not query:
        return True
    for key, expected in query.items():
        if key == "$expr":
            if not bool(_eval_expr(expected, document)):
                return False
            continue
        if key == "$or":
            if not any(_matches(document, branch) for branch in expected):
                return False
            continue
        if key == "$and":
            if not all(_matches(document, branch) for branch in expected):
                return False
            continue

        actual = _get_path(document, key)
        if isinstance(expected, dict) and any(str(op).startswith("$") for op in expected):
            for operator, operand in expected.items():
                if not _compare(actual, operator, operand):
                    return False
        elif actual is _MISSING or not _values_equal(actual, expected):
            return False
    return True


def _set_path(document: dict, path: str, value):
    parts = path.split(".")
    target = document
    for part in parts[:-1]:
        if not isinstance(target.get(part), dict):
            target[part] = {}
        target = target[part]
    target[parts[-1]] = deepcopy(value)


def _apply_update(document: dict, update: dict, inserting=False):
    if not any(str(key).startswith("$") for key in update):
        preserved_id = document.get("_id")
        document.clear()
        document.update(deepcopy(update))
        if preserved_id is not None:
            document.setdefault("_id", preserved_id)
        return

    for path, value in update.get("$set", {}).items():
        _set_path(document, path, value)
    if inserting:
        for path, value in update.get("$setOnInsert", {}).items():
            _set_path(document, path, value)
    for path, increment in update.get("$inc", {}).items():
        current = _get_path(document, path)
        if current is _MISSING or current is None:
            current = 0
        _set_path(document, path, current + increment)
    for path, value in update.get("$push", {}).items():
        current = _get_path(document, path)
        if current is _MISSING or current is None:
            current = []
        else:
            current = list(current)
        current.append(deepcopy(value))
        _set_path(document, path, current)


class LocalCursor:
    def __init__(self, documents):
        self._documents = documents

    def sort(self, key, direction=1):
        if isinstance(key, list):
            for field, order in reversed(key):
                self._documents.sort(key=lambda doc: _safe_sort(_get_path(doc, field)), reverse=order < 0)
        else:
            self._documents.sort(key=lambda doc: _safe_sort(_get_path(doc, key)), reverse=direction < 0)
        return self

    def __iter__(self):
        return iter(self._documents)

    def __len__(self):
        return len(self._documents)


def _safe_sort(value):
    if value is _MISSING or value is None:
        return (0, "")
    if hasattr(value, "timestamp"):
        try:
            return (1, value.timestamp())
        except Exception:
            pass
    if isinstance(value, (int, float)):
        return (1, value)
    return (1, str(value).casefold())


class _LocalTransaction:
    def __init__(self, client):
        self.client = client

    def __enter__(self):
        self.client._lock.acquire()
        if self.client._transaction_depth == 0:
            self.client._connection.execute("BEGIN IMMEDIATE")
        self.client._transaction_depth += 1
        return self

    def __exit__(self, exc_type, exc, tb):
        self.client._transaction_depth -= 1
        try:
            if self.client._transaction_depth == 0:
                if exc_type is None:
                    self.client._connection.commit()
                else:
                    self.client._connection.rollback()
        finally:
            self.client._lock.release()
        return False


class _LocalSession:
    def __init__(self, client):
        self.client = client

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc, tb):
        return False

    def start_transaction(self):
        return _LocalTransaction(self.client)


class LocalMongoClient:
    """SQLite-backed subset of PyMongo sufficient for the demo app."""

    def __init__(self, path=None):
        default_path = Path(__file__).resolve().parent / "instance" / "tienda_tenis.local.sqlite3"
        self.path = Path(path or os.getenv("LOCAL_DB_PATH", str(default_path))).expanduser().resolve()
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self._lock = threading.RLock()
        self._transaction_depth = 0
        self._connection = sqlite3.connect(str(self.path), check_same_thread=False, timeout=15)
        self._connection.execute("PRAGMA journal_mode=WAL")
        self._connection.execute("PRAGMA busy_timeout=15000")
        self._connection.execute("""
            CREATE TABLE IF NOT EXISTS local_documents (
                collection_name TEXT NOT NULL,
                document_id TEXT NOT NULL,
                payload BLOB NOT NULL,
                PRIMARY KEY (collection_name, document_id)
            )
        """)
        self._connection.commit()

    def __getitem__(self, database_name):
        return LocalDatabase(self, database_name)

    def start_session(self):
        return _LocalSession(self)

    def _maybe_commit(self):
        if self._transaction_depth == 0:
            self._connection.commit()

    def close(self):
        with self._lock:
            if self._transaction_depth == 0:
                self._connection.commit()
            self._connection.close()


class LocalDatabase:
    def __init__(self, client, name):
        self.client = client
        self.name = name

    def __getitem__(self, collection_name):
        return LocalCollection(self.client, f"{self.name}.{collection_name}")


class LocalCollection:
    def __init__(self, client, name):
        self.client = client
        self.name = name

    def create_index(self, *args, **kwargs):
        # The local demo is a single-process store; uniqueness is handled by app logic.
        return kwargs.get("name", "local_index")

    def _all(self):
        rows = self.client._connection.execute(
            "SELECT payload FROM local_documents WHERE collection_name=?", (self.name,)
        ).fetchall()
        return [pickle.loads(row[0]) for row in rows]

    def _save(self, document):
        document = deepcopy(document)
        document.setdefault("_id", ObjectId())
        key = str(document["_id"])
        payload = sqlite3.Binary(pickle.dumps(document, protocol=pickle.HIGHEST_PROTOCOL))
        self.client._connection.execute(
            "INSERT INTO local_documents(collection_name,document_id,payload) VALUES(?,?,?) "
            "ON CONFLICT(collection_name,document_id) DO UPDATE SET payload=excluded.payload",
            (self.name, key, payload),
        )
        self.client._maybe_commit()
        return document["_id"]

    def find(self, query=None, *args, **kwargs):
        with self.client._lock:
            docs = [doc for doc in self._all() if _matches(doc, query)]
            return LocalCursor(docs)

    def find_one(self, query=None, *args, **kwargs):
        with self.client._lock:
            for document in self._all():
                if _matches(document, query):
                    return deepcopy(document)
        return None

    def count_documents(self, query):
        with self.client._lock:
            return sum(1 for document in self._all() if _matches(document, query))

    def insert_one(self, document, *args, **kwargs):
        with self.client._lock:
            doc = deepcopy(document)
            doc.setdefault("_id", ObjectId())
            self._save(doc)
            return InsertOneResult(doc["_id"])

    def update_one(self, query, update, upsert=False, *args, **kwargs):
        with self.client._lock:
            docs = self._all()
            for document in docs:
                if _matches(document, query):
                    before = deepcopy(document)
                    _apply_update(document, update)
                    self._save(document)
                    return UpdateResult(1, 1 if before != document else 0)
            if upsert:
                base = {}
                for key, value in (query or {}).items():
                    if not key.startswith("$") and not (isinstance(value, dict) and any(str(k).startswith("$") for k in value)):
                        _set_path(base, key, value)
                base.setdefault("_id", ObjectId())
                _apply_update(base, update, inserting=True)
                inserted_id = self._save(base)
                return UpdateResult(0, 0, inserted_id)
            return UpdateResult(0, 0)

    def find_one_and_update(self, query, update, return_document=False, *args, **kwargs):
        with self.client._lock:
            for document in self._all():
                if _matches(document, query):
                    before = deepcopy(document)
                    _apply_update(document, update)
                    self._save(document)
                    return deepcopy(document if bool(return_document) else before)
        return None

    def find_one_and_delete(self, query, *args, **kwargs):
        with self.client._lock:
            for document in self._all():
                if _matches(document, query):
                    self.client._connection.execute(
                        "DELETE FROM local_documents WHERE collection_name=? AND document_id=?",
                        (self.name, str(document["_id"])),
                    )
                    self.client._maybe_commit()
                    return deepcopy(document)
        return None

    def delete_one(self, query, *args, **kwargs):
        deleted = self.find_one_and_delete(query, *args, **kwargs)
        return DeleteResult(1 if deleted else 0)
