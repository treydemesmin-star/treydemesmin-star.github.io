"""Integration verification against a NEW, isolated MongoDB database.

Set TEST_MONGO_URI to an administrator connection. This script creates a unique
test database and temporary read-only user, then removes both in finally.
"""
import json
import os
import sys
import secrets
import statistics
import time
import unittest
from pathlib import Path
from uuid import uuid4
from unittest.mock import patch
from pymongo import MongoClient
from pymongo.errors import OperationFailure, ServerSelectionTimeoutError

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "enhanced"))
from CRUD_Python_Module import AnimalShelter, DatabaseUnavailable
from filters import rescue_query, summary_pipeline
from dashboard import create_app, dashboard_data, coordinates


class DatabaseChecks(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.admin = MongoClient(os.environ["TEST_MONGO_URI"], serverSelectionTimeoutMS=3000)
        cls.dbname = "cs499_verify_" + uuid4().hex
        cls.db = cls.admin[cls.dbname]
        cls.rows = json.loads((ROOT/"data/fixture.json").read_text())
        cls.db.animals.insert_many(cls.rows)
        cls.username, cls.password = "reporter", secrets.token_urlsafe(24)
        cls.db.command("createUser", cls.username, pwd=cls.password,
                       roles=[{"role": "read", "db": cls.dbname}])
        host, port = cls.admin.address
        cls.reader = AnimalShelter(cls.username, cls.password, host, port, cls.dbname,
                                   auth_source=cls.dbname, read_only=True)
        # Inject administrator collection for exercising reusable CRUD logic.
        cls.writer = AnimalShelter.__new__(AnimalShelter)
        cls.writer.read_only = False
        cls.writer.collection = cls.db.writes

    @classmethod
    def tearDownClass(cls):
        cls.reader.close()
        cls.db.command("dropUser", cls.username)
        cls.admin.drop_database(cls.dbname)
        cls.admin.close()

    def test_01_water_summary_matches_manual_counts(self):
        self.assertEqual(self.reader.rescue_summary("water"), [
            {"animal_type":"Dog","outcome_type":"Adoption","count":4},
            {"animal_type":"Dog","outcome_type":"Unknown","count":3}])

    def test_02_other_filters_and_reset(self):
        self.assertEqual(sum(x["count"] for x in self.reader.rescue_summary("mountain")),1)
        self.assertEqual(sum(x["count"] for x in self.reader.rescue_summary("disaster")),1)
        reset=self.reader.rescue_summary("reset")
        self.assertEqual(sum(x["count"] for x in reset),15)
        self.assertIn({"animal_type":"Cat","outcome_type":"Adoption","count":1},reset)
        self.assertIn({"animal_type":"Unknown","outcome_type":"Unknown","count":1},reset)

    def test_03_reject_untrusted_selections(self):
        for value in [None,"unknown",{"$where":"true"},["water"],1]:
            with self.subTest(value=value), self.assertRaises(ValueError):
                self.reader.rescue_summary(value)
        changed=rescue_query("water")
        changed["breed"]["$in"].clear()
        self.assertTrue(rescue_query("water")["breed"]["$in"])

    def test_04_real_database_enforces_read_only(self):
        self.assertEqual(len(self.reader.read({})),15)
        for operation in [
            lambda:self.reader.collection.insert_one({"name":"denied"}),
            lambda:self.reader.collection.update_one({},{"$set":{"name":"denied"}}),
            lambda:self.reader.collection.delete_one({})]:
            with self.assertRaises(OperationFailure) as caught:
                operation()
            self.assertEqual(caught.exception.code,13)
        with self.assertRaises(PermissionError):
            self.reader.create({"name":"denied"})

    def test_05_crud_and_safe_selectors(self):
        w=self.writer
        self.assertTrue(w.create({"animal_id":"W1","name":"First"}))
        self.assertEqual(w.update({"animal_id":"W1"},{"name":"Second"}),1)
        self.assertEqual(w.read({"animal_id":"W1"})[0]["name"],"Second")
        for selector in [{}, {"$or":[{}]}, {"animal_id":{"$ne":None}}, {"animal_id":None}]:
            for op in [lambda:w.update(selector,{"name":"bad"}),lambda:w.delete(selector)]:
                with self.assertRaises(ValueError): op()
        with self.assertRaises(ValueError): w.update({"animal_id":"W1"},{"$unset":"x"})
        self.assertEqual(w.delete({"animal_id":"W1"}),1)
        self.assertEqual(w.delete({"animal_id":"missing"}),0)

    def test_06_empty_results_and_failure_are_distinct(self):
        saved=self.reader.collection
        try:
            self.reader.collection=self.db.empty
            self.assertEqual(self.reader.rescue_summary("reset"),[])
        finally:
            self.reader.collection=saved
        with patch.object(self.reader.collection,"aggregate",
                          side_effect=ServerSelectionTimeoutError("SECRET host password")):
            rows,summary,status=dashboard_data(self.reader,"water")
            self.assertEqual((rows,summary),([],[]))
            self.assertIn("Database request failed",status)
            self.assertNotIn("SECRET",status)

    def test_07_coordinates_and_application(self):
        for lat,lon in [(None,0),("bad",0),(float("nan"),0),(0,float("inf")),(91,0),(0,-181),(True,0)]:
            self.assertIsNone(coordinates({"location_lat":lat,"location_long":lon}))
        self.assertEqual(coordinates({"location_lat":"30","location_long":"-97"}),[30.0,-97.0])
        app=create_app(self.reader)
        client=app.server.test_client()
        self.assertEqual(client.get("/").status_code,200)
        self.assertEqual(client.get("/_dash-layout").status_code,200)
        key=next(k for k in app.callback_map if "summary.data" in k)
        response=client.post("/_dash-update-component",json={
            "output":key,"outputs":[{"id":"animals","property":"data"},
                {"id":"summary","property":"data"},{"id":"status","property":"children"},
                {"id":"animals","property":"selected_rows"}],
            "inputs":[{"id":"selection","property":"value","value":"water"},
                      {"id":"refresh","property":"n_clicks","value":1}],
            "state":[],"changedPropIds":["selection.value"]})
        self.assertEqual(response.status_code,200)
        payload=response.get_json()["response"]
        self.assertEqual(len(payload["animals"]["data"]),7)
        self.assertEqual(sum(x["count"] for x in payload["summary"]["data"]),7)
        self.assertNotIn("_id",payload["animals"]["data"][0])

    def test_changed_totals_are_withheld_until_refresh(self):
        with patch.object(self.reader, "read", return_value=[]):
            rows, summary, status = dashboard_data(self.reader, "water")
            self.assertEqual((rows, summary), ([], []))
            self.assertIn("Refresh", status)
        rows, summary, status = dashboard_data(self.reader, "water")
        self.assertEqual(len(rows), 7)
        self.assertEqual(sum(group["count"] for group in summary), 7)

    def test_empty_status_and_invalid_selection(self):
        with patch.object(self.reader, "read", return_value=[]), patch.object(
                self.reader, "rescue_summary", return_value=[]):
            self.assertEqual(dashboard_data(self.reader, "water"),
                             ([], [], "No animals match this selection."))
        self.assertEqual(dashboard_data(self.reader, {"$ne": "water"}),
                         ([], [], "Select a listed rescue specialization."))

    def test_08_original_crud_baseline(self):
        import importlib.util
        spec=importlib.util.spec_from_file_location("original_crud",ROOT/"original/CRUD_Python_Module.py")
        module=importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        original=module.AnimalShelter.__new__(module.AnimalShelter)
        original.collection=self.db.original_baseline
        self.assertTrue(original.create({"animal_id":"ORIGINAL","name":"First"}))
        self.assertEqual(original.update({"animal_id":"ORIGINAL"},{"name":"Second"}),1)
        self.assertEqual(original.read({"animal_id":"ORIGINAL"})[0]["name"],"Second")
        self.assertEqual(original.delete({"animal_id":"ORIGINAL"}),1)

    def test_09_query_plan_and_benchmark(self):
        collection=self.db.benchmark
        rows=[]
        for i in range(20000):
            row=dict(self.rows[0])
            row.pop("_id",None)
            row["animal_id"]="B"+str(i)
            row["animal_type"]="Dog" if i%100==0 else "Cat"
            rows.append(row)
        collection.insert_many(rows)
        query=rescue_query("water")
        def measure():
            plan=self.db.command("explain",{"find":"benchmark","filter":query},verbosity="executionStats")
            result=list(collection.find(query,{"_id":0,"animal_id":1}))
            samples=[]
            for _ in range(11):
                start=time.perf_counter()
                list(collection.find(query,{"_id":0,"animal_id":1}))
                samples.append((time.perf_counter()-start)*1000)
            writes=[]
            for i in range(11):
                start=time.perf_counter()
                collection.update_many({},{"$set":{"sex_upon_outcome":"Intact Male" if i%2==0 else "Intact Female"}})
                writes.append((time.perf_counter()-start)*1000)
            collection.update_many({},{"$set":{"sex_upon_outcome":"Intact Female"}})
            stats=plan["executionStats"]
            return result,{"returned":stats["nReturned"],"documents_examined":stats["totalDocsExamined"],
                "keys_examined":stats["totalKeysExamined"],"read_median_ms":statistics.median(samples),
                "indexed_field_update_median_ms":statistics.median(writes),
                "winning_plan":plan["queryPlanner"]["winningPlan"],
                "total_index_bytes":self.db.command("collStats","benchmark")["totalIndexSize"]}
        before_rows,before=measure()
        name=collection.create_index([("animal_type",1),("sex_upon_outcome",1),("breed",1),
                                      ("age_upon_outcome_in_weeks",1)],name="rescue_filter")
        after_rows,after=measure()
        self.assertEqual(sorted(x["animal_id"] for x in before_rows),sorted(x["animal_id"] for x in after_rows))
        self.assertEqual(len(after_rows),200)
        self.assertLess(after["documents_examined"],before["documents_examined"])
        # Compare transfer sizes using the same data and BSON encoding.
        from bson import BSON
        records=list(collection.find(query,{"_id":0}))
        summary=list(collection.aggregate(summary_pipeline("water")))
        report={"mongo_version":self.admin.server_info()["version"],"fixture_records":20000,
            "before":before,"after":after,"repetitions":11,"matching_records":len(records),
            "summary_rows":len(summary),"record_bson_bytes":sum(len(BSON.encode(x)) for x in records),
            "summary_bson_bytes":sum(len(BSON.encode(x)) for x in summary),
            "index_name":name,"notes":"Read and indexed-field update medians are client elapsed milliseconds. "
            "Identical 20,000-row fixture and water query. Eleven repeats after one read warm-up; "
            "fixture generation excluded. Index storage reflects collStats at measurement time."}
        (ROOT/"evidence/index_benchmark.json").write_text(json.dumps(report,indent=2))


if __name__=="__main__":
    unittest.main(verbosity=2)
