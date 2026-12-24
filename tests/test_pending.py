import unittest

from law_rag.clean.pending import pending_amendments


class PendingTest(unittest.TestCase):
    def check(self, promulgated, clause, as_of="2026-12-24"):
        text = f"부 칙 <법률 제1호, {promulgated}> 제1조(시행일) {clause} 제2조(적용례) 2030년 1월 1일부터 적용한다."
        return bool(pending_amendments(text, as_of))

    def test_split_dates(self):
        clause = "이 법은 공포 후 1년이 경과한 날부터 시행한다. 다만, 제54조의 개정규정은 공포 후 6개월이 경과한 날부터 시행한다."
        self.assertTrue(self.check("2026. 6. 9.", clause))
        self.assertFalse(self.check("2025. 6. 9.", clause))
        self.assertTrue(self.check("2026. 4. 7.", "이 법은 공포한 날부터 시행한다. 다만, 제44조의4는 2027년 1월 1일부터 시행한다."))

    def test_other_wording(self):
        self.assertTrue(self.check("2026. 10. 1.", "이 법은 공포한 날부터 6개월이 경과한 날부터 시행한다."))

    def test_unclear_and_routine(self):
        self.assertTrue(self.check("2026. 1. 2.", "이 법은 공포한 날부터 시행한다. <단서 생략>"))
        self.assertFalse(self.check("2025. 10. 1.", "이 법은 공포한 날부터 시행한다. 다만, 부칙 제7조에 따라 개정되는 법률 중 이 법 시행 전에 "
                                    "공포되었으나 시행일이 도래하지 아니한 법률을 개정한 부분은 각각 해당 법률의 시행일부터 시행한다."))


if __name__ == "__main__":
    unittest.main()
