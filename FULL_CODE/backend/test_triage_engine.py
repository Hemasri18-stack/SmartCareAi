import unittest
from unittest.mock import patch

from triage_engine import assess_payload, number, resolve_age


class TriageEngineSafetyTests(unittest.TestCase):
    def test_level1_low_spo2_is_hard_override(self):
        result = assess_payload({
            "age_years": 40,
            "sex": "M",
            "chief_complaint": "breathing difficulty",
            "spo2_pct": 84,
        })
        self.assertEqual(result["triage_level"], 1)
        self.assertEqual(result["department"], "Emergency/Casualty")
        self.assertIn("SpO2 below 85%", result["override_reasons"])

    def test_level1_spo2_below_90_with_distress(self):
        result = assess_payload({
            "age_years": 40,
            "chief_complaint": "difficulty breathing",
            "spo2_pct": 89,
        })
        self.assertEqual(result["triage_level"], 1)
        self.assertIn(
            "SpO2 below 90% with severe respiratory distress",
            result["override_reasons"],
        )

    def test_implausible_spo2_escalates_for_manual_verification(self):
        result = assess_payload({
            "age_years": 40,
            "chief_complaint": "cough",
            "spo2_pct": 999,
        })
        self.assertEqual(result["triage_level"], 2)
        self.assertTrue(result["decision_policy"]["hard_vital_override"])
        self.assertTrue(any("implausible" in warning.lower() for warning in result["warnings"]))

    def test_fahrenheit_temperature_is_converted(self):
        result = assess_payload({
            "age_years": 40,
            "chief_complaint": "fever",
            "temp_c": 101.3,
        })
        self.assertEqual(
            round(result["data_quality"]["temperature_celsius"], 1),
            38.5,
        )
        self.assertTrue(result["data_quality"]["temperature_was_converted"])

    def test_uninformative_case_with_zero_usable_vitals_abstains(self):
        result = assess_payload({
            "age_years": 40,
            "chief_complaint": "doctor ko dikhana hai",
        })
        self.assertEqual(result["triage_level"], "ABSTAIN")
        self.assertIsNone(result["department"])
        self.assertEqual(result["safety_status"], "ABSTAIN")
        self.assertTrue(result["requires_nurse_assessment"])
        self.assertEqual(
            result["abstention_reason"],
            "Insufficient usable clinical information",
        )

    def test_uninformative_case_with_one_usable_vital_abstains(self):
        result = assess_payload({
            "age_years": 40,
            "chief_complaint": "doctor ko dikhana hai",
            "pulse_bpm": 100,
        })
        self.assertEqual(result["triage_level"], "ABSTAIN")
        self.assertEqual(result["data_quality"]["usable_vitals"], 1)

    def test_uninformative_case_with_two_usable_vitals_is_assessed(self):
        result = assess_payload({
            "age_years": 40,
            "chief_complaint": "doctor ko dikhana hai",
            "pulse_bpm": 100,
            "temp_c": 37,
        })
        self.assertNotEqual(result["triage_level"], "ABSTAIN")
        self.assertEqual(result["data_quality"]["usable_vitals"], 2)

    def test_informative_complaint_with_no_usable_vitals_is_assessed(self):
        result = assess_payload({
            "age_years": 40,
            "chief_complaint": "fever",
        })
        self.assertNotEqual(result["triage_level"], "ABSTAIN")
        self.assertEqual(result["data_quality"]["usable_vitals"], 0)

    def test_critical_vital_override_precedes_abstention(self):
        result = assess_payload({
            "age_years": 40,
            "chief_complaint": "doctor ko dikhana hai",
            "spo2_pct": 84,
        })
        self.assertEqual(result["triage_level"], 1)
        self.assertEqual(result["safety_status"], "EMERGENCY")
        self.assertIn("SpO2 below 85%", result["override_reasons"])

    def test_emergency_red_flag_precedes_abstention(self):
        with patch("triage_engine.extract_red_flags", return_value=["RF_STROKE_SIGNS"]):
            result = assess_payload({
                "age_years": 40,
                "chief_complaint": "doctor ko dikhana hai",
            })
        self.assertEqual(result["triage_level"], 2)
        self.assertEqual(result["safety_status"], "EMERGENCY")
        self.assertIn("RF_STROKE_SIGNS", result["red_flags"])

    def test_adult_danger_heart_rate_overrides(self):
        result = assess_payload({
            "age_years": 40,
            "chief_complaint": "palpitations",
            "pulse_bpm": 135,
        })
        self.assertEqual(result["triage_level"], 2)
        self.assertIn("Adult heart-rate danger threshold", result["override_reasons"])

    def test_severe_pregnancy_bp_is_level2(self):
        result = assess_payload({
            "age_years": 30,
            "pregnant": "Y",
            "chief_complaint": "pregnancy check",
            "bp_systolic": 165,
            "bp_diastolic": 112,
        })
        self.assertEqual(result["triage_level"], 2)
        self.assertEqual(result["department"], "Emergency/Casualty")

    def test_red_flag_is_level2(self):
        result = assess_payload({
            "age_years": 50,
            "chief_complaint": "sunken eyes and unable to drink",
        })
        self.assertEqual(result["triage_level"], 2)
        self.assertIn("RF_SEVERE_DEHYDRATION", result["red_flags"])

    def test_response_identifies_usable_vital_and_requests_recheck(self):
        result = assess_payload({
            "age_years": 40,
            "chief_complaint": "difficulty breathing",
            "spo2_pct": 84,
        })
        self.assertEqual(result["data_quality"]["usable_vital_names"], ["spo2"])
        self.assertTrue(result["data_quality"]["measurement_verification_required"])
        self.assertTrue(result["data_quality"]["critical_vital_override"])
        self.assertTrue(any("recheck immediately" in warning for warning in result["warnings"]))

    def test_rule_engine_does_not_claim_calibrated_probabilities(self):
        result = assess_payload({
            "age_years": 40,
            "chief_complaint": "medicine refill",
        })
        self.assertIsNone(result["confidence"])
        self.assertIsNone(result["class_probabilities"])
        self.assertEqual(result["confidence_status"], "not_calibrated")
        self.assertEqual(
            result["assessment_method"],
            "deterministic_rules_and_keyword_matching",
        )

    def test_invalid_vitals_are_identified_and_excluded(self):
        result = assess_payload({
            "age_years": 40,
            "chief_complaint": "cough",
            "bp_systolic": 0,
            "bp_diastolic": 0,
            "pulse_bpm": 0,
            "spo2_pct": 999,
        })
        self.assertEqual(result["data_quality"]["usable_vitals"], 0)
        invalid_names = {item["name"] for item in result["data_quality"]["invalid_vitals"]}
        self.assertEqual(invalid_names, {"blood_pressure", "heart_rate", "spo2"})
        self.assertTrue(result["data_quality"]["measurement_verification_required"])
        self.assertEqual(result["triage_level"], 2)

    def test_zero_primary_value_is_not_replaced_by_alias(self):
        result = assess_payload({
            "age_years": 40,
            "chief_complaint": "cough",
            "pulse_bpm": 0,
            "pulse": 135,
        })
        self.assertNotIn("heart_rate", result["data_quality"]["usable_vital_names"])
        self.assertIn("heart_rate", {
            item["name"] for item in result["data_quality"]["invalid_vitals"]
        })

    def test_age_months_takes_precedence_for_infant(self):
        self.assertAlmostEqual(resolve_age({"age_years": 0, "age_months": 2}), 2 / 12)

    def test_nan_is_missing_not_zero_or_a_valid_measurement(self):
        self.assertIsNone(number(float("nan")))

    def test_all_five_levels_are_reachable(self):
        cases = [
            ({"age_years": 40, "chief_complaint": "difficulty breathing", "spo2_pct": 84}, 1),
            ({"age_years": 40, "chief_complaint": "cough", "spo2_pct": 90}, 2),
            ({"age_years": 40, "chief_complaint": "fever", "temp_c": 39.2}, 3),
            ({"age_years": 40, "chief_complaint": "fever"}, 4),
            ({"age_years": 40, "chief_complaint": "medicine refill"}, 5),
        ]
        for payload, expected in cases:
            with self.subTest(expected=expected):
                self.assertEqual(assess_payload(payload)["triage_level"], expected)

    def test_devanagari_chest_pain_is_flagged_and_escalated(self):
        for complaint in ("chest pain", "seene mein dard", "सीने में दर्द"):
            with self.subTest(complaint=complaint):
                result = assess_payload({
                    "age_years": 45,
                    "chief_complaint": complaint,
                })
                self.assertEqual(result["triage_level"], 2)
                self.assertIn("RF_CHEST_PAIN_CARDIAC", result["red_flags"])

    def test_heart_pain_with_shortness_of_breath_is_level2_emergency(self):
        result = assess_payload({
            "age_years": 40,
            "chief_complaint": (
                "i am feeling heart pain for past 20 minutes. severe. "
                "suddenly. shortness of breath"
            ),
        })
        self.assertEqual(result["triage_level"], 2)
        self.assertEqual(result["department"], "Emergency/Casualty")
        self.assertIn("RF_CHEST_PAIN_CARDIAC", result["red_flags"])
        self.assertIn("RF_RESP_DISTRESS", result["red_flags"])

    def test_heart_keyword_does_not_match_ent_ear_substring(self):
        result = assess_payload({
            "age_years": 40,
            "chief_complaint": "heart palpitations",
        })
        self.assertEqual(result["triage_level"], 4)
        self.assertEqual(result["department"], "Cardiology")

    def test_ear_complaints_still_route_to_ent(self):
        for complaint in ("ear pain", "earache"):
            with self.subTest(complaint=complaint):
                result = assess_payload({
                    "age_years": 40,
                    "chief_complaint": complaint,
                })
                self.assertEqual(result["department"], "ENT")


if __name__ == "__main__":
    unittest.main()
