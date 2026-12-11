"""JSON Schema response validator detecting missing, mistyped, and unexpected fields."""

from __future__ import annotations

import re
import uuid
from dataclasses import dataclass
from datetime import datetime
from typing import Any

from contractcheck.spec import OpenApiSpec

_EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")


@dataclass(frozen=True, slots=True)
class SchemaMismatch:
    """Single contract inconsistency found in a response payload."""

    kind: str
    path: str
    message: str

    def to_dict(self) -> dict[str, str]:
        return {"kind": self.kind, "path": self.path, "message": self.message}


def _matches_type(value: Any, expected: str) -> bool:
    if expected == "string":
        return isinstance(value, str)
    if expected == "integer":
        return isinstance(value, int) and not isinstance(value, bool)
    if expected == "number":
        return isinstance(value, (int, float)) and not isinstance(value, bool)
    if expected == "boolean":
        return isinstance(value, bool)
    if expected == "array":
        return isinstance(value, list)
    if expected == "object":
        return isinstance(value, dict)
    if expected == "null":
        return value is None
    return True


def _check_format(value: str, fmt: str, path: str) -> SchemaMismatch | None:
    if fmt == "email" and not _EMAIL_RE.match(value):
        return SchemaMismatch("invalid_format", path, f"Expected email, got {value!r}")
    if fmt == "uuid":
        try:
            uuid.UUID(value)
        except ValueError:
            return SchemaMismatch("invalid_format", path, f"Expected UUID, got {value!r}")
    if fmt == "date-time":
        try:
            datetime.fromisoformat(value.replace("Z", "+00:00"))
        except ValueError:
            return SchemaMismatch("invalid_format", path, f"Expected ISO date-time, got {value!r}")
    return None


def validate_schema(
    value: Any,
    schema: dict[str, Any],
    spec: OpenApiSpec,
    *,
    path: str = "$",
    flag_unexpected_fields: bool = True,
) -> list[SchemaMismatch]:
    """Validate `value` against an OpenAPI 3.x JSON schema."""
    resolved = spec.resolve_ref(schema)
    mismatches: list[SchemaMismatch] = []

    expected_type = resolved.get("type")
    if isinstance(expected_type, str) and not _matches_type(value, expected_type):
        mismatches.append(
            SchemaMismatch(
                "type_mismatch",
                path,
                f"Expected {expected_type}, got {type(value).__name__}",
            )
        )
        return mismatches

    if "enum" in resolved and value not in resolved["enum"]:
        mismatches.append(
            SchemaMismatch("enum_mismatch", path, f"Value {value!r} not in {resolved['enum']!r}")
        )

    if (
        isinstance(value, str)
        and isinstance(resolved.get("format"), str)
        and (err := _check_format(value, str(resolved["format"]), path))
    ):
        mismatches.append(err)

    if isinstance(value, dict):
        props: dict[str, Any] = resolved.get("properties", {})
        for req in resolved.get("required", ()):
            if req not in value:
                mismatches.append(
                    SchemaMismatch("missing_field", f"{path}.{req}", f"Missing required '{req}'")
                )
        for key, item in value.items():
            if key in props:
                mismatches.extend(
                    validate_schema(
                        item,
                        props[key],
                        spec,
                        path=f"{path}.{key}",
                        flag_unexpected_fields=flag_unexpected_fields,
                    )
                )
            elif flag_unexpected_fields or resolved.get("additionalProperties") is False:
                mismatches.append(
                    SchemaMismatch(
                        "unexpected_field",
                        f"{path}.{key}",
                        f"Unexpected field '{key}' not in schema",
                    )
                )

    elif isinstance(value, list) and "items" in resolved:
        item_schema = resolved["items"]
        for idx, item in enumerate(value):
            mismatches.extend(
                validate_schema(
                    item,
                    item_schema,
                    spec,
                    path=f"{path}[{idx}]",
                    flag_unexpected_fields=flag_unexpected_fields,
                )
            )

    return mismatches
