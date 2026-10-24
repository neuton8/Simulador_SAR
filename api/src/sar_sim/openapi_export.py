"""Write the OpenAPI schema to a file: ``python -m sar_sim.openapi_export PATH``."""

import json
import sys
from pathlib import Path

from sar_sim.main import create_app


def main(argv: list[str] | None = None) -> None:
    """Write the sorted, indented OpenAPI JSON to the path in ``argv[0]``."""
    args = sys.argv[1:] if argv is None else argv
    if len(args) != 1:
        raise SystemExit("usage: python -m sar_sim.openapi_export OUTPUT.json")
    schema = create_app().openapi()
    Path(args[0]).write_text(json.dumps(schema, indent=2, sort_keys=True) + "\n")


if __name__ == "__main__":
    main()
