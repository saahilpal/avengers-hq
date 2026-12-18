from __future__ import annotations

import sys
import unittest

from workrig.doctor import probe_command
from workrig.runner import parse_usage


class DoctorTests(unittest.TestCase):
    def test_probe_classifies_ok_and_hung(self) -> None:
        ok = probe_command([sys.executable, "-c", "print('1')"], 2)
        self.assertEqual(ok["status"], "ok")
        hung = probe_command([sys.executable, "-c", "import time; time.sleep(5)"], 0.05)
        self.assertEqual(hung["status"], "hung")
        self.assertEqual(parse_usage("", "tokens used\n4,816"), {"total_tokens": 4816})


if __name__ == "__main__":
    unittest.main()
