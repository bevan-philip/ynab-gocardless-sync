import runpy
from pathlib import Path

import pytest

ROOT = Path(__file__).parent.parent
SCRIPT = runpy.run_path(str(ROOT / "scripts" / "generate_clients.py"))


def python_files(directory):
    return {str(p.relative_to(directory)): p.read_text() for p in directory.rglob("*.py")}


@pytest.mark.parametrize("api", SCRIPT["APIS"], ids=lambda api: api.package)
def test_generated_client_matches_the_schema(api, tmp_path):
    fresh = tmp_path / api.package

    SCRIPT["generate"](api, fresh)

    # If this fails, run scripts/generate_clients.py and commit the result
    assert python_files(ROOT / "ynab_sync" / api.package) == python_files(fresh)
