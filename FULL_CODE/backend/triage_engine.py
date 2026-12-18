import math
import re
from typing import Any, Dict, List, Optional


RF_KEYWORDS = {
    "RF_CHEST_PAIN_CARDIAC": [
        "chest pain", "chest mein dard", "seene mein dard", "chhati mein dard",
        "chest heaviness", "pressure in chest", "सीने में दर्द", "छाती",
        "heart pain", "ghabrahat", "sweating", "breathless",
    ],
    "RF_STROKE_SIGNS": [
        "face deviated", "mouth tilted", "muh tedha", "munh tedha", "slurred",
        "paralysis", "one side", "ek side", "ek taraf", "मुह तेडा",
        "unable to speak", "facial droop",
    ],
    "RF_RESP_DISTRESS": [
        "cannot breathe", "can't breathe", "gasping", "saans nahi",
        "saans bilkul", "saans ukhad", "difficulty breathing",
        "chest indrawing", "cannot speak", "struggling to breathe",
        "shortness of breath", "short of breath", "pasli chal",
        "saans phool", "choking",
    ],
    "RF_ALTERED_SENSORIUM": [
        "unconscious", "unresponsive", "not responding", "behosh", "hosh nahi",
        "confused", "confusion", "drowsy", "pehchaan nahi", "बेहोश",
        "odd behaviour", "does not recognise",
    ],
    "RF_SEIZURE": ["fits", "jhatke", "convuls", "seizure", "mirgi", "daura", "झटके"],
    "RF_SEVERE_BLEEDING": [
        "vomiting blood", "blood in vomit", "khoon ki ulti", "black stool",
        "kaali tatti", "bleeding a lot", "lot of blood", "coughing blood",
        "hemoptysis", "haemoptysis", "blood will not stop",
    ],
    "RF_PREGNANCY_BLEEDING": [
        "bleeding in pregnancy", "pregnancy mein bleeding", "garbh mein khoon",
        "after delivery", "post delivery bleeding", "vaginal bleeding",
    ],
    "RF_ECLAMPSIA_SIGNS": [
        "eclampsia", "severe headache", "blurred vision", "upper abdominal pain",
        "face swelling", "hand swelling", "pregnancy headache",
    ],
    "RF_REDUCED_FETAL_MOVEMENT": [
        "baby not moving", "baby movements reduced", "reduced fetal movement",
        "no fetal movement", "baby ki harkat", "kam harkat",
    ],
    "RF_POISONING": [
        "poison", "pesticide", "insecticide", "zeher", "keetnashak",
        "kerosene", "tablets", "ज़हर", "कीटनाशक", "rat poison",
        "overdose", "frothing", "heavy secretions",
    ],
    "RF_SNAKEBITE": ["snake", "saanp", "saap", "paamu", "paambu", "shaap", "साँप"],
    "RF_SCORPION_STING": [
        "scorpion", "bichhu", "bichhoo", "vinchu", "bichoo", "बिच्छू",
    ],
    "RF_SEVERE_DEHYDRATION": [
        "sunken eyes", "unable to drink", "very little urine", "fainting",
        "lethargic", "slow skin pinch", "severe dehydration",
        "vomiting everything", "loose motions",
    ],
    "RF_CHILD_DANGER_SIGNS": [
        "unable to drink", "unable to breastfeed", "vomiting everything",
        "lethargic", "convulsion",
    ],
    "RF_SEPSIS_SIGNS": [
        "cold limbs", "cold clammy", "very little urine",
        "fever with confusion", "on chemotherapy",
    ],
    "RF_MENINGITIS_SIGNS": [
        "neck stiffness", "meningitis", "encephalitis", "fever with confusion",
    ],
    "RF_DENGUE_WARNING": [
        "dengue", "persistent vomiting", "vomiting everything", "bleeding gums",
        "nose bleed", "black stools", "abdominal pain", "giddiness",
    ],
    "RF_SUICIDAL": [
        "suicide", "end life", "ending life", "marne ka", "marne ke", "मरने",
        "does not want to live", "self harm", "self-harm",
    ],
    "RF_ACUTE_PSYCHOSIS_AGITATION": [
        "violent", "agitated", "danger to others", "psychosis",
    ],
    "RF_TRAUMA_MAJOR": [
        "truck accident", "bus accident", "road accident", "thrown off",
        "fell from roof", "fell from tree", "fall from height", "head injury",
        "blackout",
    ],
    "RF_ANAPHYLAXIS": [
        "lips swollen", "tongue swollen", "face swollen", "throat closing",
        "throat tight", "breathing difficulty",
    ],
    "RF_DKA_SIGNS": [
        "very high sugar", "deep breathing", "dka", "diabetic",
        "vomiting",
    ],
    "RF_HYPOGLYCAEMIA": [
        "low sugar", "hypoglycemia", "hypoglycaemia", "insulin",
        "glucose tablets", "diabetic with sweating", "diabetic with shaking",
    ],
    "RF_HEAT_STROKE": [
        "heat exposure", "heat stroke", "very hot", "hot body",
    ],
    "RF_ACUTE_ABDOMEN": [
        "hard abdomen", "distended abdomen", "no stool", "stuck hernia",
        "severe abdominal pain", "missed period",
    ],
    "RF_THUNDERCLAP_HEADACHE": [
        "worst headache", "worst ever headache", "sudden severe headache",
        "sar phat",
    ],
    "RF_TESTICULAR_TORSION": [
        "testicular pain", "testicle pain", "sudden severe scrotal pain",
    ],
    "RF_EYE_EMERGENCY": [
        "chemical in eye", "lime in eye", "chuna", "acid in eye",
        "sudden loss of vision",
    ],
    "RF_BURNS_MAJOR": [
        "large burn", "face burn", "chest burn", "burns", "jal gay", "burned",
    ],
    "RF_HIGH_FEVER_INFANT": ["infant fever", "baby fever"],
}

L3_KEYWORDS = [
    "fracture", "haddi toot", "bone", "appendi", "stone", "pathri",
    "jaundice", "peeliya", "deep wound", "dog bite",
]
L5_KEYWORDS = [
    "refill", "dawai lene", "dawai khatam", "medicine", "certificate",
    "chashma", "glasses", "spectacles", "itching", "khujli", "ringworm",
    "daad", "checkup", "check up", "cold", "zukaam", "acidity", "gas",
    "tooth", "daant", "back pain", "kamar", "knee", "ghutn", "pimple",
    "report",
]
UNINFORMATIVE = {
    "", "-", "--", ".", "?", "??", "na", "nan", "opd", "same", "check",
    "xx", "....", "doctor ko dikhana hai",
}


def number(value: Any) -> Optional[float]:
    if value is None or value == "":
        return None
    try:
        result = float(value)
        return result if math.isfinite(result) else None
    except (TypeError, ValueError):
        return None


def first_present(*values: Any) -> Any:
    for value in values:
        if isinstance(value, float) and not math.isfinite(value):
            continue
        if value is not None and value != "":
            return value
    return None


def has_input(value: Any) -> bool:
    if value is None or value == "":
        return False
    return not (isinstance(value, float) and not math.isfinite(value))


def clean_vital(value: Any, low: float, high: float) -> Optional[float]:
    result = number(value)
    return result if result is not None and low <= result <= high else None


def clean_temperature(value: Any) -> Optional[float]:
    temp = number(value)
    if temp is None:
        return None
    if 86 <= temp <= 113:
        temp = (temp - 32) * 5 / 9
    return temp if 30 <= temp <= 45 else None


def clean_bp(systolic: Any, diastolic: Any) -> tuple[Optional[float], Optional[float], bool]:
    s = clean_vital(systolic, 20, 260)
    d = clean_vital(diastolic, 20, 260)
    if s is not None and d is not None:
        if s < d:
            s, d = d, s
        if s - d < 20:
            d = None
    return s, d, s is not None and d is not None


def resolve_age(payload: Dict[str, Any]) -> Optional[float]:
    age_months = number(payload.get("age_months"))
    if age_months is not None:
        return age_months / 12.0
    age = number(payload.get("age_years"))
    if age is None:
        age = number(payload.get("age"))
    return max(0.0, age) if age is not None else None


def pregnancy_status(payload: Dict[str, Any]) -> bool:
    value = str(payload.get("pregnant") or payload.get("pregnancy_status") or "").strip().upper()
    if value in {"Y", "YES", "TRUE", "PREGNANT"}:
        return True
    return payload.get("hx_pregnant") == 1


def extract_red_flags(
    text: str,
    age: Optional[float],
    temperature: Optional[float],
    pregnancy: bool = False,
) -> List[str]:
    low = text.lower()
    flags: List[str] = []

    for code, keywords in RF_KEYWORDS.items():
        if code == "RF_HIGH_FEVER_INFANT":
            continue
        if any(keyword.lower() in low for keyword in keywords):
            flags.append(code)

    # Pregnancy-related keywords are safety escalations only when pregnancy is indicated.
    if pregnancy:
        if re.search(r"\b(reduced|absent|no|not)\b.*\b(move|moving|movement)\b", low):
            flags.append("RF_REDUCED_FETAL_MOVEMENT")

    if age is not None and age < 0.25 and temperature is not None and temperature >= 38:
        flags.append("RF_HIGH_FEVER_INFANT")
    if age is not None and age < 5:
        child_danger_terms = [
            "unable to drink", "unable to breastfeed", "vomiting everything",
            "lethargic", "unconscious", "convulsion",
        ]
        if any(term in low for term in child_danger_terms):
            flags.append("RF_CHILD_DANGER_SIGNS")
    return sorted(set(flags))


def department_for(text: str, level: Any, age: Optional[float]) -> str:
    if level in (1, 2, "1", "2"):
        return "Emergency/Casualty"
    low = text.lower()
    mapping = [
        ("Obstetrics & Gynaecology", ["pregnan", "pregnancy", "garbh", "period", "menstrual", "vaginal discharge", "white discharge"]),
        ("Dental", ["tooth", "daant", "gum", "wisdom"]),
        ("Ophthalmology", ["eye", "aankh", "vision", "glasses", "chashma"]),
        ("ENT", ["ear", "kaan", "throat", "gala", "nose", "naak"]),
        ("Dermatology", ["itch", "khujli", "ringworm", "rash", "skin", "daag", "pimple"]),
        ("Orthopaedics", ["back pain", "kamar", "knee", "ghutn", "sprain", "fracture", "haddi", "neck"]),
        ("General Surgery", ["cut", "wound", "boil", "phoda", "dog", "kutte", "piles", "hernia", "stone", "pathri"]),
        ("Pulmonology/Chest & TB", ["tb", "asthma", "wheez", "inhaler", "copd"]),
        ("Psychiatry", ["sleep", "neend", "tension", "depressed", "udaas", "alcohol"]),
        ("Cardiology", ["palpitations", "leg swelling", "heart"]),
    ]
    department = "General Medicine"
    for candidate, keywords in mapping:
        if any(
            re.search(r"\bear(?:\b|ache\b)", low) is not None
            if candidate == "ENT" and keyword == "ear"
            else keyword in low
            for keyword in keywords
        ):
            department = candidate
            break
    if age is not None and age < 12 and department in {
        "General Medicine", "Pulmonology/Chest & TB",
    }:
        department = "Paediatrics"
    return department


def assess_payload(payload: Dict[str, Any]) -> Dict[str, Any]:
    chief = str(payload.get("chief_complaint") or payload.get("complaint") or "")
    age = resolve_age(payload)
    pregnancy = pregnancy_status(payload)

    s, d, bp_pair_valid = clean_bp(
        payload.get("bp_systolic"),
        payload.get("bp_diastolic"),
    )
    raw_hr = first_present(payload.get("pulse_bpm"), payload.get("pulse"))
    raw_temp = first_present(payload.get("temp_c"), payload.get("temp"))
    raw_spo2_value = first_present(payload.get("spo2_pct"), payload.get("spo2"))
    raw_rr = first_present(payload.get("respiratory_rate"), payload.get("resp"))
    raw_pain = first_present(payload.get("pain_score"), payload.get("pain"))
    hr = clean_vital(raw_hr, 25, 250)
    temp = clean_temperature(raw_temp)
    spo2 = clean_vital(raw_spo2_value, 50, 100)
    raw_spo2 = number(raw_spo2_value)
    implausible_spo2 = raw_spo2 is not None and not 50 <= raw_spo2 <= 100
    rr = clean_vital(raw_rr, 4, 80)
    pain = clean_vital(raw_pain, 0, 10)

    usable_vital_names = [
        name for name, value in (
            ("blood_pressure", s if bp_pair_valid else None),
            ("heart_rate", hr),
            ("temperature", temp),
            ("spo2", spo2),
        ) if value is not None
    ]
    usable_vitals = len(usable_vital_names)
    invalid_vitals: List[Dict[str, Any]] = []
    raw_s = number(payload.get("bp_systolic"))
    raw_d = number(payload.get("bp_diastolic"))
    if (has_input(payload.get("bp_systolic")) or
            has_input(payload.get("bp_diastolic"))) and not bp_pair_valid:
        invalid_vitals.append({
            "name": "blood_pressure",
            "values": {"systolic": raw_s, "diastolic": raw_d},
            "reason": "Incomplete or implausible blood-pressure pair",
        })
    for name, raw, cleaned, limits in (
        ("heart_rate", raw_hr, hr, "25–250 bpm"),
        ("temperature", raw_temp, temp, "30–45°C or 86–113°F"),
        ("spo2", raw_spo2_value, spo2, "50–100%"),
        ("respiratory_rate", raw_rr, rr, "4–80/min"),
        ("pain_score", raw_pain, pain, "0–10"),
    ):
        if has_input(raw) and cleaned is None:
            invalid_vitals.append({
                "name": name,
                "value": number(raw),
                "reason": f"Outside accepted range ({limits}) or not numeric",
            })
    text = chief.lower().strip()
    flags = extract_red_flags(chief, age, temp, pregnancy)

    warnings: List[str] = []
    override_reasons: List[str] = []
    if invalid_vitals:
        warnings.append("One or more measurements were excluded; check data_quality.invalid_vitals.")
    if implausible_spo2:
        warnings.append("Implausible SpO2 was escalated for manual verification, not treated as normal.")
    if raw_temp is not None and temp is not None:
        raw_temperature_number = number(raw_temp)
        if raw_temperature_number is not None and 86 <= raw_temperature_number <= 113:
            warnings.append("Temperature appears to be in Fahrenheit and was converted to Celsius.")
    if usable_vitals:
        warnings.append("Verify all measurements against direct clinical observation.")

    complaint_informative = text not in UNINFORMATIVE
    data_quality = {
        "usable_vitals": usable_vitals,
        "usable_vital_names": usable_vital_names,
        "invalid_vitals": invalid_vitals,
        "additional_usable_measurements": [
            name for name, value in (("respiratory_rate", rr), ("pain_score", pain))
            if value is not None
        ],
        "bp_pair_valid": bp_pair_valid,
        "assessable": False,
        "complaint_informative": complaint_informative,
        "assessment_sufficiency": "not_assessable",
        "temperature_celsius": temp,
        "temperature_was_converted": bool(
            temp is not None and number(raw_temp) is not None
            and 86 <= number(raw_temp) <= 113
        ),
        "systolic_mmhg": s,
        "diastolic_mmhg": d,
        "measurement_verification_required": bool(invalid_vitals),
    }

    assessable = complaint_informative or usable_vitals > 1
    level: Optional[int] = None
    low = text

    # Primer Step A: level 1 override.
    if spo2 is not None and spo2 < 85:
        level = 1
        override_reasons.append("SpO2 below 85%")
    elif spo2 is not None and spo2 < 90 and "RF_RESP_DISTRESS" in flags:
        level = 1
        override_reasons.append("SpO2 below 90% with severe respiratory distress")
    elif age is not None and age >= 10 and s is not None and s < 80:
        level = 1
        override_reasons.append("Systolic blood pressure below 80 mmHg")
    elif age is not None and age < 10 and s is not None:
        if age < 1 / 12:
            pala_limit = 60.0
        elif age < 1:
            pala_limit = 70.0
        else:
            pala_limit = 70.0 + 2.0 * age
        if s < pala_limit:
            level = 1
            override_reasons.append("Paediatric systolic blood pressure below PALS threshold")
    elif age is not None and age < 8 and hr is not None and hr < 60:
        level = 1
        override_reasons.append("Heart rate below 60 bpm in a child under 8 years")
    elif implausible_spo2:
        level = 2
        override_reasons.append("Implausible SpO2; escalate for manual verification")
    elif any(term in low for term in [
        "unresponsive", "responds only to pain", "gasping", "blue lips",
        "massive bleeding", "throat closing", "convulsing now",
        "frothing", "cold clammy and weak",
    ]):
        level = 1
        override_reasons.append("Critical complaint indicator")

    # Primer Step B: level 2 override.
    if level is None:
        if spo2 is not None and spo2 < 92:
            level = 2
            override_reasons.append("SpO2 below 92%")
        elif temp is not None and temp <= 35:
            level = 2
            override_reasons.append("Temperature at or below 35°C")
        elif age is not None:
            if age < 0.25 and hr is not None and hr > 180:
                level = 2
                override_reasons.append("Heart rate above 180 bpm in an infant")
            elif 0.25 <= age < 3 and hr is not None and hr > 160:
                level = 2
                override_reasons.append("Heart rate above 160 bpm")
            elif 3 <= age < 8 and hr is not None and hr > 140:
                level = 2
                override_reasons.append("Heart rate above 140 bpm")
            elif 8 <= age < 16 and hr is not None and (hr > 120 or hr <= 40):
                level = 2
                override_reasons.append("School-age heart-rate danger threshold")
            elif age >= 16 and hr is not None and (hr >= 131 or hr <= 40):
                level = 2
                override_reasons.append("Adult heart-rate danger threshold")
            elif age >= 10 and s is not None and s <= 90:
                level = 2
                override_reasons.append("Systolic blood pressure at or below 90 mmHg")
            elif age >= 16 and s is not None and s >= 220:
                level = 2
                override_reasons.append("Systolic blood pressure 220 mmHg or higher")
            elif age < 0.25 and temp is not None and (temp >= 38 or temp < 36):
                level = 2
                override_reasons.append("Infant temperature outside the safe range")
        if pregnancy and s is not None and d is not None and (s >= 160 or d >= 110):
            level = 2
            override_reasons.append("Severe pregnancy blood pressure")
        if flags:
            level = 2 if level is None else level
            override_reasons.append("Detected one or more red flags")

    if not assessable and level is None:
        abstention_reason = "Insufficient usable clinical information"
        return {
            "triage_level": "ABSTAIN",
            "predicted_level": "ABSTAIN",
            "department": None,
            "recommended_department": None,
            "confidence": None,
            "model_confidence": None,
            "confidence_status": "not_calibrated",
            "confidence_disclaimer": "This deterministic rule engine has no trained or calibrated confidence model.",
            "red_flags": flags,
            "class_probabilities": None,
            "safety_status": "ABSTAIN",
            "override_reasons": [abstention_reason],
            "abstention_reason": abstention_reason,
            "requires_nurse_assessment": True,
            "warnings": warnings + [
                "Insufficient usable clinical information; immediate nurse assessment is required."
            ],
            "data_quality": data_quality,
            "decision_policy": {
                "hard_vital_override": True,
                "missed_emergency_cost_multiplier": 20,
                "abstention_reason": "unassessable",
            },
            "assessment_method": "deterministic_rules_and_keyword_matching",
        }

    # Primer Step C: amber vital signs or urgent symptom resources.
    if level is None:
        amber = False
        if spo2 is not None and 92 <= spo2 <= 93:
            amber = True
            override_reasons.append("SpO2 amber range")
        if temp is not None and age is not None and age >= 0.25 and temp >= 39.1:
            amber = True
            override_reasons.append("Temperature at or above 39.1°C")
        if age is not None and age >= 16 and hr is not None and 111 <= hr <= 130:
            amber = True
            override_reasons.append("Adult heart-rate amber range")
        if pregnancy and s is not None and d is not None and (
            140 <= s <= 159 or 90 <= d <= 109
        ):
            amber = True
            override_reasons.append("Pregnancy blood-pressure amber range")
        if amber or any(keyword in low for keyword in L3_KEYWORDS):
            level = 3

    # Primer Step D.
    if level is None:
        if any(keyword in low for keyword in L5_KEYWORDS):
            level = 5
        else:
            level = 4
        override_reasons.append("No emergency or amber threshold detected")

    department = department_for(chief, level, age)
    critical_vital_override = any(
        reason in {
            "SpO2 below 85%",
            "SpO2 below 90% with severe respiratory distress",
            "SpO2 below 92%",
            "Temperature at or below 35°C",
            "Systolic blood pressure below 80 mmHg",
            "Paediatric systolic blood pressure below PALS threshold",
            "Heart rate below 60 bpm in a child under 8 years",
            "Heart rate above 180 bpm in an infant",
            "Heart rate above 160 bpm",
            "Heart rate above 140 bpm",
            "School-age heart-rate danger threshold",
            "Adult heart-rate danger threshold",
            "Systolic blood pressure at or below 90 mmHg",
            "Systolic blood pressure 220 mmHg or higher",
            "Infant temperature outside the safe range",
            "Severe pregnancy blood pressure",
        }
        for reason in override_reasons
    )
    if critical_vital_override:
        warnings.append(
            "Critical recorded vital sign: recheck immediately and escalate to clinical staff."
        )
    safety_signal_overrode_insufficiency = not assessable and level in (1, 2)
    data_quality["assessable"] = True
    if complaint_informative:
        data_quality["assessment_sufficiency"] = "meaningful_complaint"
    elif usable_vitals > 1:
        data_quality["assessment_sufficiency"] = "more_than_one_usable_vital"
    elif safety_signal_overrode_insufficiency:
        data_quality["assessment_sufficiency"] = "emergency_safety_signal"
    else:
        data_quality["assessment_sufficiency"] = "not_assessable"
    data_quality["measurement_verification_required"] = (
        bool(invalid_vitals) or critical_vital_override
    )
    data_quality["critical_vital_override"] = critical_vital_override

    return {
        "triage_level": level,
        "predicted_level": level,
        "department": department,
        "recommended_department": department,
        "confidence": None,
        "model_confidence": None,
        "confidence_status": "not_calibrated",
        "confidence_disclaimer": "This deterministic rule engine has no trained or calibrated confidence model.",
        "red_flags": flags,
        "class_probabilities": None,
        "requires_nurse_assessment": False,
        "safety_status": "EMERGENCY" if level <= 2 else "URGENT" if level == 3 else "ROUTINE",
        "override_reasons": override_reasons,
        "warnings": warnings,
        "data_quality": data_quality,
        "decision_policy": {
            "hard_vital_override": True,
            "missed_emergency_cost_multiplier": 20,
            "abstention_supported": True,
        },
        "assessment_method": "deterministic_rules_and_keyword_matching",
    }
