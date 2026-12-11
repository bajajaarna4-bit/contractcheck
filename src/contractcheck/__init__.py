"""ContractCheck: Zero-dependency OpenAPI 3.x API contract consistency tester."""

from contractcheck.runner import (
    AuthConfig,
    ContractReport,
    EndpointResult,
    MockApiServer,
    assert_contract_clean,
    run_contract_checks,
    run_contract_checks_async,
)
from contractcheck.spec import EndpointContract, OpenApiSpec, load_spec
from contractcheck.validator import SchemaMismatch, validate_schema

__all__ = [
    "AuthConfig",
    "ContractReport",
    "EndpointContract",
    "EndpointResult",
    "MockApiServer",
    "OpenApiSpec",
    "SchemaMismatch",
    "assert_contract_clean",
    "load_spec",
    "run_contract_checks",
    "run_contract_checks_async",
    "validate_schema",
]

__version__ = "0.1.0"
