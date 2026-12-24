import unittest

from law_rag.collect.law_history import dates


class LawHistoryTest(unittest.TestCase):
    def test_dates(self):
        text = "---\n제목: 법\n공포일자: '2025-10-01'\n시행일자: 2026-01-02\n---\n시행일자: 1900-01-01\n"
        self.assertEqual(dates(text), ("2025-10-01", "2026-01-02"))
        self.assertEqual(dates("---\n제목: 법\n---\n시행일자: 1900-01-01\n"), ("", ""))
