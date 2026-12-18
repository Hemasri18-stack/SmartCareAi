import math
import re
import unicodedata
from functools import lru_cache
from typing import Any, Dict, Iterator, List, Optional, Sequence


RF_KEYWORDS = {
    "RF_CHEST_PAIN_CARDIAC": [
        "chest pain", "chest mein dard", "seene mein dard", "chhati mein dard",
        "chest heaviness", "pressure in chest", "सीने में दर्द", "छाती",
        "heart pain",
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
        "saans phool", "choking", "shash nite koshto", "shash nite khub koshto",
        "shash nite kosto", "shash korte koshto", "buke shnai shnai",
        "chest going in", "chest is going in", "lower chest sucking in",
        "chest sucking in", "ribs going in", "paskiyan andar ja rahi",
        "pasliyan andar ja rahi", "pasli andar dhans", "nenju ulla poguudhu",
        "chhati andar dhans", "saans jaldi jaldi chal",
        "moochu vegamaa vaangudhu", "shwasa aadatledu", "saans bahut phool",
        "bol nahi pa rahe", "bol nahi pa rahi", "hont neele", "hont neeli",
    ],
    "RF_ALTERED_SENSORIUM": [
        "unconscious", "unresponsive", "not responding", "behosh", "hosh nahi",
        "confused", "confusion", "drowsy", "pehchaan nahi", "बेहोश",
        "odd behaviour", "does not recognise", "memory loss", "cannot remember",
        "kuch yaad nahi", "yaad nahi aa raha", "not fully awake", "not awake",
        "sleepy since the fit", "sleepy after fit", "sleepy after the fit",
        "neend mein hai", "ajeeb baatein", "bahki baatein", "होश नहीं",
        "होश में नहीं", "बेहोशी", "बहकी बहकी बातें", "पहचान नहीं पा रहा",
        "spruha ledu", "spruha tappindi", "evarini gurthu pattatledu",
    ],
    "RF_SEIZURE": ["fit", "fits", "jhatke", "convuls", "seizure", "mirgi", "daura", "झटके"],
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
        "suicide", "end life", "end my life", "want to die",
        "ending life", "marne ka", "marne ke", "मरने",
        "does not want to live", "self harm", "self-harm", "wants to die",
        "wnts to die", "cut own wrist", "cut my wrist", "cutting wrist",
        "kalai kaat li", "haath ki nas kaat li", "suicidal thoughts",
    ],
    "RF_ACUTE_PSYCHOSIS_AGITATION": [
        "violent", "agitated", "danger to others", "psychosis", "hearing voices",
        "threatening family", "breaking things", "shouting and breaking",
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
        "chemical splash into eye", "chemical splash in eye",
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

_STEM_TERMS = {"convuls", "pregnan", "unrespons"}
_PAST_TERMS = (
    "yesterday", "last night", "last week", "last month", "years ago",
    "history of", "previously", "used to",
)
_RESOLVED_TERMS = (
    "stopped", "resolved", "gone now", "no longer", "not anymore",
    "back to normal", "normal now", "conscious now", "awake now", "alert now",
)
_FAMILY_TERMS = (
    "father", "mother", "son", "daughter", "brother", "sister", "husband",
    "wife", "grandfather", "grandmother", "uncle", "aunt", "friend",
)
TELUGU_ROMAN_MARKERS = (
    "paamu", "spruha", "jwaram", "jvaram", "kadupu", "noppi",
    "evarini gurthu", "mattuga", "appat nunchi", "pillavaadiki",
)
_NEGATION = re.compile(
    r"\b(?:no|not|never|denies|denied|deny|without|do not|does not|did not|"
    r"has not|have not|had not|no longer|no more)(?:\s+\w+){0,4}\s*$"
)


@lru_cache(maxsize=32768)
def _normalize_string(value: str) -> str:
    text = unicodedata.normalize("NFKC", value).casefold()
    for contraction, expansion in (
        (r"\bcan't\b", "cannot"),
        (r"\bcannot\b", "cannot"),
        (r"\bdon't\b", "do not"),
        (r"\bdoesn't\b", "does not"),
        (r"\bdidn't\b", "did not"),
        (r"\bhasn't\b", "has not"),
        (r"\bhaven't\b", "have not"),
        (r"\bhadn't\b", "had not"),
        (r"\bwon't\b", "will not"),
        (r"\bwouldn't\b", "would not"),
    ):
        text = re.sub(contraction, expansion, text)
    text = re.sub(r"[^\w\s]", " ", text, flags=re.UNICODE)
    return re.sub(r"\s+", " ", text).strip()


def _normalize_text(value: Any) -> str:
    return _normalize_string(str(value))


@lru_cache(maxsize=512)
def _phrase_pattern(phrase: str) -> re.Pattern[str]:
    normalized = _normalize_text(phrase)
    body = r"\s+".join(re.escape(token) for token in normalized.split())
    suffix = r"\w*" if normalized in _STEM_TERMS else ""
    return re.compile(rf"(?<!\w){body}{suffix}(?!\w)")


@lru_cache(maxsize=16384)
def _split_clauses(text: str) -> tuple[str, ...]:
    raw = unicodedata.normalize("NFKC", text).casefold()
    for contraction, expansion in (
        (r"\bcan't\b", "cannot"),
        (r"\bdon't\b", "do not"),
        (r"\bdoesn't\b", "does not"),
        (r"\bdidn't\b", "did not"),
    ):
        raw = re.sub(contraction, expansion, raw)
    return tuple(
        _normalize_text(clause)
        for clause in re.split(r"\b(?:but|however|although|yet)\b|[,.!?;]+", raw)
        if clause.strip()
    )


@lru_cache(maxsize=65536)
def _has_phrase_cached(text: str, phrases: tuple[str, ...]) -> bool:
    padded_text = f" {text} "
    for phrase in phrases:
        normalized_phrase = _normalize_text(phrase)
        if normalized_phrase in _STEM_TERMS:
            if _phrase_pattern(phrase).search(text):
                return True
        elif f" {normalized_phrase} " in padded_text:
            return True
    return False


def _has_phrase(text: str, phrases: Sequence[str]) -> bool:
    normalized = _normalize_text(text)
    return _has_phrase_cached(normalized, tuple(phrases))


def _phrase_matches(text: str, phrase: str) -> Iterator[tuple[int, int]]:
    normalized_phrase = _normalize_text(phrase)
    if normalized_phrase in _STEM_TERMS:
        for match in _phrase_pattern(phrase).finditer(text):
            yield match.start(), match.end()
        return
    padded_text = f" {text} "
    needle = f" {normalized_phrase} "
    cursor = 0
    while True:
        found = padded_text.find(needle, cursor)
        if found < 0:
            return
        start = max(0, found - 1)
        yield start, start + len(normalized_phrase)
        cursor = found + 1


def _is_explicitly_other_subject(text: str, clause: str, start: int) -> bool:
    relative = re.search(
        rf"\b(?:my|his|her|their|our)\s+(?:{'|'.join(_FAMILY_TERMS)})\b",
        clause[:start],
    )
    if relative is None:
        return False
    return bool(re.search(
        r"\b(?:but|however|yet)\s+(?:i\s+(?:do not|am not|have not)|not me)\b",
        _normalize_text(text),
    ))


def _historical_hit_is_resolved(
    code: str,
    clauses: Sequence[str],
    clause_index: int,
    clause: str,
    start: int,
) -> bool:
    same_clause_text = clause[start:]
    later_clauses = clauses[clause_index + 1:]
    later_text = " ".join(later_clauses)
    if code == "RF_ALTERED_SENSORIUM":
        historical = _has_phrase(clause, _PAST_TERMS)
        current_awareness = _has_phrase(
            same_clause_text + " " + later_text,
            ("conscious now", "now conscious", "awake now", "now awake",
             "alert now", "now alert", "normal now", "back to normal"),
        )
        current_danger = _has_phrase(
            same_clause_text + " " + later_text,
            ("unconscious now", "unresponsive now", "not responding now", "confused now"),
        )
        return historical and current_awareness and not current_danger
    if code in {"RF_CHEST_PAIN_CARDIAC", "RF_RESP_DISTRESS"}:
        historical = _has_phrase(clause, _PAST_TERMS)
        resolved = _has_phrase(same_clause_text + " " + later_text, _RESOLVED_TERMS)
        later_symptom = _has_phrase(later_text, RF_KEYWORDS.get(code, []))
        return historical and resolved and not later_symptom
    if code == "RF_SEIZURE":
        old_history = _has_phrase(
            clause,
            ("yesterday", "last night", "last week", "last year", "years ago",
             "months ago", "as a child", "history of"),
        )
        recent_event = _has_phrase(
            clause,
            ("hour ago", "hours ago", "within the last few hours", "just now",
             "seizure now", "fit now", "fits now", "convulsing now",
             "convulsions now", "having a seizure now", "having fits now",
             "currently having a seizure", "currently having fits",
             "currently convulsing", "currently fitting", "seizure again",
             "fit again", "fits again", "convulsing again"),
        )
        later_seizure = _has_phrase(later_text, RF_KEYWORDS.get(code, []))
        return old_history and not recent_event and not later_seizure
    return False


@lru_cache(maxsize=65536)
def _has_current_phrase_cached(
    text: str,
    phrases: tuple[str, ...],
    code: str,
) -> bool:
    clauses = _split_clauses(text)
    for clause_index, clause in enumerate(clauses):
        for phrase in phrases:
            for start, _ in _phrase_matches(clause, phrase):
                if _NEGATION.search(clause[:start]):
                    continue
                if _is_explicitly_other_subject(text, clause, start):
                    continue
                if _historical_hit_is_resolved(
                    code, clauses, clause_index, clause, start
                ):
                    continue
                return True
    return False


def _has_current_phrase(text: str, phrases: Sequence[str], code: str) -> bool:
    return _has_current_phrase_cached(str(text), tuple(phrases), code)


def number(value: Any) -> Optional[float]:
    if value is None or value == "":
        return None
    try:
        result = float(value)
        return result if math.isfinite(result) else None
    except (TypeError, ValueError):
        return None


def _duration_days(value: Any) -> Optional[float]:
    text = _normalize_text(value)
    match = re.search(
        r"\b(\d+(?:\.\d+)?)\s*(?:days?|dni|din|roo?ju(?:la|lu)?)\b",
        text,
    )
    if match is None:
        match = re.search(r"\b(\d+(?:\.\d+)?)(?:din|d)\b", text)
    if match is not None:
        return number(match.group(1))

    spoken_numbers = {
        "do": 2, "two": 2, "teen": 3, "three": 3,
        "chaar": 4, "char": 4, "four": 4,
        "paanch": 5, "panch": 5, "five": 5,
        "chhe": 6, "che": 6, "six": 6,
        "saat": 7, "sat": 7, "seven": 7,
    }
    spoken_pattern = "|".join(sorted(spoken_numbers, key=len, reverse=True))
    match = re.search(
        rf"\b({spoken_pattern})\s*(?:days?|dni|din|roo?ju(?:la|lu)?)\b",
        text,
    )
    return float(spoken_numbers[match.group(1)]) if match else None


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
            return None, None, False
        if s - d < 20:
            d = None
    return s, d, s is not None and d is not None


def resolve_age(payload: Dict[str, Any]) -> Optional[float]:
    age_months = number(payload.get("age_months"))
    if age_months is not None:
        return age_months / 12.0 if age_months >= 0 else None
    age = number(payload.get("age_years"))
    if age is None:
        age = number(payload.get("age"))
    return age if age is not None and age >= 0 else None


def pregnancy_status(payload: Dict[str, Any]) -> bool:
    value = str(payload.get("pregnant") or payload.get("pregnancy_status") or "").strip().upper()
    if value in {"Y", "YES", "TRUE", "PREGNANT"}:
        return True
    return payload.get("hx_pregnant") == 1


def language_review_reason(payload: Dict[str, Any], complaint: str) -> Optional[str]:
    """Fail to clinician review when the current rule lexicon cannot interpret the language."""
    declared = str(payload.get("language") or "").strip().casefold()
    supported = {"", "unknown", "english", "en", "hindi", "hi", "hinglish"}
    if declared not in supported:
        return f"Automated symptom interpretation is not verified for {declared or 'the selected language'}; nurse or interpreter review is required."

    # Native script presence is a stronger signal than the UI's optional language field.
    if any("\u0c00" <= character <= "\u0c7f" for character in complaint):
        return "Native Telugu symptom text is not covered by a validated MedQ vocabulary; nurse or interpreter review is required."
    # Conservative markers already present in the rule lexicon. This is not a
    # language detector; it only prevents known Romanised Telugu inputs from
    # silently receiving a routine result.
    normalized = _normalize_text(complaint)
    if any(f" {marker} " in f" {normalized} " for marker in TELUGU_ROMAN_MARKERS):
        return "Romanised Telugu symptom text is not covered by a validated MedQ vocabulary; nurse or interpreter review is required."
    if any(
        "\u0b80" <= character <= "\u0bff" or
        "\u0980" <= character <= "\u09ff" or
        "\u0c80" <= character <= "\u0cff" or
        "\u0d00" <= character <= "\u0d7f"
        for character in complaint
    ):
        return "The symptom script is not covered by a validated MedQ vocabulary; nurse or interpreter review is required."
    return None


def detect_script(complaint: str) -> str:
    ranges = (
        ("Telugu", "\u0c00", "\u0c7f"),
        ("Devanagari", "\u0900", "\u097f"),
        ("Tamil", "\u0b80", "\u0bff"),
        ("Bengali", "\u0980", "\u09ff"),
        ("Kannada", "\u0c80", "\u0cff"),
        ("Malayalam", "\u0d00", "\u0d7f"),
    )
    for label, start, end in ranges:
        if any(start <= character <= end for character in complaint):
            return label
    if any(character.isascii() and character.isalpha() for character in complaint):
        return "Latin"
    return "Undetermined"


def extract_red_flags(
    text: str,
    age: Optional[float],
    temperature: Optional[float],
    pregnancy: bool = False,
    context: Optional[Dict[str, Any]] = None,
) -> List[str]:
    normalized = _normalize_text(text)
    context = context or {}
    history = _normalize_text(" ".join(
        str(context.get(key) or "")
        for key in ("known_conditions", "conditions", "current_medications", "medications")
    ))
    combined_context = f"{normalized} {history}"
    gestational_weeks = number(first_present(
        context.get("gestational_weeks"),
        context.get("gestational_age_weeks"),
        context.get("pregnancy_weeks"),
    ))
    pregnancy_context = pregnancy or _has_current_phrase(
        combined_context,
        (
            "pregnant", "pregnancy", "garbh", "garbhar", "garbhini", "pregnan",
            "after delivery", "postpartum", "prasav", "karpam", "pet se hoon",
            "pet se hu", "गर्भवती", "गर्भ में", "गर्भावस्था", "प्रसव के बाद",
        ),
        "pregnancy_context",
    )
    diabetic_context = _has_current_phrase(
        combined_context,
        ("diabetes", "diabetic", "type 1 diabetes", "type 2 diabetes", "t1dm", "t2dm",
         "dm", "dm2", "madhumeh", "sugar ki bimari", "insulin", "metformin",
         "glimepiride"),
        "diabetes_context",
    ) or _has_current_phrase(history, ["sugar"], "diabetes_context")
    has_fever = _has_current_phrase(
        text,
        ["fever", "feverish", "bukhar", "taap", "jwar", "jwaram", "jvaram", "jor"],
        "fever",
    )

    flags = {
        code for code, keywords in RF_KEYWORDS.items()
        if code not in {
            "RF_HIGH_FEVER_INFANT", "RF_CHEST_PAIN_CARDIAC", "RF_STROKE_SIGNS",
            "RF_PREGNANCY_BLEEDING", "RF_ECLAMPSIA_SIGNS",
            "RF_REDUCED_FETAL_MOVEMENT", "RF_POISONING", "RF_SNAKEBITE",
            "RF_SCORPION_STING", "RF_SEVERE_DEHYDRATION", "RF_CHILD_DANGER_SIGNS",
            "RF_SEPSIS_SIGNS", "RF_MENINGITIS_SIGNS", "RF_DENGUE_WARNING",
            "RF_SEVERE_BLEEDING", "RF_TRAUMA_MAJOR", "RF_ANAPHYLAXIS", "RF_DKA_SIGNS",
            "RF_HYPOGLYCAEMIA", "RF_HEAT_STROKE", "RF_ACUTE_ABDOMEN",
            "RF_BURNS_MAJOR", "RF_TESTICULAR_TORSION",
        } and _has_current_phrase(text, keywords, code)
    }

    direct_chest_pain = _has_current_phrase(text, [
        "chest pain", "chest mein dard", "seene mein dard", "chhati mein dard",
        "chest heaviness", "pressure in chest", "सीने में दर्द", "heart pain",
        "pain in chest", "chest heavy", "heavy feeling in centre of chest",
        "heavy feeling in center of chest", "seene mein bhaaripan",
        "chhati mein bhaaripan", "chhati mein bhaari", "chhati par bojh",
        "buke bhaari", "seene mein jakdan", "chati par bojh", "seene mein jakdan",
        "chati par bojh", "buk bhaari", "buk bhaari lagchhe",
        "nenju vali", "buke byatha", "buk byatha",
    ], "RF_CHEST_PAIN_CARDIAC")
    clearly_non_cardiac_pain = _has_current_phrase(text, [
        "after injury", "due to injury", "after a fall", "after coughing",
        "chest wall injury", "only when coughing", "pain when coughing",
        "after meals", "after a meal", "after eating", "after food",
        "khane ke baad", "khansi ke baad",
    ], "RF_CHEST_PAIN_CARDIAC")
    explicitly_elderly = _has_current_phrase(
        combined_context,
        ("elderly", "old man", "old woman", "aged patient", "senior citizen"),
        "age_context",
    )
    uneasy = _has_current_phrase(
        text, ["uneasy", "uneasiness", "ghabrahat", "restless uneasy"], "RF_CHEST_PAIN_CARDIAC"
    )
    epigastric_discomfort = _has_current_phrase(text, [
        "epigastric pain", "epigastric discomfort", "upper stomach burning",
        "stomach burning", "kadupulo manta", "gas in stomach", "gas problem",
        "sour belching", "belching", "acidity", "indigestion",
        "seene mein jalan", "pet mein jalan", "pet mein gas",
    ], "RF_CHEST_PAIN_CARDIAC")
    cardiac_associated_symptom = _has_current_phrase(text, [
        "sweating", "sweaty", "pasina", "breathless", "breathlessness",
        "viyarvi", "romba viyarvi", "shortness of breath", "difficulty breathing",
        "giddiness", "dizziness", "sar ghoom", "vomiting", "vaant", "vaandhi",
        "vaanthi", "nausea", "tiredness", "sorvaa", "sorvu",
    ], "RF_CHEST_PAIN_CARDIAC")
    autonomic_cluster = (
        _has_current_phrase(
            text, ["sweating", "sweaty", "pasina", "viyarvi"], "RF_CHEST_PAIN_CARDIAC"
        )
        and _has_current_phrase(
            text, ["vomiting", "vaant", "vaandhi", "dizziness", "giddiness"],
            "RF_CHEST_PAIN_CARDIAC",
        )
        and _has_current_phrase(
            text, ["weakness", "tiredness", "sorvaa", "sorvu", "breathlessness"],
            "RF_CHEST_PAIN_CARDIAC",
        )
    )
    cardiac_equivalent = (diabetic_context or explicitly_elderly) and (
        (uneasy and (cardiac_associated_symptom or epigastric_discomfort))
        or (epigastric_discomfort and cardiac_associated_symptom)
        or autonomic_cluster
    )
    if (direct_chest_pain and not clearly_non_cardiac_pain) or cardiac_equivalent:
        flags.add("RF_CHEST_PAIN_CARDIAC")

    lateral_weakness = _has_current_phrase(text, [
        "one sided weakness", "one side weakness", "one side weak", "one side cannot move",
        "one side of body weak", "one side of the body weak",
        "one side not moving", "ek taraf kamzori", "ek side kamzor", "haath mein jaan nahi",
        "haath kaam nahi kar raha", "right haath mein jaan nahi", "left haath mein jaan nahi",
    ], "RF_STROKE_SIGNS")
    direct_stroke = _has_current_phrase(text, [
        "face deviated", "mouth tilted", "muh tedha", "munh tedha", "slurred speech",
        "paralysis", "facial droop", "unable to speak", "cannot lift arm",
        "unable to lift arm", "chehra ek taraf tedha", "face tilted to one side",
        "bolne mein taklif", "चेहरा टेढ़ा", "बोलने में तकलीफ", "हाथ में जान नहीं",
    ], "RF_STROKE_SIGNS")
    if lateral_weakness or direct_stroke:
        flags.add("RF_STROKE_SIGNS")

    pregnancy_bleeding = _has_current_phrase(text, [
        "bleeding in pregnancy", "pregnancy mein bleeding", "garbh mein khoon",
        "vaginal bleeding", "bleeding from vagina", "bleeding while pregnant",
        "neeche se khoon", "khoon aa raha hai", "khoon jaa raha hai",
        "प्रसव के बाद खून", "गर्भ में खून", "गर्भावस्था में रक्तस्राव",
    ], "RF_PREGNANCY_BLEEDING")
    heavy_postpartum_bleeding = (
        _has_current_phrase(text, [
            "after delivery", "post delivery", "postpartum", "prasav ke baad",
            "प्रसव के बाद",
        ], "RF_PREGNANCY_BLEEDING")
        and _has_current_phrase(text, [
            "heavy bleeding", "bleeding a lot", "very heavy bleeding",
            "bahut khoon", "khoon bahut ja raha", "बहुत खून", "बहुत रक्त",
        ], "RF_PREGNANCY_BLEEDING")
    )
    if (pregnancy_context and pregnancy_bleeding) or heavy_postpartum_bleeding:
        flags.add("RF_PREGNANCY_BLEEDING")

    eclampsia_symptom = _has_current_phrase(text, [
        "eclampsia", "severe headache", "blurred vision", "upper abdominal pain",
        "face swelling", "hand swelling", "pregnancy headache", "seizure",
    ], "RF_ECLAMPSIA_SIGNS")
    pregnancy_over_20_weeks = (
        gestational_weeks is None or gestational_weeks > 20
        or _has_phrase(combined_context, ("recently delivered", "after delivery", "postpartum"))
    )
    if pregnancy_context and pregnancy_over_20_weeks and eclampsia_symptom:
        flags.add("RF_ECLAMPSIA_SIGNS")

    fetal_movement = _has_current_phrase(text, [
        "baby not moving", "baby movement reduced", "baby movements reduced",
        "baby movements less", "baby movement less", "baby movement less than before",
        "reduced fetal movement",
        "no fetal movement", "baby ki harkat kam", "kam harkat",
        "baal halat nahi", "kuzhandhai asaiyala",
    ], "RF_REDUCED_FETAL_MOVEMENT")
    third_trimester = (
        (gestational_weeks is not None and gestational_weeks >= 28)
        or _has_current_phrase(combined_context, [
            "third trimester", "7 months pregnant", "8 months pregnant",
            "pregnancy 7 months", "pregnancy 8 months", "pregnancy 9 months",
            "9 months pregnant", "seventh month pregnant", "eighth month pregnant",
            "ninth month pregnant", "7 mahinyanchi", "9 maasam karpam",
        ], "third_trimester")
    )
    if pregnancy_context and third_trimester and fetal_movement:
        flags.add("RF_REDUCED_FETAL_MOVEMENT")

    poison_exposure = _has_current_phrase(text, [
        "swallowed poison", "drank poison", "poison kha li", "zeher kha li",
        "poison kha liya", "zeher kha liya", "zehar kha liya",
        "zeher pi liya", "zehar pi liya", "zeher pee liya", "zehar pee liya",
        "pesticide ingestion", "swallowed pesticide", "drank pesticide",
        "keetnashak pee li", "tablets kha li", "took an overdose",
        "overdose of tablets", "took too many tablets", "swallowed rat poison",
        "ate rat poison", "took rat poison", "took rat killer",
        "rat killer paste", "chemical ingestion",
        "drank kerosene", "swallowed kerosene", "kerosene pee li",
        "phosphate wali dawai pee li", "phosphate wali dawa pee li",
    ], "RF_POISONING")
    spraying_exposure = _has_current_phrase(text, [
        "spraying pesticide", "sprayed pesticide", "spraying insecticide",
        "pesticide spray", "insecticide spray", "spraying crops",
    ], "RF_POISONING") and _has_current_phrase(text, [
        "vomiting", "nausea", "sweating", "dizziness", "breathing difficulty",
        "cold limbs", "frothing", "heavy secretions",
    ], "RF_POISONING")
    if poison_exposure or spraying_exposure:
        flags.add("RF_POISONING")
        if _has_current_phrase(text, [
            "after a fight", "after quarrel", "after an argument",
            "fight at home", "after a family fight",
            "jhagde ke baad", "ghar mein jhagda hua tha",
        ], "RF_SUICIDAL"):
            flags.add("RF_SUICIDAL")

    snake_bite = _has_current_phrase(text, [
        "snake bite", "snakebite", "snake bit me", "bitten by a snake",
        "bitten by snake", "paamu karichindi", "paambu kadichindi",
        "shaape kamrechhe", "saap chavla", "saap chavla aani",
        "saanp ne kaata", "saanp kaata",
        "saap ne kata", "paamu kadi", "paambu kadich", "साँप ने काटा",
    ], "RF_SNAKEBITE")
    if snake_bite:
        flags.add("RF_SNAKEBITE")

    scorpion_sting = _has_current_phrase(text, [
        "scorpion sting", "scorpion stung", "scorpion bite", "bichhu ne kaata",
        "bichhoo ne kata", "bichhu kaata", "vinchu stung", "बिच्छू ने काटा",
        "bichhu ne dank mara", "bichhu ne dank maara", "bichhu dank mara",
    ], "RF_SCORPION_STING")
    scorpion_symptoms = _has_current_phrase(text, [
        "sweating", "vomiting", "cold limbs", "cold clammy",
        "cold hands and feet", "haath pair thande", "thande pad gaye",
        "breathlessness", "difficulty breathing",
    ], "RF_SCORPION_STING")
    child_patient = (age is not None and age < 12) or _has_current_phrase(
        text, ["child", "baby", "infant", "toddler"], "child_context"
    )
    if scorpion_sting and (child_patient or scorpion_symptoms):
        flags.add("RF_SCORPION_STING")

    diarrhea = _has_current_phrase(text, [
        "diarrhea", "diarrhoea", "loose motion", "loose motions", "dast",
        "patle dast", "motions", "loose stool",
    ], "diarrhea")
    vomiting = _has_current_phrase(text, [
        "vomiting", "vomit", "ulti", "ultee", "vaant", "vaman",
    ], "vomiting")
    dehydration_sign = _has_current_phrase(text, [
        "sunken eyes", "unable to drink", "not drinking", "unable to breastfeed",
        "eyes sunken", "aankhen andar dhans", "aankhen dhans gayi",
        "aankhen dhans gwyi",
        "very little urine", "peshab bahut kam", "peshab kam", "peshab nahi",
        "fainting", "lethargic", "bilkul sust", "sust pada", "slow skin pinch",
        "severe dehydration", "vomiting everything", "very dull and sleepy",
    ], "RF_SEVERE_DEHYDRATION")
    if (diarrhea or vomiting) and dehydration_sign:
        flags.add("RF_SEVERE_DEHYDRATION")

    child_danger = _has_current_phrase(text, [
        "unable to drink", "not drinking", "unable to breastfeed",
        "vomiting everything", "lethargic", "bilkul sust", "sust pada",
        "convulsion", "convulsions", "not able to feed", "not taking feeds",
        "not taking feed", "not taking feeds", "feed nahi le rahi",
        "feed nahi le raha", "doodh nahi pee raha", "maa ka doodh nahi pee",
        "kuch bhi nahi pee raha", "not fully awake",
        "paani nahi pee raha", "paani bhi nahi pee raha",
        "pani nahi pee raha", "pani bhi nahi pee raha", "pani nahi pi raha",
        "paal kudikkala", "not drinking milk",
    ], "RF_CHILD_DANGER_SIGNS")
    young_child = (age is not None and age < 5) or _has_current_phrase(
        text, ["baby", "infant", "toddler"], "child_context"
    )
    if young_child and (child_danger or "RF_SEIZURE" in flags):
        flags.add("RF_CHILD_DANGER_SIGNS")

    sepsis_sign = _has_current_phrase(text, [
        "cold limbs", "cold hands and feet", "cold clammy", "clammy",
        "very little urine", "no urine", "urine not passed", "peshab bahut kam",
        "peshab kam",
    ], "RF_SEPSIS_SIGNS")
    chemotherapy = _has_current_phrase(
        combined_context, ["on chemotherapy", "chemotherapy", "chemo"], "chemotherapy"
    )
    sepsis_neck_stiffness = _has_current_phrase(
        text, ["neck stiffness", "stiff neck", "gardan akad", "gardan akdi"],
        "RF_SEPSIS_SIGNS",
    )
    fever_confusion = has_fever and _has_current_phrase(
        text, ["confused", "confusion", "unconscious", "unresponsive", "behosh"],
        "RF_SEPSIS_SIGNS",
    )
    if has_fever and (
        sepsis_sign or chemotherapy or
        (age is not None and age >= 15 and fever_confusion and not sepsis_neck_stiffness)
    ):
        flags.add("RF_SEPSIS_SIGNS")

    neck_stiffness = _has_current_phrase(text, [
        "neck stiffness", "stiff neck", "gardan akad", "gardan akdi",
        "meningitis", "encephalitis",
    ], "RF_MENINGITIS_SIGNS")
    child_fever_confusion = has_fever and age is not None and age < 15 and _has_current_phrase(
        text, ["confused", "confusion", "unconscious", "unresponsive", "behosh"],
        "RF_MENINGITIS_SIGNS",
    )
    post_fit_sleepiness_only = (
        age is not None and 0.5 <= age <= 5
        and _has_current_phrase(text, [
            "sleepy after fit", "drowsy after fit", "sleepy after seizure",
            "sleeping after seizure",
        ], "RF_MENINGITIS_SIGNS")
        and not _has_current_phrase(text, [
            "neck stiffness", "stiff neck", "unconscious", "unresponsive",
        ], "RF_MENINGITIS_SIGNS")
    )
    if has_fever and (
        neck_stiffness or (child_fever_confusion and not post_fit_sleepiness_only)
    ):
        flags.add("RF_MENINGITIS_SIGNS")

    dengue_warning = _has_current_phrase(text, [
        "persistent vomiting", "vomiting everything", "bleeding gums",
        "bleeding from gums", "gums bleeding", "gums se bleeding",
        "masoodon se khoon", "mawoodon se khoon", "masudo se khoon",
        "chigulla nunchi raktam", "chigullanu nunchi raktam",
        "nose bleed", "nosebleed",
        "black stools", "black stool", "abdominal pain", "stomach pain",
        "giddiness", "sar ghoom",
        "restlessness", "very weak", "no energy", "bilkul sust",
    ], "RF_DENGUE_WARNING")
    alternative_fever_source = _has_current_phrase(text, [
        "loose motion", "loose motions", "diarrhea", "diarrhoea",
        "burning urination", "urine infection", "vaginal discharge", "jaundice",
        "right lower abdominal pain", "lower abdominal pain", "pelvic pain",
    ], "RF_DENGUE_WARNING")
    duration_days = number(first_present(
        context.get("symptom_duration_days"),
        context.get("duration_days"),
        context.get("fever_duration_days"),
    ))
    if duration_days is None:
        duration_days = _duration_days(context.get("duration"))
    if duration_days is None:
        duration_days = _duration_days(normalized)
    fever_2_to_7_days = (
        duration_days is not None and 2 <= duration_days <= 7
    ) or _has_phrase(normalized, tuple(
        phrase
        for day in range(2, 8)
        for phrase in (f"{day} days", f"{day} day", f"{day} din")
    ))
    if has_fever and fever_2_to_7_days and dengue_warning and not alternative_fever_source:
        flags.add("RF_DENGUE_WARNING")

    trauma_event = _has_current_phrase(text, [
        "road accident", "truck accident", "bus accident", "motorcycle accident",
        "bike accident", "motorcycle se gir", "bike se gir", "bike se uchhal ke gir",
        "tez raftaar gaadi ne takkar", "fast vehicle collision", "high speed collision",
        "thrown off", "fell from roof", "fell from tree",
        "fall from height", "fell from first floor", "fell off first floor",
        "chhat se gir", "head injury", "sar mein chot", "sar pe ghaav",
        "head wound", "accident",
        "hit by a vehicle", "vehicle hit",
    ], "RF_TRAUMA_MAJOR")
    road_accident = _has_current_phrase(text, [
        "road accident", "truck accident", "bus accident", "motorcycle accident",
        "bike accident", "motorcycle se gir", "bike se gir", "bike se uchhal ke gir",
        "tez raftaar gaadi ne takkar", "fast vehicle collision", "high speed collision",
        "highway pe bike", "tez raftaar gaadi", "hit by a vehicle", "vehicle hit",
        "accident",
    ], "RF_TRAUMA_MAJOR")
    high_risk_trauma = (
        _has_current_phrase(text, [
            "truck accident", "bus accident", "motorcycle accident", "bike accident",
            "thrown off", "fell from roof", "fell from tree", "fall from height",
            "fell from first floor", "fell off first floor", "chhat se gir",
            "high speed", "tez raftaar", "injuries at many places", "kai jagah chot",
            "cannot get up", "unable to get up", "uth nahi pa rahe",
        ], "RF_TRAUMA_MAJOR")
        or (
            road_accident
            and _has_current_phrase(text, [
                "head injury", "sar mein chot", "bleeding will not stop",
                "blood will not stop", "injuries at many places", "cannot get up",
                "unable to get up", "thrown off", "sar pe ghaav", "head wound",
            ], "RF_TRAUMA_MAJOR")
        )
        or (
            _has_current_phrase(text, ["head injury", "sar mein chot"], "RF_TRAUMA_MAJOR")
            and _has_current_phrase(text, [
                "blackout", "memory loss", "cannot remember", "kuch yaad nahi",
                "vomiting", "unconscious", "confused", "confusion",
                "blood will not stop",
            ], "RF_TRAUMA_MAJOR")
        )
        or _has_current_phrase(text, [
            "blood will not stop", "bleeding will not stop", "bleeding a lot",
            "khoon ruk nahi raha", "khoon band nahi ho raha",
        ], "RF_TRAUMA_MAJOR")
    )
    if trauma_event and high_risk_trauma:
        flags.add("RF_TRAUMA_MAJOR")

    allergic_context = _has_current_phrase(
        text, ["allergic reaction", "allergy", "anaphylaxis"], "RF_ANAPHYLAXIS"
    )
    allergic_swelling = _has_current_phrase(text, [
        "lips swollen", "swollen lips", "hont sooj gaye", "honth sooj gaye",
        "tongue swollen", "swollen tongue", "jeebh sooj", "face swollen",
        "swollen face", "muh sooj",
    ], "RF_ANAPHYLAXIS")
    hives = _has_current_phrase(
        text, ["hives", "pitti uchhli", "pitti nikli", "urticaria"], "RF_ANAPHYLAXIS"
    )
    acute_reaction = _has_current_phrase(
        text, ["after injection", "after medicine", "suddenly", "just now", "abhi abhi"],
        "RF_ANAPHYLAXIS",
    )
    allergic_context = allergic_context or (
        allergic_swelling and (hives or acute_reaction)
    ) or (
        hives and _has_current_phrase(
            text, ["breathing difficulty", "shash nite koshto", "shash kshto hochhe"],
            "RF_ANAPHYLAXIS",
        )
    )
    allergic_sign = _has_current_phrase(text, [
        "lips swollen", "swollen lips", "tongue swollen", "swollen tongue",
        "face swollen", "swollen face", "throat closing", "throat tight",
        "breathing difficulty", "cannot breathe", "hont sooj gaye",
        "honth sooj gaye", "jeebh sooj", "muh sooj", "shash kshto hochhe",
    ], "RF_ANAPHYLAXIS")
    if allergic_context and allergic_sign:
        flags.add("RF_ANAPHYLAXIS")

    high_sugar = _has_current_phrase(text, [
        "very high sugar", "blood sugar high", "sugar very high", "sugar 500",
        "high glucose", "blood glucose high", "sugar badhi", "sugar bhot badhi",
        "dka",
    ], "RF_DKA_SIGNS")
    ketoacidosis_sign = _has_current_phrase(text, [
        "deep breathing", "rapid deep breathing", "tez saans", "saans jaldi",
        "vomiting", "abdominal pain",
        "stomach pain", "pet dard", "pet mein dard", "kadupu noppi",
        "drowsy", "fruity breath",
    ], "RF_DKA_SIGNS")
    vomiting_with_dka_symptom = (
        _has_current_phrase(text, ["vomiting", "vomit", "ulti"], "RF_DKA_SIGNS")
        and _has_current_phrase(text, [
            "abdominal pain", "stomach pain", "pet dard", "pet mein dard",
            "kadupu noppi", "deep breathing", "tez saans", "saans jaldi",
            "drowsy", "fruity breath",
        ], "RF_DKA_SIGNS")
    )
    if diabetic_context and ketoacidosis_sign and (high_sugar or vomiting_with_dka_symptom):
        flags.add("RF_DKA_SIGNS")

    low_sugar_symptom = _has_current_phrase(text, [
        "shaking", "shaky", "haath kaanp", "kaanp rahi", "sweating",
        "pasina", "confused", "odd behaviour", "unconscious",
    ], "RF_HYPOGLYCAEMIA")
    on_diabetes_treatment = _has_current_phrase(
        combined_context,
        [
            "insulin", "sugar tablet", "glucose tablet", "glimepiride",
            "gliclazide", "glucochand",
        ],
        "diabetes_medication",
    )
    if diabetic_context and on_diabetes_treatment and low_sugar_symptom:
        flags.add("RF_HYPOGLYCAEMIA")

    heat_exposure = _has_current_phrase(
        text, ["heat exposure", "heat stroke", "hot sun", "sun exposure", "extreme heat"],
        "RF_HEAT_STROKE",
    )
    very_hot = _has_current_phrase(
        text, ["very hot", "hot body", "body very hot"], "RF_HEAT_STROKE"
    )
    heat_cns_sign = _has_current_phrase(
        text, ["confused", "confusion", "collapse", "unconscious", "unresponsive"],
        "RF_HEAT_STROKE",
    )
    if heat_exposure and very_hot and heat_cns_sign:
        flags.add("RF_HEAT_STROKE")
        flags.discard("RF_SEPSIS_SIGNS")
        flags.discard("RF_MENINGITIS_SIGNS")

    acute_abdominal_pain = _has_current_phrase(text, [
        "severe abdominal pain", "severe stomach pain", "acute abdominal pain",
        "pet mein bahut tez dard", "stomach pain severe",
        "unbearable stomach pain", "pet mein bahut dard", "pet me bahut dard",
    ], "RF_ACUTE_ABDOMEN")
    abdominal_emergency_sign = _has_current_phrase(text, [
        "hard abdomen", "distended abdomen", "stuck hernia", "no stool",
        "no gas", "gas not passing", "stool not passing", "gaanth andar nahi",
        "gas band", "stool and gas not passing", "belly hard like a board",
        "abdomen hard like a board", "hard abdomen like a board", "rigid abdomen",
    ], "RF_ACUTE_ABDOMEN")
    painful_hernia = _has_current_phrase(
        text, ["stuck painful hernia", "painful stuck hernia"], "RF_ACUTE_ABDOMEN"
    )
    irreducible_painful_hernia = (
        _has_current_phrase(text, [
            "hernia will not go back in", "hernia wont go back in",
            "hernia cannot be pushed back", "hernia not reducible",
            "hernia andar nahi ja raha", "hernia andar nahi ja rahi",
            "gaanth andar nahi ja rahi", "gaanth andar nahi ja raha",
        ], "RF_ACUTE_ABDOMEN")
        and _has_current_phrase(text, [
            "severe pain", "very painful", "unbearable pain",
            "bahut dard", "bht dard",
        ], "RF_ACUTE_ABDOMEN")
    )
    missed_period_pain = (
        _has_current_phrase(text, [
            "missed period", "missed periods", "periods missed", "no periods since",
            "period miss ho gaya", "period is late",
            "period nahi aaya", "mahwari ruki hui", "mahina nahi aaya",
            "mahina nahi aayi",
        ], "RF_ACUTE_ABDOMEN")
        and _has_current_phrase(text, [
            "severe one sided pain", "severe one-sided pain", "right lower abdominal pain",
            "left lower abdominal pain", "one side pelvic pain",
            "severe pain one side of lower tummy", "pain one side of lower tummy",
            "severe pain on one side of lower abdomen",
            "ek taraf bahut tez dard", "neeche pet mein ek taraf bahut tez dard",
            "pedu mein ek taraf bahut tez dard",
        ], "RF_ACUTE_ABDOMEN")
    )
    if (
        (acute_abdominal_pain and abdominal_emergency_sign)
        or painful_hernia
        or irreducible_painful_hernia
        or missed_period_pain
    ):
        flags.add("RF_ACUTE_ABDOMEN")

    burns_major = _has_current_phrase(text, [
        "large burn", "large burns", "face burn", "burn on face", "chest burn",
        "burn on chest", "burns", "jal gay", "burned", "burnt",
    ], "RF_BURNS_MAJOR")
    major_burn_context = _has_current_phrase(text, [
        "large burn", "large burns", "face burn", "burn on face", "chest burn",
        "burn on chest", "breathing difficulty", "burns over body", "badly burned",
        "badly burnt", "jhulsa",
    ], "RF_BURNS_MAJOR")
    if burns_major and major_burn_context:
        flags.add("RF_BURNS_MAJOR")

    severe_bleeding = _has_current_phrase(text, [
        "vomiting blood", "blood in vomit", "khoon ki ulti", "black stool",
        "black tarry stool", "kaali tatti", "large amounts of blood",
        "coughing up large amounts of blood", "coughing up a lot of blood",
        "coughing up lots of blood", "blood will not stop", "bleeding will not stop",
        "khansi ke saath bohot khoon", "khaansi ke saath bohot khoon",
        "khansi se bahut khoon", "irumalla nraya ratham",
        "खाँसी के साथ बहुत खून", "खांसी के साथ बहुत खून",
        "खाँसी से बहुत खून", "खांसी से बहुत खून",
    ], "RF_SEVERE_BLEEDING")
    if severe_bleeding:
        flags.add("RF_SEVERE_BLEEDING")

    sudden_testicular_pain = _has_current_phrase(text, [
        "sudden severe testicular pain", "sudden severe testicle pain",
        "sudden severe scrotal pain", "achanak tez andkosh dard",
        "achanak andkosh mein bahut tez dard",
    ], "RF_TESTICULAR_TORSION")
    if sudden_testicular_pain:
        flags.add("RF_TESTICULAR_TORSION")

    if age is not None and age < 0.25 and temperature is not None and temperature >= 38:
        flags.add("RF_HIGH_FEVER_INFANT")
    return sorted(flags)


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
    language_reason = language_review_reason(payload, chief)
    raw_age = first_present(
        payload.get("age_months"),
        payload.get("age_years"),
        payload.get("age"),
    )
    age_value = number(raw_age)
    invalid_age = has_input(raw_age) and (age_value is None or age_value < 0)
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
    reversed_bp = (
        raw_s is not None
        and raw_d is not None
        and clean_vital(raw_s, 20, 260) is not None
        and clean_vital(raw_d, 20, 260) is not None
        and raw_s < raw_d
    )
    if (has_input(payload.get("bp_systolic")) or
            has_input(payload.get("bp_diastolic"))) and not bp_pair_valid:
        invalid_vitals.append({
            "name": "blood_pressure",
            "values": {"systolic": raw_s, "diastolic": raw_d},
            "reason": (
                "Systolic value is lower than diastolic value"
                if reversed_bp else "Incomplete or implausible blood-pressure pair"
            ),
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
    text = _normalize_text(chief)
    flags = extract_red_flags(chief, age, temp, pregnancy, payload)
    language_processing = {
        "original_text": chief,
        "declared_language": str(payload.get("language") or "Unknown"),
        "detected_script": detect_script(chief),
        "normalized_text": text,
        "extracted_concepts": list(flags),
        "confidence": None,
        "interpretation_status": "unsupported_needs_human_review" if language_reason else "partial_rule_based",
        "uncertainty_reason": language_reason,
    }

    warnings: List[str] = []
    override_reasons: List[str] = []
    if invalid_age:
        warnings.append("Age is invalid; verify age before applying age-dependent rules.")
    if reversed_bp:
        warnings.append("Reversed blood-pressure readings; recheck and escalate for manual verification.")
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
        "age_verification_required": invalid_age,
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
    uncontrolled_bleeding = _has_current_phrase(chief, [
        "wound bleeding will not stop", "blood will not stop",
        "bleeding will not stop",
    ], "RF_SEVERE_BLEEDING")
    critical_hypoglycemia = (
        "RF_HYPOGLYCAEMIA" in flags
        and _has_current_phrase(
            chief, ["confused", "drowsy", "unconscious", "odd behaviour"],
            "RF_HYPOGLYCAEMIA",
        )
    )
    severe_anaphylaxis = (
        "RF_ANAPHYLAXIS" in flags
        and _has_current_phrase(
            chief, ["throat closing", "collapse", "collapsed"],
            "RF_ANAPHYLAXIS",
        )
    )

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
    elif uncontrolled_bleeding or critical_hypoglycemia or severe_anaphylaxis:
        level = 1
        override_reasons.append("Critical red-flag presentation")
    elif any(term in low for term in [
        "unresponsive", "responds only to pain", "gasping", "blue lips",
        "massive bleeding", "throat closing", "convulsing now",
        "frothing", "cold clammy and weak",
    ]):
        level = 1
        override_reasons.append("Critical complaint indicator")

    if level is None and reversed_bp:
        level = 2
        override_reasons.append(
            "Reversed blood-pressure readings; escalate for manual verification"
        )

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
        abstention_reason = language_reason or "Insufficient usable clinical information"
        if language_reason:
            data_quality["assessment_sufficiency"] = "language_review_required"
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
            "language_processing": language_processing,
            "decision_policy": {
                "hard_vital_override": True,
                "missed_emergency_cost_multiplier": 20,
                "abstention_reason": "unassessable",
            },
            "assessment_method": "deterministic_rules_and_keyword_matching",
        }

    # Keep deterministic emergency findings, but do not turn unparsed language into
    # a routine result. Lower acuity interpretations require a nurse/interpreter.
    if language_reason and level not in (1, 2):
        abstention_reason = language_reason
        data_quality["assessable"] = False
        data_quality["assessment_sufficiency"] = "language_review_required"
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
            "warnings": warnings + [abstention_reason],
            "data_quality": data_quality,
            "language_processing": language_processing,
            "decision_policy": {
                "hard_vital_override": True,
                "missed_emergency_cost_multiplier": 20,
                "abstention_reason": "language_review_required",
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
        "language_processing": language_processing,
        "decision_policy": {
            "hard_vital_override": True,
            "missed_emergency_cost_multiplier": 20,
            "abstention_supported": True,
        },
        "assessment_method": "deterministic_rules_and_keyword_matching",
    }
