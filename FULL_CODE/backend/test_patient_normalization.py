import unittest

from main import normalize_patient


class PatientNormalizationTests(unittest.TestCase):
    def test_zero_age_is_preserved(self):
        result = normalize_patient({"age_years": 0, "age": 12})
        self.assertEqual(result["age_years"], 0)

    def test_zero_primary_vital_is_not_replaced_by_alias(self):
        result = normalize_patient({"pulse_bpm": 0, "pulse": 100})
        self.assertEqual(result["pulse_bpm"], 0)


if __name__ == "__main__":
    unittest.main()
