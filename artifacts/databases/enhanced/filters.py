"""Approved rescue selections from the original dashboard."""
from copy import deepcopy

FILTER_QUERIES = {'water': {'animal_type': 'Dog',
           'sex_upon_outcome': 'Intact Female',
           'breed': {'$in': ['Labrador Retriever Mix',
                             'Chesapeake Bay Retriever',
                             'Newfoundland']},
           'age_upon_outcome_in_weeks': {'$gte': 26, '$lte': 156}},
 'mountain': {'animal_type': 'Dog',
              'sex_upon_outcome': 'Intact Male',
              'breed': {'$in': ['German Shepherd',
                                'Alaskan Malamute',
                                'Old English Sheepdog',
                                'Siberian Husky',
                                'Rottweiler']},
              'age_upon_outcome_in_weeks': {'$gte': 26, '$lte': 156}},
 'disaster': {'animal_type': 'Dog',
              'sex_upon_outcome': 'Intact Male',
              'breed': {'$in': ['Doberman Pinscher',
                                'German Shepherd',
                                'Golden Retriever',
                                'Bloodhound',
                                'Rottweiler']},
              'age_upon_outcome_in_weeks': {'$gte': 20, '$lte': 300}},
 'reset': {}}

def rescue_query(selection):
    if not isinstance(selection, str) or selection not in FILTER_QUERIES:
        raise ValueError("Select a listed rescue specialization.")
    return deepcopy(FILTER_QUERIES[selection])

def category(field):
    # Group missing, null, non-string and whitespace-only values as Unknown.
    return {"$let": {"vars": {"value": {"$cond": [
        {"$eq": [{"$type": "$" + field}, "string"]},
        {"$trim": {"input": "$" + field}}, ""]}},
        "in": {"$cond": [{"$eq": ["$$value", ""]}, "Unknown", "$$value"]}}}

def summary_pipeline(selection):
    return [
        {"$match": rescue_query(selection)},
        {"$group": {"_id": {"animal_type": category("animal_type"),
                            "outcome_type": category("outcome_type")},
                    "count": {"$sum": 1}}},
        {"$project": {"_id": 0, "animal_type": "$_id.animal_type",
                      "outcome_type": "$_id.outcome_type", "count": 1}},
        {"$sort": {"animal_type": 1, "outcome_type": 1}}
    ]
