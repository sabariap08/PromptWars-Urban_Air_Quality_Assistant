import json
import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[2]
FRONTEND_ROOT = PROJECT_ROOT / "frontend"
sys.path.insert(0, str(PROJECT_ROOT / "backend"))

from app.main import app


def open_objects(node: object) -> None:
    if isinstance(node, list):
        for item in node:
            open_objects(item)
    elif isinstance(node, dict):
        if node.get("type") == "object" and "properties" not in node:
            node.setdefault("additionalProperties", True)
        for value in node.values():
            open_objects(value)


def main() -> None:
    schema = app.openapi()
    open_objects(schema)
    target = FRONTEND_ROOT / "scripts" / "openapi.json"
    target.write_text(json.dumps(schema, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    print(f"Wrote {target.relative_to(FRONTEND_ROOT)}")


if __name__ == "__main__":
    main()
