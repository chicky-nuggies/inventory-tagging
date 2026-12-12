"""Write the OpenAPI schema to a file. Usage: uv run python scripts/export_openapi.py <path>"""

import json
import sys
from pathlib import Path

from app.main import app

Path(sys.argv[1]).write_text(json.dumps(app.openapi(), indent=2) + "\n")
