import unittest

from triage_engine import assess_payload, extract_red_flags


class RedFlagRuleTests(unittest.TestCase):
    CASES = {
        "RF_CHEST_PAIN_CARDIAC": (
            {"chief_complaint": "new chest pain", "age_years": 40},
            {"chief_complaint": "no chest pain", "age_years": 40},
        ),
        "RF_STROKE_SIGNS": (
            {"chief_complaint": "sudden one sided weakness", "age_years": 60},
            {"chief_complaint": "no one sided weakness", "age_years": 60},
        ),
        "RF_RESP_DISTRESS": (
            {"chief_complaint": "struggling to breathe", "age_years": 40},
            {"chief_complaint": "not struggling to breathe", "age_years": 40},
        ),
        "RF_ALTERED_SENSORIUM": (
            {"chief_complaint": "new confusion today", "age_years": 40},
            {
                "chief_complaint": "confused last week but normal now",
                "age_years": 40,
            },
        ),
        "RF_SEIZURE": (
            {"chief_complaint": "seizure now", "age_years": 40},
            {"chief_complaint": "had a seizure last week", "age_years": 40},
        ),
        "RF_SEVERE_BLEEDING": (
            {"chief_complaint": "vomiting blood", "age_years": 40},
            {"chief_complaint": "no vomiting blood", "age_years": 40},
        ),
        "RF_PREGNANCY_BLEEDING": (
            {
                "chief_complaint": "vaginal bleeding",
                "age_years": 30,
                "pregnant": "Y",
            },
            {"chief_complaint": "vaginal bleeding", "age_years": 30},
        ),
        "RF_ECLAMPSIA_SIGNS": (
            {
                "chief_complaint": "pregnant 30 weeks with severe headache",
                "age_years": 30,
                "pregnant": "Y",
            },
            {
                "chief_complaint": "not pregnant, severe headache",
                "age_years": 30,
            },
        ),
        "RF_REDUCED_FETAL_MOVEMENT": (
            {
                "chief_complaint": "baby movement less than before",
                "age_years": 30,
                "pregnant": "Y",
                "gestational_weeks": 32,
            },
            {
                "chief_complaint": "baby moving normally",
                "age_years": 30,
                "pregnant": "Y",
                "gestational_weeks": 32,
            },
        ),
        "RF_POISONING": (
            {"chief_complaint": "swallowed pesticide", "age_years": 40},
            {"chief_complaint": "did not swallow pesticide", "age_years": 40},
        ),
        "RF_SNAKEBITE": (
            {"chief_complaint": "snake bite", "age_years": 40},
            {"chief_complaint": "saw a snake, no bite", "age_years": 40},
        ),
        "RF_SCORPION_STING": (
            {"chief_complaint": "scorpion sting with vomiting", "age_years": 40},
            {"chief_complaint": "no scorpion sting", "age_years": 40},
        ),
        "RF_SEVERE_DEHYDRATION": (
            {
                "chief_complaint": "diarrhea with sunken eyes and unable to drink",
                "age_years": 40,
            },
            {
                "chief_complaint": "diarrhea, drinking well, normal urine",
                "age_years": 40,
            },
        ),
        "RF_HIGH_FEVER_INFANT": (
            {"chief_complaint": "fever", "age_months": 2, "temp_c": 38},
            {"chief_complaint": "fever", "age_months": 4, "temp_c": 38},
        ),
        "RF_CHILD_DANGER_SIGNS": (
            {"chief_complaint": "unable to drink", "age_years": 4},
            {"chief_complaint": "unable to drink", "age_years": 5},
        ),
        "RF_SEPSIS_SIGNS": (
            {"chief_complaint": "fever with cold limbs", "age_years": 40},
            {"chief_complaint": "fever with confusion", "age_years": 12},
        ),
        "RF_MENINGITIS_SIGNS": (
            {"chief_complaint": "fever with neck stiffness", "age_years": 10},
            {"chief_complaint": "fever, no neck stiffness or confusion", "age_years": 10},
        ),
        "RF_DENGUE_WARNING": (
            {
                "chief_complaint": "fever for 4 days with bleeding gums",
                "age_years": 30,
            },
            {
                "chief_complaint": "fever for 4 days with diarrhea and bleeding gums",
                "age_years": 30,
            },
        ),
        "RF_SUICIDAL": (
            {"chief_complaint": "thoughts of suicide", "age_years": 30},
            {"chief_complaint": "I do not want to end my life", "age_years": 30},
        ),
        "RF_ACUTE_PSYCHOSIS_AGITATION": (
            {
                "chief_complaint": "hearing voices and threatening family",
                "age_years": 30,
            },
            {"chief_complaint": "not hearing voices", "age_years": 30},
        ),
        "RF_TRAUMA_MAJOR": (
            {"chief_complaint": "road accident with head injury", "age_years": 30},
            {"chief_complaint": "simple slip with one swollen limb", "age_years": 30},
        ),
        "RF_ANAPHYLAXIS": (
            {
                "chief_complaint": "allergic reaction with swollen lips",
                "age_years": 30,
            },
            {
                "chief_complaint": "breathing difficulty without allergy or swelling",
                "age_years": 30,
            },
        ),
        "RF_DKA_SIGNS": (
            {
                "chief_complaint": "very high sugar with vomiting",
                "age_years": 30,
                "known_conditions": "T2DM",
            },
            {
                "chief_complaint": "vomiting",
                "age_years": 30,
                "known_conditions": "T2DM",
            },
        ),
        "RF_HYPOGLYCAEMIA": (
            {
                "chief_complaint": "low sugar and shaking",
                "age_years": 30,
                "known_conditions": "T2DM",
                "current_medications": "insulin",
            },
            {
                "chief_complaint": "low sugar, no sweating or shaking, no confusion",
                "age_years": 30,
                "known_conditions": "T2DM",
                "current_medications": "insulin",
            },
        ),
        "RF_HEAT_STROKE": (
            {
                "chief_complaint": "very hot body after heat exposure and confused",
                "age_years": 40,
            },
            {
                "chief_complaint": "very hot body after heat exposure, no confusion",
                "age_years": 40,
            },
        ),
        "RF_ACUTE_ABDOMEN": (
            {
                "chief_complaint": "severe abdominal pain with hard abdomen",
                "age_years": 40,
            },
            {"chief_complaint": "mild stomach ache after meals", "age_years": 40},
        ),
        "RF_THUNDERCLAP_HEADACHE": (
            {
                "chief_complaint": "sudden severe worst-ever headache",
                "age_years": 40,
            },
            {"chief_complaint": "mild gradual headache", "age_years": 40},
        ),
        "RF_TESTICULAR_TORSION": (
            {
                "chief_complaint": "sudden severe testicular pain",
                "age_years": 20,
            },
            {"chief_complaint": "no testicular pain", "age_years": 20},
        ),
        "RF_EYE_EMERGENCY": (
            {
                "chief_complaint": "chemical splash into eye",
                "age_years": 40,
            },
            {"chief_complaint": "itchy eye, no chemical splash", "age_years": 40},
        ),
        "RF_BURNS_MAJOR": (
            {"chief_complaint": "large burn on face", "age_years": 40},
            {"chief_complaint": "small burn on finger", "age_years": 40},
        ),
    }

    def test_all_red_flag_codes_have_a_positive_and_negative_case(self):
        self.assertEqual(len(self.CASES), 30)
        for code, (positive, negative) in self.CASES.items():
            with self.subTest(code=code, case="positive"):
                flags = extract_red_flags(
                    positive["chief_complaint"],
                    positive.get("age_years", positive.get("age_months", 0) / 12),
                    positive.get("temp_c"),
                    positive.get("pregnant") == "Y",
                    positive,
                )
                self.assertIn(code, flags)
            with self.subTest(code=code, case="negative"):
                flags = extract_red_flags(
                    negative["chief_complaint"],
                    negative.get("age_years", negative.get("age_months", 0) / 12),
                    negative.get("temp_c"),
                    negative.get("pregnant") == "Y",
                    negative,
                )
                self.assertNotIn(code, flags)

    def test_every_detected_flag_escalates_to_emergency_or_resuscitation(self):
        for code, (positive, _) in self.CASES.items():
            with self.subTest(code=code):
                result = assess_payload(positive)
                self.assertIn(code, result["red_flags"])
                self.assertIn(result["triage_level"], (1, 2))

    def test_explicit_negation_historical_resolution_and_subject_scope(self):
        cases = [
            ("No chest pain", "RF_CHEST_PAIN_CARDIAC"),
            ("I had chest pain last night but it stopped", "RF_CHEST_PAIN_CARDIAC"),
            ("I was unconscious yesterday but conscious now", "RF_ALTERED_SENSORIUM"),
            (
                "My father has difficulty breathing, but I do not",
                "RF_RESP_DISTRESS",
            ),
        ]
        for complaint, code in cases:
            with self.subTest(code=code, complaint=complaint):
                self.assertNotIn(
                    code,
                    extract_red_flags(complaint, 40, None),
                )

    def test_resolved_history_does_not_hide_a_current_symptom(self):
        flags = extract_red_flags(
            "I had chest pain last night but it stopped, now chest pain again",
            40,
            None,
        )
        self.assertIn("RF_CHEST_PAIN_CARDIAC", flags)

    def test_development_language_misses_and_contextual_negatives(self):
        positives = [
            (
                "mere bete ko jhatke aaye the aur tab se neend mein hai",
                7 / 12,
                "RF_CHILD_DANGER_SIGNS",
            ),
            (
                "had a seizure last week, seizure now",
                7 / 12,
                "RF_CHILD_DANGER_SIGNS",
            ),
            ("paal kudikkala, fever irukku", 1.5, "RF_CHILD_DANGER_SIGNS"),
            (
                "pillavaadiki jwaram undi, evarini gurthu pattatledu, spruha ledu",
                9,
                "RF_ALTERED_SENSORIUM",
            ),
            (
                "chaar dni se bukhar hai, mawoodon se khoon aata hai",
                57,
                "RF_DENGUE_WARNING",
            ),
            (
                "6 roojula nunchi jvaram, chigulla nunchi raktam vastundi",
                69,
                "RF_DENGUE_WARNING",
            ),
            (
                "ghar mein jhagda hua tha, zeher kha liya",
                29,
                "RF_POISONING",
            ),
            (
                "ghar mein jhagda hua tha, zeher kha liya",
                29,
                "RF_SUICIDAL",
            ),
            (
                "tez raftaar gaadi ne takkar maari, kai jagah chot lagi",
                50,
                "RF_TRAUMA_MAJOR",
            ),
            (
                "खाँसी के साथ बहुत खून आया",
                55,
                "RF_SEVERE_BLEEDING",
            ),
            (
                "hernia andar nahi ja raha, bahut dard",
                71,
                "RF_ACUTE_ABDOMEN",
            ),
            (
                "severe stomach pain, belly hard like a board",
                51,
                "RF_ACUTE_ABDOMEN",
            ),
        ]
        for complaint, age, expected_flag in positives:
            with self.subTest(case="positive", complaint=complaint, code=expected_flag):
                self.assertIn(expected_flag, extract_red_flags(complaint, age, None))

        negatives = [
            ("had a seizure last week, normal now", 2, "RF_CHILD_DANGER_SIGNS"),
            ("fever for 8 days with bleeding gums", 45, "RF_DENGUE_WARNING"),
            ("I never swallowed poison", 40, "RF_POISONING"),
            ("car passed at high speed, no collision or injury", 50, "RF_TRAUMA_MAJOR"),
            ("खाँसी के साथ थोड़ा खून", 55, "RF_SEVERE_BLEEDING"),
            ("hernia goes back in, no pain", 71, "RF_ACUTE_ABDOMEN"),
        ]
        for complaint, age, absent_flag in negatives:
            with self.subTest(case="negative", complaint=complaint, code=absent_flag):
                self.assertNotIn(absent_flag, extract_red_flags(complaint, age, None))


if __name__ == "__main__":
    unittest.main()
