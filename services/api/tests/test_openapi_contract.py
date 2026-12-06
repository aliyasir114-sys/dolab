"""The API contract is the file services/api/openapi.json (plan §7, step E; notice #108).

It must match what the server publishes, byte for byte: a change to the API that is not written
into the file fails here, so the clients generated from it (packages/api-client) never follow a
contract the server no longer keeps. To update the file after a deliberate change:

    DOLAB_OPENAPI_WRITE=1 pytest tests/test_openapi_contract.py

With DOLAB_OPENAPI_OUT=<path> the generated contract is also written there (CI keeps it as an
artifact, to update the file from an environment without FastAPI).
"""
import json
import os
from pathlib import Path

from app.main import app

CONTRACT = Path(__file__).resolve().parent.parent / "openapi.json"


def render() -> str:
    return json.dumps(app.openapi(), indent=2, sort_keys=True, ensure_ascii=False) + "\n"


def test_the_contract_file_is_what_the_server_publishes():
    current = render()
    if out := os.environ.get("DOLAB_OPENAPI_OUT"):
        Path(out).write_text(current, encoding="utf-8")
    if os.environ.get("DOLAB_OPENAPI_WRITE") == "1":
        CONTRACT.write_text(current, encoding="utf-8")
    assert CONTRACT.exists(), "services/api/openapi.json is missing: see this file's docstring"
    assert CONTRACT.read_text(encoding="utf-8") == current, (
        "the API changed but services/api/openapi.json did not: see this file's docstring")


def test_every_path_is_under_v1_but_the_health_check():
    # /health is for the load balancer and the deploy gate (step H), not a client.
    assert [path for path in app.openapi()["paths"] if not path.startswith("/v1/")] == ["/health"]
