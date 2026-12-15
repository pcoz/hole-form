"""Copyright (c) 2026 Edward Chalk <edward.chalk@sapientronic.ai>. MIT licence; see LICENSE.

Write holeform/schema/hole-1.schema.json from the field tables of holeform/form.py. Usage: write_schema.py
A test (tests/test_schema_file.py) fails whenever the file differs from what form.py makes.
"""
import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from holeform import form  # noqa: E402

out = ROOT / "holeform" / "schema" / "hole-1.schema.json"
out.write_bytes(form.schema_bytes())
print("wrote", out.relative_to(ROOT).as_posix(), len(form.schema_bytes()), "bytes")
