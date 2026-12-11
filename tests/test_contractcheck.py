"""Unit and integration tests for ContractCheck."""

import asyncio
import json
from pathlib import Path

from contractcheck import (
    AuthConfig,
    MockApiServer,
    assert_contract_clean,
    load_spec,
    run_contract_checks,
    run_contract_checks_async,
)
from contractcheck.cli import main as cli_main

SPEC = {
    "openapi": "3.0.3",
    "info": {"title": "Demo", "version": "1.0.0"},
    "components": {
        "schemas": {
            "User": {
                "type": "object",
                "required": ["id", "email"],
                "properties": {
                    "id": {"type": "integer"},
                    "email": {"type": "string", "format": "email"},
                },
            }
        }
    },
    "paths": {
        "/users": {
            "get": {
                "responses": {
                    "200": {
                        "content": {
                            "application/json": {"schema": {"$ref": "#/components/schemas/User"}}
                        }
                    }
                }
            },
            "post": {
                "responses": {
                    "201": {"content": {"application/json": {"schema": {"type": "object"}}}}
                }
            },
        }
    },
}


def test_clean_and_inconsistent_mock_api(tmp_path: Path) -> None:
    spec_file = tmp_path / "openapi.json"
    spec_file.write_text(json.dumps(SPEC), encoding="utf-8")
    spec = load_spec(spec_file)

    with MockApiServer({("GET", "/users"): (200, {"id": 1, "email": "a@b.com"})}) as srv:
        rep = run_contract_checks(srv.base_url, spec, auth=AuthConfig(bearer_token="tok"))
        assert_contract_clean(rep)
        assert rep.results[1].skipped is True  # POST skipped safely
        assert cli_main([str(spec_file), srv.base_url]) == 0

    with MockApiServer({("GET", "/users"): (200, {"id": True, "unexpected": 1})}) as bad_srv:
        rep = asyncio.run(run_contract_checks_async(bad_srv.base_url, spec))
        assert rep.passed is False
        kinds = {m.kind for m in rep.results[0].mismatches}
        assert kinds == {"type_mismatch", "missing_field", "unexpected_field"}
