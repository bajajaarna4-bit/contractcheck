"""OpenAPI 3.x specification parser and $ref schema resolver."""

from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path
from typing import Any


@dataclass(frozen=True, slots=True)
class EndpointContract:
    """Normalized OpenAPI 3.x operation contract."""

    method: str
    path: str
    operation_id: str
    responses: dict[str, dict[str, Any]]


@dataclass(frozen=True, slots=True)
class OpenApiSpec:
    """Parsed OpenAPI 3.x specification."""

    title: str
    version: str
    raw: dict[str, Any]
    endpoints: tuple[EndpointContract, ...]

    def resolve_ref(self, schema: dict[str, Any]) -> dict[str, Any]:
        """Resolve local `#/components/schemas/...` JSON references."""
        cur = schema
        seen: set[str] = set()
        while "$ref" in cur:
            ref = str(cur["$ref"])
            if ref in seen or not ref.startswith("#/"):
                break
            seen.add(ref)
            node: Any = self.raw
            for part in ref[2:].split("/"):
                node = node[part]
            cur = dict(node)
        return cur


def load_spec(source: str | Path | dict[str, Any]) -> OpenApiSpec:
    """Load an OpenAPI 3.x spec from a JSON file path or dictionary."""
    if isinstance(source, (str, Path)):
        raw = json.loads(Path(source).read_text(encoding="utf-8"))
    else:
        raw = dict(source)

    info = raw.get("info", {})
    endpoints: list[EndpointContract] = []
    for path, path_item in raw.get("paths", {}).items():
        if not isinstance(path_item, dict):
            continue
        for method, op in path_item.items():
            if method.lower() not in {"get", "post", "put", "patch", "delete", "head", "options"}:
                continue
            if not isinstance(op, dict):
                continue
            endpoints.append(
                EndpointContract(
                    method=method.upper(),
                    path=str(path),
                    operation_id=str(op.get("operationId", f"{method}_{path}")),
                    responses=dict(op.get("responses", {})),
                )
            )
    return OpenApiSpec(
        title=str(info.get("title", "API")),
        version=str(info.get("version", "0.0.0")),
        raw=raw,
        endpoints=tuple(endpoints),
    )
