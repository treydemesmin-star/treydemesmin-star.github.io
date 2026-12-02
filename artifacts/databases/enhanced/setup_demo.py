"""Create an unused demo database from fictional data using an administrator URI."""
import getpass
import json
import os
from pathlib import Path
from pymongo import MongoClient


def main():
    uri = os.environ.get("MONGO_ADMIN_URI") or getpass.getpass("Administrator MongoDB URI: ")
    name = os.environ.get("MONGO_DATABASE", "cs499_demo")
    if not name.startswith("cs499_demo"):
        raise SystemExit("Use a database name beginning with cs499_demo.")
    username = input("New reporting username: ").strip()
    password = getpass.getpass("New reporting password: ")
    if not username or not password:
        raise SystemExit("Username and password are required.")
    with MongoClient(uri, serverSelectionTimeoutMS=3000) as client:
        if name in client.list_database_names():
            raise SystemExit("Database already exists. Choose a new demo name.")
        db = client[name]
        rows = json.loads((Path(__file__).resolve().parents[1]/"data/fixture.json").read_text())
        db.animals.insert_many(rows)
        db.animals.create_index([("animal_type",1),("sex_upon_outcome",1),("breed",1),
                                  ("age_upon_outcome_in_weeks",1)], name="rescue_filter")
        db.command("createUser", username, pwd=password, roles=[{"role":"read","db":name}])
    print("Demo data, rescue index, and read-only account created.")
    print("Set MONGO_DATABASE and MONGO_AUTH_SOURCE to", name)
    print("Set MONGO_USERNAME and MONGO_PASSWORD to the credentials you entered.")


if __name__ == "__main__":
    main()
