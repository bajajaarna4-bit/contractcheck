# ContractCheck

**Zero-dependency OpenAPI 3.x API contract consistency tester for Python 3.11+.**

> **PyPI Name**: `contractcheck` is available on PyPI (404 at creation time).

## Features

- OpenAPI 3.x JSON parser with `$ref` schema resolution
- Detects missing required fields, type mismatches (including `bool` vs `int`), unexpected response fields, invalid formats (`email`, `uuid`, `date-time`), and undeclared HTTP status codes
- Safe-by-default non-destructive method gating (`GET`/`HEAD`/`OPTIONS` unless `allow_destructive=True`)
- Sync & `asyncio` runners, `AuthConfig`, `MockApiServer`, `pytest` helper, JSON & terminal reports, and CLI

## Installation

```bash
pip install -e ".[dev]"
```

## License

MIT — see [LICENSE](LICENSE).
