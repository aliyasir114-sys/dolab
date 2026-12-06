# packages/api-client

Types for the DOLAB API, generated from the contract `services/api/openapi.json` (step E, notice #108).

| File | What |
|---|---|
| `generate.py` | The generator: plain Python, no packages |
| `typescript/schema.ts` | A type for every schema, and `Paths` (body, query and answer of every operation) |
| `dart/` | Dart package `dolab_api`: a class for every object schema, with `fromJson` and `toJson`, for the Android app (step G). Checked with `dart analyze` and `dart test` |

**Never edit a generated file.** After a deliberate change to the API:

1. Update the contract: `cd services/api && DOLAB_OPENAPI_WRITE=1 pytest tests/test_openapi_contract.py`
2. Regenerate: `python packages/api-client/generate.py`
3. Commit both.

CI fails if the contract does not match the server (`services/api/tests/test_openapi_contract.py`), or if a generated file does not match the contract (`.github/workflows/api-client.yml`).

