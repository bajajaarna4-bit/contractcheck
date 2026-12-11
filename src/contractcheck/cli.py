"""CLI entrypoint for ContractCheck."""

from __future__ import annotations

import argparse
import sys
from collections.abc import Sequence

from contractcheck.runner import run_contract_checks
from contractcheck.spec import load_spec


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="contractcheck", description="OpenAPI contract tester")
    parser.add_argument("spec", help="Path to OpenAPI 3.x JSON spec")
    parser.add_argument("base_url", help="Target API base URL")
    parser.add_argument("--allow-destructive", action="store_true")
    parser.add_argument("--json", action="store_true")
    args = parser.parse_args(argv)

    spec = load_spec(args.spec)
    report = run_contract_checks(
        args.base_url,
        spec,
        allow_destructive=args.allow_destructive,
    )
    print(report.to_json() if args.json else report.to_terminal())
    return 0 if report.passed else 1


if __name__ == "__main__":
    sys.exit(main())
