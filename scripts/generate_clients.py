"""Regenerate the API clients from the vendored OpenAPI schemas.

    uv run scripts/generate_clients.py

To pick up a new API version, replace the file in schema/ with the current one
first. To call another endpoint, add its operationId below. Never edit the
generated packages by hand.
"""

import json
import shutil
import subprocess
import tempfile
from dataclasses import dataclass
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parent.parent
REF_PREFIX = "#/components/schemas/"


@dataclass(frozen=True)
class Api:
    schema: str
    package: str
    # Generating everything gives hundreds of files; keep only what we call.
    operations: frozenset[str]


APIS = [
    # https://api.ynab.com
    Api(
        schema="ynab-openapi.json",
        package="ynab_api",
        operations=frozenset(
            {
                "createTransaction",
                "deleteTransaction",
                "getPlanSettingsById",
                "getTransactionsByAccount",
                "updateTransactions",
            }
        ),
    ),
    # https://bankaccountdata.gocardless.com/api/v2/swagger.json
    Api(
        schema="gocardless-openapi.json",
        package="gocardless_api",
        operations=frozenset(
            {
                "Obtain new access/refresh token pair",
                "retrieve all supported Institutions in a given country",
                "Create requisition",
                "requisition by id",
                "retrieve account metadata",
                "retrieve account details",
                "retrieve account balances",
                "retrieve account transactions",
            }
        ),
    ),
]


def referenced_schemas(node: object) -> set[str]:
    """Names of the component schemas referenced directly by a schema node."""
    found: set[str] = set()
    if isinstance(node, list):
        for item in node:
            found |= referenced_schemas(item)
    elif isinstance(node, dict):
        for value in node.values():
            found |= referenced_schemas(value)
        ref = node.get("$ref")
        if isinstance(ref, str) and ref.startswith(REF_PREFIX):
            found.add(ref.removeprefix(REF_PREFIX))
    return found


def prune_operation(operation: dict[str, Any]) -> dict[str, Any]:
    """Keep JSON bodies and successful responses.

    The generated code picks the last body type it is offered, not the first.
    It also raises KeyError on an error whose body differs from the schema, and
    both APIs have some, so callers read errors from the raw response instead.
    """
    operation = {**operation}
    operation["responses"] = {c: r for c, r in operation["responses"].items() if c.startswith("2")}
    if body := operation.get("requestBody"):
        content = {"application/json": body["content"]["application/json"]}
        operation["requestBody"] = {**body, "content": content}
    return operation


def prune(spec: dict[str, Any], operations: frozenset[str]) -> dict[str, Any]:
    """Drop every other operation, and the schemas only they used."""
    paths = {}
    for path, methods in spec["paths"].items():
        kept = {m: prune_operation(op) for m, op in methods.items() if op["operationId"] in operations}
        if kept:
            paths[path] = kept

    found = {op["operationId"] for methods in paths.values() for op in methods.values()}
    if missing := operations - found:
        raise SystemExit(f"Not in the schema: {', '.join(sorted(missing))}")

    schemas = spec["components"]["schemas"]
    keep, queue = set(), referenced_schemas(paths)
    while queue:
        name = queue.pop()
        keep.add(name)
        queue |= referenced_schemas(schemas[name]) - keep

    components = {**spec["components"], "schemas": {n: s for n, s in schemas.items() if n in keep}}
    return {**spec, "paths": paths, "components": components}


def generate(api: Api, output: Path) -> None:
    spec = json.loads((ROOT / "schema" / api.schema).read_text())
    with tempfile.TemporaryDirectory() as tmp:
        pruned = Path(tmp) / "openapi.json"
        pruned.write_text(json.dumps(prune(spec, api.operations)))
        # The generator formats its output with ruff. Do that outside the project,
        # so that the project's ruff settings do not apply to generated code.
        client = Path(tmp) / api.package
        subprocess.run(
            [
                "openapi-python-client",
                "generate",
                "--path",
                str(pruned),
                "--output-path",
                str(client),
                "--meta",
                "none",
            ],
            check=True,
        )
        shutil.rmtree(client / ".ruff_cache", ignore_errors=True)
        shutil.rmtree(output, ignore_errors=True)
        shutil.move(client, output)


if __name__ == "__main__":
    for api in APIS:
        generate(api, ROOT / "ynab_sync" / api.package)
