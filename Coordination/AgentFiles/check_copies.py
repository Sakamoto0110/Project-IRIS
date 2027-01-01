"""Verify a recovered offline tree without importing or running any of its projects."""
import argparse
import json
from pathlib import Path
import sys

from asset_checks import AssetChecks


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("parent", type=Path, help="The common parent of the public projects")
    args = parser.parse_args()
    try:
        data = json.loads(Path(__file__).with_name("receivers.json").read_text(encoding="utf-8"))
        checks = AssetChecks(data["registry"], data["projects"], data["edges"])
        checks.verify(args.parent, "vdr")
        checks.verify(args.parent)
    except (OSError, ValueError, KeyError, TypeError) as exc:
        print(f"Review required: {exc}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
