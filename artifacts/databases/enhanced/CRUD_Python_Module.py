"""MongoDB CRUD and aggregation access with explicit failure reporting."""
import os
from pymongo import MongoClient
from pymongo.errors import PyMongoError
from filters import summary_pipeline


class DatabaseUnavailable(RuntimeError):
    """Safe error for display; contains no server or credential details."""


class AnimalShelter:
    def __init__(self, username, password, host="localhost", port=27017,
                 database="aac", collection="animals", *, auth_source="admin",
                 read_only=False, tls=False):
        if not isinstance(username, str) or not username.strip():
            raise ValueError("A MongoDB username is required.")
        if not isinstance(password, str) or not password:
            raise ValueError("A MongoDB password is required.")
        self.read_only = read_only
        self.client = MongoClient(
            host, port, username=username, password=password,
            authSource=auth_source, tls=tls, serverSelectionTimeoutMS=3000,
            connectTimeoutMS=3000, socketTimeoutMS=10000)
        self.database = self.client[database]
        self.collection = self.database[collection]

    @classmethod
    def from_environment(cls):
        return cls(
            os.environ.get("MONGO_USERNAME"), os.environ.get("MONGO_PASSWORD"),
            os.environ.get("MONGO_HOST", "localhost"),
            int(os.environ.get("MONGO_PORT", "27017")),
            os.environ.get("MONGO_DATABASE", "aac"),
            os.environ.get("MONGO_COLLECTION", "animals"),
            auth_source=os.environ.get("MONGO_AUTH_SOURCE", "admin"),
            read_only=True, tls=os.environ.get("MONGO_TLS", "false").lower() == "true")

    def _execute(self, operation):
        try:
            return operation()
        except PyMongoError:
            raise DatabaseUnavailable("Database request failed. Check the connection and account permissions.") from None

    def _write_allowed(self):
        if self.read_only:
            raise PermissionError("Reporting connections cannot write.")

    @staticmethod
    def _safe_selector(query):
        # Destructive operations require a nonempty conjunction of scalar equalities.
        # This intentionally rejects operators, including semantically broad filters.
        if not isinstance(query, dict) or not query:
            raise ValueError("A nonempty exact-match selector is required.")
        for key, value in query.items():
            if (not isinstance(key, str) or not key or key.startswith("$") or "." in key
                    or value is None or isinstance(value, (dict, list, tuple))):
                raise ValueError("Use scalar equality selectors for writes.")

    @staticmethod
    def _safe_changes(changes):
        if not isinstance(changes, dict) or not changes:
            raise ValueError("Nonempty field changes are required.")
        for key in changes:
            if not isinstance(key, str) or not key or key.startswith("$") or "." in key or key == "_id":
                raise ValueError("Use editable top-level fields.")

    def create(self, data):
        self._write_allowed()
        if not isinstance(data, dict) or not data:
            return False
        return self._execute(lambda: self.collection.insert_one(data).inserted_id is not None)

    def read(self, query=None, projection=None):
        query = {} if query is None else query
        if not isinstance(query, dict):
            raise TypeError("query must be a dictionary")
        if projection is not None and not isinstance(projection, dict):
            raise TypeError("projection must be a dictionary or None")
        return self._execute(lambda: list(self.collection.find(query, projection)))

    def update(self, query, changes):
        self._write_allowed()
        self._safe_selector(query)
        self._safe_changes(changes)
        return self._execute(lambda: self.collection.update_many(query, {"$set": changes}).modified_count)

    def delete(self, query):
        self._write_allowed()
        self._safe_selector(query)
        return self._execute(lambda: self.collection.delete_many(query).deleted_count)

    def rescue_summary(self, selection):
        pipeline = summary_pipeline(selection)
        return self._execute(lambda: list(self.collection.aggregate(pipeline, maxTimeMS=5000)))

    def close(self):
        self.client.close()
