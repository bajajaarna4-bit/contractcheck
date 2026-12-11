# Changelog

All notable changes to this project will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [0.1.0] - 2026-12-11

### Added
- OpenAPI 3.x JSON specification loader with internal `$ref` resolution and cycle detection.
- Schema validator checking status codes, Content-Type headers, missing required fields, type mismatches, unexpected fields, string formats (`email`, `uuid`, `date`, `date-time`, `uri`, `ipv4`, `ipv6`), enums, numeric/string/array constraints, and `allOf`/`oneOf`/`anyOf` composition.
- Safe non-destructive HTTP method gating (`GET`, `HEAD`, `OPTIONS` by default; `allow_destructive=True` opt-in).
- Authentication configuration for Bearer tokens, API keys (header or query), and HTTP Basic auth.
- Terminal and JSON report formatters.
- `assert_contract_consistent` pytest helper.
- Built-in `MockAPIServer` using stdlib `http.server` in a background thread for end-to-end testing.
- CLI entrypoint (`contractcheck check ...`).
