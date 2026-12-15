"""Copyright (c) 2026 Edward Chalk <edward.chalk@sapientronic.ai>. MIT licence; see LICENSE.

Canonical bytes: a hole parsed and emitted again is byte-identical. The same hole set built twice, and under 8
different hash seeds, is byte-identical. Each seed runs emit_sets.py in its own process with PYTHONHASHSEED set, and
the bytes are compared.
"""
import subprocess
import sys
import unittest

import builder
import emit_sets
import support
from holeform import form

SEEDS = ["0", "1", "2", "3", "42", "1000", "65535", "4294967295"]


class SameBytes(unittest.TestCase):

    def test_parsed_and_emitted_again_is_byte_identical(self):
        holes = [form.finish(support.raw_hole(n)) for n in support.HOLE_FILES]
        holes += [form.finish(h) for h in builder.Builder(5).holes(200, builder.QUESTIONS)]
        for h in holes:
            b = form.canonical(h)
            self.assertEqual(b, form.canonical(form.parse(b)))
            self.assertEqual(h, form.parse(b))
        for name in support.SET_FILES:
            b = form.canonical(support.build_set(name, form))
            self.assertEqual(b, form.canonical(form.parse(b)))

    def test_the_same_set_built_twice_is_byte_identical(self):
        self.assertEqual(emit_sets.emit(), emit_sets.emit())

    def test_eight_hash_seeds_give_the_same_bytes(self):
        here = emit_sets.emit()
        outputs = {}
        for seed in SEEDS:
            r = subprocess.run([sys.executable, "-B", str(support.HERE / "emit_sets.py")], capture_output=True,
                               env=support.python_env(PYTHONHASHSEED=seed), cwd=str(support.ROOT), timeout=120)
            self.assertEqual(0, r.returncode, r.stderr.decode("utf-8", "replace"))
            outputs[seed] = r.stdout
        self.assertEqual(8, len(set(SEEDS)))
        first = outputs[SEEDS[0]]
        for seed in SEEDS:
            self.assertEqual(first, outputs[seed], "hash seed %s" % seed)
        self.assertEqual(first.decode("ascii").split(), [b.hex() for b in here])


if __name__ == "__main__":
    unittest.main()
