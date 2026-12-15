"""Copyright (c) 2026 Edward Chalk <edward.chalk@sapientronic.ai>. MIT licence; see LICENSE.

Same bytes from find.py. Every result of find.py is the same bytes on a second run and under eight hash seeds. Each
seed runs emit_find.py in its own process with PYTHONHASHSEED set, and the bytes are compared.
"""
import subprocess
import sys
import unittest

import emit_find
import support

SEEDS = ["0", "1", "2", "3", "42", "1000", "65535", "4294967295"]


class SameBytes(unittest.TestCase):

    def test_a_second_run_gives_the_same_bytes(self):
        first = emit_find.emit()
        self.assertGreater(len(first), 200)
        self.assertEqual(first, emit_find.emit())

    def test_eight_hash_seeds_give_the_same_bytes(self):
        here = [b.hex() for b in emit_find.emit()]
        outputs = {}
        for seed in SEEDS:
            r = subprocess.run([sys.executable, "-B", str(support.HERE / "emit_find.py")], capture_output=True,
                               env=support.python_env(PYTHONHASHSEED=seed), cwd=str(support.ROOT), timeout=300)
            self.assertEqual(0, r.returncode, r.stderr.decode("utf-8", "replace"))
            outputs[seed] = r.stdout.decode("ascii").split()
        for seed in SEEDS:
            self.assertEqual(here, outputs[seed], "hash seed %s" % seed)


if __name__ == "__main__":
    unittest.main()
