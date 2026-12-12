# CS 499 Milestone Four

The enhanced CS 340 animal shelter module adds MongoDB reporting to the rescue
dashboard. The original module, redacted notebook, and extracted dashboard code
are in `original/`. Enhanced code is in `enhanced/`.

## Install and run

Use Python 3.12 and an authenticated MongoDB server. From this folder:

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe enhanced/setup_demo.py
```

The setup script prompts for an administrator URI and new reporting credentials.
It creates only a previously unused database beginning with `cs499_demo`.
It imports the 15 fictional fixture records, creates the candidate index, and
creates a user with the database's built-in read role. If setup fails partway,
inspect the new demo database and complete provisioning or select a new name.
It refuses to overwrite an existing database.

Set the connection variables in the same PowerShell session:

```powershell
$env:MONGO_HOST = '127.0.0.1'
$env:MONGO_PORT = '27017'
$env:MONGO_DATABASE = 'cs499_demo'
$env:MONGO_COLLECTION = 'animals'
$env:MONGO_AUTH_SOURCE = 'cs499_demo'
$env:MONGO_USERNAME = Read-Host 'Reporting username'
$credential = Get-Credential -UserName $env:MONGO_USERNAME
$env:MONGO_PASSWORD = $credential.GetNetworkCredential().Password
$env:MONGO_TLS = 'false'
.\.venv\Scripts\python.exe enhanced/dashboard.py
```

Open http://127.0.0.1:8050. Local MongoDB examples use loopback. For a remote
deployment, use TLS and the appropriate authentication database. Do not commit
credentials. The dashboard uses a read-only application connection. The server
role independently enforces read-only access.

Choose Water Rescue to see four Dog/Adoption records and three Dog/Unknown
records in the summary. The matching animal table contains seven records.
Mountain and Disaster each match one fixture record. All Animals totals 15.
Table sorting, filtering, the breed chart, and selected-animal map remain
available. The database summary follows the rescue selection. It is independent
of client-side table filtering. The application runs as standalone Dash instead
of an inline JupyterDash notebook.

## Database enhancement

`filters.py` copies the original rescue predicates. Only one of four string
selections can enter the reporting path. Unknown values and operator objects
are rejected. A new query is copied per request.

The pipeline executes `$match`, `$group`, `$project`, and `$sort`.
It groups by animal type and outcome. Missing, null, non-string and blank or
whitespace-only category values become Unknown. Whitespace around category
strings is trimmed for grouping. A count is calculated by MongoDB.

The candidate index is:
```text
animal_type, sex_upon_outcome, breed, age_upon_outcome_in_weeks
```

It supports the equality fields, breed choices and age range used by the rescue
filters. All Animals has no selective match predicate, so it can still scan the
collection. Read `evidence/index_benchmark.json` for actual execution plans,
document/key counts, elapsed timing medians, and measured index storage.
The write measurement updates an indexed field across the same fixture.
It includes command and network latency and reflects this synthetic workload.

The summary transfers grouped results. The existing animal table still fetches
all matching projected documents for client-side paging. Those records continue
to contribute network and client-memory costs. Summary and table queries are
separate reads, so concurrent database changes can produce momentary differences.
This milestone uses a static fixture and makes no snapshot-consistency claim.

## CRUD compatibility and safety

The original username/password constructor and create/read/update/delete method
names remain available. Successful CRUD calls retain boolean, list and numeric
return types. Database failures now raise a sanitized `DatabaseUnavailable`
exception so a failure can be distinguished from zero matches.

Destructive queries require a nonempty dictionary of scalar equalities.
Empty selectors, operators, nested query values, null selectors and dotted keys
are rejected. Updates use `$set` on validated top-level fields. These guards
reduce accidental collection-wide writes; several records can still share an
equality value. Use a unique identifier when targeting one record.

The reusable read method accepts trusted application queries for compatibility.
The dashboard creates queries solely from the approved rescue selections.
The reporting account cannot create, update or delete records, even through a
direct driver call. Map coordinates must be numeric, finite and within latitude
and longitude ranges. Invalid selections and database failures clear displayed
results and show a safe status. Zero matches remains a successful empty result.

## Reproduce verification

Set `TEST_MONGO_URI` to an administrator connection for an isolated local server:

```powershell
$env:TEST_MONGO_URI = Read-Host 'Test administrator MongoDB URI'
.\.venv\Scripts\python.exe tests/verify_database.py
```

The test script creates a uniquely named test database and a temporary reporting
user. It removes both in its final cleanup. Use a local test server because the
benchmark inserts 20,000 synthetic records and measures updates to those records.
No AAC production dataset is required.

Tests cover manually checked summaries, all rescue filters, age boundaries,
missing/blank categories, rejected selection objects, server-enforced permissions,
CRUD compatibility, broad-write guards, empty results, sanitized errors, map
coordinates, HTTP layout and the actual Dash callback endpoint. Browser map tile
rendering depends on internet access and was not part of the automated checks.

## Original artifacts and acknowledgment

The three files in `original/` are preserved byte for byte from the supplied
review workspace. The notebook had already been credential-redacted. Its
referenced logo asset was unavailable in the supplied workspace; the enhanced
application uses a text heading and needs no logo file. Original notebook
execution also requires its former JupyterDash environment and a configured
database. Enhanced execution and tests use the documented standalone environment.

OpenAI ChatGPT assisted with implementation, testing, analysis and documentation.
The narrative and acknowledgment accompany the technical ZIP.

## Technical references

- MongoDB aggregation pipeline documentation  
  https://www.mongodb.com/docs/manual/core/aggregation-pipeline/
- MongoDB query plan interpretation  
  https://www.mongodb.com/docs/manual/tutorial/analyze-query-plan/
- MongoDB built-in roles  
  https://www.mongodb.com/docs/manual/reference/built-in-roles/

## Final review, December 12, 2026

The final suite has 11 tests. A successful empty selection has its own message. If the two reads return different totals, the dashboard hides both sets of results until the user refreshes. This check does not establish snapshot consistency for changes that preserve counts. The final run used a synthetic benchmark and the 15 animal fixture.
