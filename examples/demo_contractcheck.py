"""Runnable demo: test an intentionally inconsistent mock API against its OpenAPI 3.x spec."""

from __future__ import annotations

from contractcheck import MockApiServer, load_spec, run_contract_checks

SPEC = {
    "openapi": "3.0.3",
    "info": {"title": "Users API", "version": "1.0.0"},
    "paths": {
        "/users/1": {
            "get": {
                "responses": {
                    "200": {
                        "content": {
                            "application/json": {
                                "schema": {
                                    "type": "object",
                                    "required": ["id", "email"],
                                    "properties": {
                                        "id": {"type": "integer"},
                                        "email": {"type": "string", "format": "email"},
                                    },
                                }
                            }
                        }
                    }
                }
            }
        }
    },
}


def main() -> None:
    spec = load_spec(SPEC)
    with MockApiServer({("GET", "/users/1"): (200, {"id": "not-an-int", "extra": True})}) as srv:
        report = run_contract_checks(srv.base_url, spec)
        print(report.to_terminal())


if __name__ == "__main__":
    main()
