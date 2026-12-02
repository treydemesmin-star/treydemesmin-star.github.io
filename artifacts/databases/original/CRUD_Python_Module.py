"""MongoDB CRUD access for the AAC animals collection."""
from urllib.parse import quote_plus
from pymongo import MongoClient
from pymongo.errors import PyMongoError

class AnimalShelter:
    """Create, read, update, and delete AAC animal documents."""
    def __init__(self, username, password, host="localhost", port=27017,
                 database="aac", collection="animals"):
        if not isinstance(username, str) or not username.strip():
            raise ValueError("A MongoDB username is required.")
        if not isinstance(password, str) or not password:
            raise ValueError("A MongoDB password is required.")
        uri = (f"mongodb://{quote_plus(username.strip())}:{quote_plus(password)}"
               f"@{host}:{port}/{database}?authSource=admin")
        self.client = MongoClient(uri, serverSelectionTimeoutMS=5000)
        self.database = self.client[database]
        self.collection = self.database[collection]

    def create(self, data):
        if not isinstance(data, dict) or not data: return False
        try: return self.collection.insert_one(data).inserted_id is not None
        except PyMongoError as error: print(f"Create operation failed: {error}"); return False

    def read(self, query=None, projection=None):
        query = {} if query is None else query
        if not isinstance(query, dict): raise TypeError("query must be a dictionary")
        if projection is not None and not isinstance(projection, dict):
            raise TypeError("projection must be a dictionary or None")
        try: return list(self.collection.find(query, projection))
        except PyMongoError as error: print(f"Read operation failed: {error}"); return []

    def update(self, query, changes):
        if not isinstance(query, dict) or not isinstance(changes, dict) or not changes: return 0
        try: return self.collection.update_many(query, {"$set": changes}).modified_count
        except PyMongoError as error: print(f"Update operation failed: {error}"); return 0

    def delete(self, query):
        if not isinstance(query, dict): return 0
        try: return self.collection.delete_many(query).deleted_count
        except PyMongoError as error: print(f"Delete operation failed: {error}"); return 0
