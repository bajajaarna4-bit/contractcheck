"""Sync/async HTTP contract runner, auth config, reporting, and mock server."""

from __future__ import annotations

import asyncio
import base64
import json
import threading
import urllib.error
import urllib.request
from dataclasses import dataclass
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from typing import Any

from contractcheck.spec import EndpointContract, OpenApiSpec
from contractcheck.validator import SchemaMismatch, validate_schema

_SAFE_METHODS = frozenset({"GET", "HEAD", "OPTIONS"})


@dataclass(frozen=True, slots=True)
class AuthConfig:
    """Authentication configuration for API contract checks."""

    bearer_token: str | None = None
    api_key_header: str | None = None
    api_key_value: str | None = None
    basic_user: str | None = None
    basic_password: str | None = None

    def headers(self) -> dict[str, str]:
        hdrs: dict[str, str] = {}
        if self.bearer_token:
            hdrs["Authorization"] = f"Bearer {self.bearer_token}"
        elif self.basic_user is not None and self.basic_password is not None:
            raw = f"{self.basic_user}:{self.basic_password}".encode()
            hdrs["Authorization"] = f"Basic {base64.b64encode(raw).decode('ascii')}"
        if self.api_key_header and self.api_key_value:
            hdrs[self.api_key_header] = self.api_key_value
        return hdrs


@dataclass(frozen=True, slots=True)
class EndpointResult:
    """Contract test outcome for a single endpoint."""

    method: str
    path: str
    status_code: int | None
    passed: bool
    skipped: bool
    mismatches: tuple[SchemaMismatch, ...]
    repro_command: str = ""


@dataclass(frozen=True, slots=True)
class ContractReport:
    """Aggregated contract verification report."""

    base_url: str
    results: tuple[EndpointResult, ...]

    @property
    def passed(self) -> bool:
        return all(r.passed or r.skipped for r in self.results)

    def to_json(self) -> str:
        return json.dumps(
            {
                "base_url": self.base_url,
                "passed": self.passed,
                "results": [
                    {
                        "method": r.method,
                        "path": r.path,
                        "status_code": r.status_code,
                        "passed": r.passed,
                        "skipped": r.skipped,
                        "mismatches": [m.to_dict() for m in r.mismatches],
                        "repro_command": r.repro_command,
                    }
                    for r in self.results
                ],
            },
            indent=2,
        )

    def to_terminal(self) -> str:
        lines = [f"ContractCheck Report: {self.base_url} (passed={self.passed})"]
        for r in self.results:
            state = "SKIP" if r.skipped else ("PASS" if r.passed else "FAIL")
            lines.append(f"  [{state}] {r.method} {r.path} -> HTTP {r.status_code}")
            for m in r.mismatches:
                lines.append(f"      * {m.kind} at {m.path}: {m.message}")
            if r.repro_command and not r.passed:
                lines.append(f"      repro: {r.repro_command}")
        return "\n".join(lines)


def _check_endpoint(
    base_url: str,
    ep: EndpointContract,
    spec: OpenApiSpec,
    *,
    auth: AuthConfig | None,
    allow_destructive: bool,
    flag_unexpected_fields: bool,
    timeout_s: float,
) -> EndpointResult:
    if not allow_destructive and ep.method not in _SAFE_METHODS:
        return EndpointResult(
            method=ep.method,
            path=ep.path,
            status_code=None,
            passed=True,
            skipped=True,
            mismatches=(),
        )

    url = f"{base_url.rstrip('/')}{ep.path}"
    req = urllib.request.Request(url, method=ep.method)
    if auth is not None:
        for k, v in auth.headers().items():
            req.add_header(k, v)

    status_code: int | None = None
    body_bytes = b""
    try:
        with urllib.request.urlopen(req, timeout=timeout_s) as resp:
            status_code = int(resp.status)
            body_bytes = resp.read()
    except urllib.error.HTTPError as err:
        status_code = int(err.code)
        body_bytes = err.read()
    except Exception as exc:
        return EndpointResult(
            method=ep.method,
            path=ep.path,
            status_code=None,
            passed=False,
            skipped=False,
            mismatches=(SchemaMismatch("request_error", "$", str(exc)),),
            repro_command=f"curl -X {ep.method} {url}",
        )

    mismatches: list[SchemaMismatch] = []
    status_key = str(status_code)
    resp_spec = ep.responses.get(status_key) or ep.responses.get("default")
    if resp_spec is None:
        mismatches.append(
            SchemaMismatch(
                "unexpected_status",
                "$",
                f"Status {status_code} not declared in OpenAPI responses "
                f"{list(ep.responses.keys())}",
            )
        )
    else:
        json_content = resp_spec.get("content", {}).get("application/json", {})
        schema = json_content.get("schema")
        if isinstance(schema, dict):
            try:
                parsed = json.loads(body_bytes.decode("utf-8"))
            except Exception as exc:
                mismatches.append(
                    SchemaMismatch("invalid_json", "$", f"Response is not valid JSON: {exc}")
                )
            else:
                mismatches.extend(
                    validate_schema(
                        parsed,
                        schema,
                        spec,
                        flag_unexpected_fields=flag_unexpected_fields,
                    )
                )

    return EndpointResult(
        method=ep.method,
        path=ep.path,
        status_code=status_code,
        passed=len(mismatches) == 0,
        skipped=False,
        mismatches=tuple(mismatches),
        repro_command=f"curl -X {ep.method} {url}",
    )


def run_contract_checks(
    base_url: str,
    spec: OpenApiSpec,
    *,
    auth: AuthConfig | None = None,
    allow_destructive: bool = False,
    flag_unexpected_fields: bool = True,
    timeout_s: float = 5.0,
) -> ContractReport:
    """Synchronously verify all endpoints in `spec` against `base_url`."""
    results = tuple(
        _check_endpoint(
            base_url,
            ep,
            spec,
            auth=auth,
            allow_destructive=allow_destructive,
            flag_unexpected_fields=flag_unexpected_fields,
            timeout_s=timeout_s,
        )
        for ep in spec.endpoints
    )
    return ContractReport(base_url=base_url, results=results)


async def run_contract_checks_async(
    base_url: str,
    spec: OpenApiSpec,
    *,
    auth: AuthConfig | None = None,
    allow_destructive: bool = False,
    flag_unexpected_fields: bool = True,
    timeout_s: float = 5.0,
) -> ContractReport:
    """Concurrently verify all endpoints in `spec` against `base_url` using asyncio."""
    tasks = [
        asyncio.to_thread(
            _check_endpoint,
            base_url,
            ep,
            spec,
            auth=auth,
            allow_destructive=allow_destructive,
            flag_unexpected_fields=flag_unexpected_fields,
            timeout_s=timeout_s,
        )
        for ep in spec.endpoints
    ]
    results = tuple(await asyncio.gather(*tasks))
    return ContractReport(base_url=base_url, results=results)


def assert_contract_clean(report: ContractReport) -> None:
    """Pytest helper asserting that no contract mismatches occurred."""
    assert report.passed, report.to_terminal()


class MockApiServer:
    """Lightweight local HTTP server mapping `(method, path)` to `(status, json_body)`."""

    def __init__(self, routes: dict[tuple[str, str], tuple[int, Any]]) -> None:
        self._routes = routes
        self._server: ThreadingHTTPServer | None = None
        self._thread: threading.Thread | None = None

    @property
    def base_url(self) -> str:
        assert self._server is not None
        host, port = self._server.server_address[:2]
        return f"http://{host!s}:{port}"

    def start(self) -> MockApiServer:
        routes = self._routes

        class _Handler(BaseHTTPRequestHandler):
            def _handle(self, method: str) -> None:
                key = (method, self.path)
                status, body = routes.get(key, (404, {"error": "not found"}))
                raw = json.dumps(body).encode("utf-8")
                self.send_response(status)
                self.send_header("Content-Type", "application/json")
                self.send_header("Content-Length", str(len(raw)))
                self.end_headers()
                self.wfile.write(raw)

            def do_GET(self) -> None:
                self._handle("GET")

            def do_POST(self) -> None:
                self._handle("POST")

            def log_message(self, format: str, *args: Any) -> None:
                return

        self._server = ThreadingHTTPServer(("127.0.0.1", 0), _Handler)
        self._thread = threading.Thread(target=self._server.serve_forever, daemon=True)
        self._thread.start()
        return self

    def stop(self) -> None:
        if self._server is not None:
            self._server.shutdown()
            self._server.server_close()
            self._server = None

    def __enter__(self) -> MockApiServer:
        return self.start()

    def __exit__(self, *_: object) -> None:
        self.stop()
