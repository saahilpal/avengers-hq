from __future__ import annotations

import unittest

from workrig.panel import dashboard_html


class PanelTests(unittest.TestCase):
    def test_dashboard_is_single_file_read_only_client(self) -> None:
        page = dashboard_html()
        self.assertIn("/api/state", page)
        self.assertIn("setInterval", page)
        self.assertNotIn("POST", page)


if __name__ == "__main__":
    unittest.main()
