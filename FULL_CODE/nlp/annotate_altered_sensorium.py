
import pandas as pd
from pathlib import Path

# ============================================================
# 1. PATH CONFIGURATION
# ============================================================

ROOT = Path(__file__).resolve().parents[2]

INPUT_PATH = (
    ROOT / "FULL_CODE" / "nlp" / "reports"
    / "altered_sensorium_all_examples.csv"
)

OUTPUT_PATH = (
    ROOT / "FULL_CODE" / "nlp" / "reports"
    / "altered_sensorium_manual_review.csv"
)


# ============================================================
# 2. MANUAL ANNOTATIONS
#
# Each entry contains:
# evidence_phrase, clinical_concept, temporality, review_notes
#
# These are provisional linguistic annotations.
# ============================================================

ANNOTATIONS = {

    "OPD-027TK3ZP": (
        "confused, ulta seedha bol raha hai",
        "confusion",
        "current",
        "Alcohol use and withdrawal symptoms are contextual information."
    ),

    "OPD-02TYVKAX": (
        "ajeeb baatein kar rahi hai",
        "confusion",
        "current",
        "Fever and vomiting also reported."
    ),

    "OPD-06JLV3EU": (
        "behki behki baatein kar raha h",
        "confusion",
        "current",
        "Previous seizure; abnormal speech currently reported."
    ),

    "OPD-07BXHF24": (
        "tarpor theke ghumiye achhe",
        "drowsiness",
        "current",
        "Bengali transliteration; sleeping since seizure."
    ),

    "OPD-0M8744GF": (
        "not fully awake after fits",
        "reduced_response",
        "current",
        "Reduced alertness following a recent seizure."
    ),

    "OPD-0ND4P00B": (
        "tab se neend mein hai",
        "drowsiness",
        "current",
        "Sleeping since seizure."
    ),

    "OPD-12JSLXCW": (
        "GYAN NEI",
        "unresponsive",
        "current",
        "Bengali transliteration; one-sided numbness also reported."
    ),

    "OPD-17510ZMT": (
        "kisi ko pehchaan nahi raha",
        "disorientation",
        "current",
        "Does not recognise people; fever and vomiting also reported."
    ),

    "OPD-1HBRJRII": (
        "tarpor theke ghumiye achhe",
        "drowsiness",
        "current",
        "Bengali transliteration; sleeping since seizure."
    ),

    "OPD-1XJ7PJSX": (
        "होश नहीं है",
        "unresponsive",
        "current",
        "Devanagari expression indicating loss of consciousness."
    ),

    "OPD-34SV45IA": (
        "ab kuch yaad nahi",
        "memory_disturbance",
        "current",
        "Memory disturbance following head injury; consciousness status unclear."
    ),

    "OPD-4T70NBA2": (
        "not responding",
        "unresponsive",
        "current",
        "Ongoing convulsions and absent response reported."
    ),

    "OPD-4TNXJWKL": (
        "drowsy but answers when called",
        "reduced_response",
        "current",
        "Some responsiveness is preserved."
    ),

    "OPD-5GHREUKW": (
        "nt fully awwake after fits",
        "reduced_response",
        "current",
        "Reduced alertness after seizure; spelling errors present."
    ),

    "OPD-6MKQ8A0M": (
        "aankh nahi khol rahe, behosh",
        "unresponsive",
        "current",
        "Failure to open eyes and reported unconsciousness after poisoning."
    ),

    "OPD-6ZKP9NN8": (
        "बहकी-बहकी बातें कर रही है",
        "confusion",
        "current",
        "Abnormal or irrelevant speech; fever and vomiting."
    ),

    "OPD-7CTD9WBV": (
        "evarini gurthu pattatledu, spruha tappindi",
        "disorientation",
        "current",
        "Telugu transliteration; failure to recognise people and reported fainting."
    ),

    "OPD-8S0EN1MP": (
        "tarpor theke ghumiye achhe",
        "drowsiness",
        "current",
        "Bengali transliteration; sleeping since seizure."
    ),

    "OPD-95184EDI": (
        "sleepy since the fit",
        "drowsiness",
        "current",
        "Sleepiness following a recent seizure."
    ),

    "OPD-9BGF5QWU": (
        "kisi ko pehchaan nahi raha",
        "disorientation",
        "current",
        "Failure to recognise people after stopping alcohol."
    ),

    "OPD-A9BOAHUF": (
        "बहकी-बहकी बातें कर रही है",
        "confusion",
        "current",
        "Fever and abnormal speech reported."
    ),

    "OPD-AIHWL551": (
        "ab kuch yaad nahi",
        "memory_disturbance",
        "current",
        "Memory disturbance following head injury."
    ),

    "OPD-BF582A65": (
        "confused since morning",
        "confusion",
        "current",
        "Diabetes medication and skipped meal are contextual information."
    ),

    "OPD-CD5ANDAO": (
        "बहकी बातें कर रहा है",
        "confusion",
        "current",
        "Abnormal speech following head injury."
    ),

    "OPD-CM1GV3E9": (
        "appat nunchi mattuga undi",
        "drowsiness",
        "current",
        "Telugu transliteration; dazed or drowsy since seizure."
    ),

    "OPD-CSXG47IR": (
        "talking irrelevant",
        "confusion",
        "current",
        "Irrelevant speech; patient states they can manage."
    ),

    "OPD-DDOPFMH8": (
        "kisi ko pehchaan nahi raha",
        "disorientation",
        "current",
        "Failure to recognise people; breathing difficulty also reported."
    ),

    "OPD-E4LIV5R0": (
        "ab kuch yaad nahi",
        "memory_disturbance",
        "current",
        "Memory disturbance following head injury."
    ),

    "OPD-E6QGPBFD": (
        "ajeeb baatein kar rahe hai",
        "confusion",
        "current",
        "Abnormal speech after working in the sun."
    ),

    "OPD-ECAU9ZTY": (
        "talking irrelevant",
        "confusion",
        "current",
        "Child with fever and seizure-like movements."
    ),

    "OPD-FIIWHQPD": (
        "neend mein hai, bulane par halka jawab",
        "reduced_response",
        "current",
        "Responds weakly when called; breathing difficulty also reported."
    ),

    "OPD-FOW2FB4A": (
        "tab se sust padi hai",
        "drowsiness",
        "current",
        "Reduced activity or drowsiness following seizure."
    ),

    "OPD-G021PG0H": (
        "appuram adhukku apram mayakkamaa irukku",
        "drowsiness",
        "current",
        "Tamil transliteration; dazed or drowsy following seizure."
    ),

    "OPD-G9I3F2S5": (
        "shuddh nahi",
        "unresponsive",
        "current",
        "Marathi transliteration; loss of consciousness reported with one-sided weakness."
    ),

    "OPD-G9PRY78C": (
        "aankh nai khol raha, behosh",
        "unresponsive",
        "current",
        "Reported unconsciousness following poisoning."
    ),

    "OPD-GVXHFZ3O": (
        "",
        "no_evidence",
        "uncertain",
        "Complaint only says dikhana hai; no altered-consciousness evidence."
    ),

    "OPD-HTNOQ8RG": (
        "jhatke aale hote, tevhapasun sust aahe",
        "drowsiness",
        "current",
        "Marathi transliteration; reduced activity since seizure."
    ),

    "OPD-HWJNPV8R": (
        "neend mein hai, bulane par halka jawab",
        "reduced_response",
        "current",
        "Responds weakly when called after seizure."
    ),

    "OPD-HXDRSC9O": (
        "neend mein hai, bulane par halka jawab",
        "reduced_response",
        "current",
        "Reduced responsiveness following seizure."
    ),

    "OPD-HZ2CYL1Q": (
        "",
        "no_evidence",
        "uncertain",
        "Input is meaningless; no usable clinical evidence."
    ),

    "OPD-IKUP2I3Q": (
        "kisi ko pehchaan nahi rahi",
        "disorientation",
        "current",
        "Failure to recognise people."
    ),

    "OPD-J16LCVL6": (
        "tarpor theke ghumiye achhe",
        "drowsiness",
        "current",
        "Bengali transliteration; sleeping since seizure."
    ),

    "OPD-K0BYMI86": (
        "talking irrelevant",
        "confusion",
        "current",
        "Irrelevant speech; fever and vomiting also reported."
    ),

    "OPD-LP48RQYQ": (
        "tab se sust pada hai",
        "drowsiness",
        "current",
        "Reduced activity following seizure."
    ),

    "OPD-LSE1CQ52": (
        "ajeeb baatein kar rahi hai",
        "confusion",
        "current",
        "Abnormal speech with persistent fever."
    ),

    "OPD-MIFDIV6A": (
        "drowsy after that",
        "drowsiness",
        "current",
        "Drowsiness following seizure."
    ),

    "OPD-MLPP34CQ": (
        "confused hai, ulta seedha bol rahe hai",
        "confusion",
        "current",
        "Abnormal speech and confusion; breathing difficulty also reported."
    ),

    "OPD-NIA62LVQ": (
        "sleepy since the fit",
        "drowsiness",
        "current",
        "Sleepiness following seizure."
    ),

    "OPD-NY81T8CC": (
        "unresponsive, nt opening eys",
        "unresponsive",
        "current",
        "Unresponsive following insecticide exposure; spelling errors present."
    ),

    "OPD-O8V8RYCZ": (
        "behosh hai, jawab nahi de rahe",
        "unresponsive",
        "current",
        "Reported unconsciousness and absent response following poisoning."
    ),

    "OPD-OPMXLJJQ": (
        "spruha ledu",
        "unresponsive",
        "current",
        "Telugu transliteration; reported absence of consciousness during ongoing fits."
    ),

    "OPD-PAP3GVCN": (
        "mayakkamaa irukkaanga, pesala",
        "uncertain",
        "current",
        "Tamil transliteration; mayakkam is ambiguous and inability to speak may indicate a neurological deficit."
    ),

    "OPD-PT5QLQAB": (
        "hosh mein nahi hai",
        "unresponsive",
        "current",
        "Reported loss of consciousness with left-sided weakness."
    ),

    "OPD-QOTFHYPJ": (
        "unresponsive, not opning eyes",
        "unresponsive",
        "current",
        "Unresponsive with failure to open eyes; right-sided weakness."
    ),

    "OPD-R1TCGYDH": (
        "neend mein hai, bulane par halka jawab",
        "reduced_response",
        "current",
        "Some response to calling is preserved."
    ),

    "OPD-RGU1QNIW": (
        "evarini gurthu pattatledu",
        "disorientation",
        "current",
        "Telugu transliteration; failure to recognise people."
    ),

    "OPD-RGV5W3P6": (
        "tab se neend min hai",
        "drowsiness",
        "current",
        "Sleepiness following seizure; spelling error present."
    ),

    "OPD-RKP05Q92": (
        "sleepy since the fit",
        "drowsiness",
        "current",
        "Sleepiness following seizure."
    ),

    "OPD-S8SN7L72": (
        "drowsy after that",
        "drowsiness",
        "current",
        "Drowsiness following jerking movements."
    ),

    "OPD-SXM0XI6O": (
        "not fully awake after fits",
        "reduced_response",
        "current",
        "Reduced alertness following seizure."
    ),

    "OPD-T4NHX7S5": (
        "",
        "no_evidence",
        "uncertain",
        "Input only says na; no usable clinical evidence."
    ),

    "OPD-WMGNYX5F": (
        "unresponsive not opening eyes",
        "unresponsive",
        "current",
        "Unresponsive following reported poisoning."
    ),

    "OPD-YNMO66FO": (
        "uske baad se sust hai",
        "drowsiness",
        "current",
        "Reduced activity following seizure."
    ),

    "OPD-YTGQPFJT": (
        "not fuully awake after fiits",
        "reduced_response",
        "current",
        "Reduced alertness following seizure; spelling errors present."
    ),

    "OPD-Z615O74E": (
        "not responding",
        "unresponsive",
        "current",
        "Absent response following reported insecticide ingestion."
    ),

    "OPD-ZFU1N5FM": (
        "not recognising family members",
        "disorientation",
        "current",
        "Failure to recognise family members; fainting also reported."
    ),

    "OPD-ZLL7R3QI": (
        "hosh nahi hai, kuch bol nahi rahi",
        "unresponsive",
        "current",
        "Reported unconsciousness and inability to speak following poisoning."
    ),

    "OPD-ZR2SHW0Q": (
        "ajeeb baatein kar rahi hai",
        "confusion",
        "current",
        "Abnormal speech after working in the sun."
    ),

    "OPD-ZUQYAH3I": (
        "drowsy but answers when called",
        "reduced_response",
        "current",
        "Some responsiveness is preserved."
    )
}


# ============================================================
# 3. LOAD DATA
# ============================================================

print("Loading altered-sensorium dataset...")

data = pd.read_csv(INPUT_PATH)

print("Records loaded:", len(data))


# ============================================================
# 4. VALIDATE INPUT
# ============================================================

required_columns = [
    "visit_id",
    "red_flag_code",
    "chief_complaint",
    "triage_level",
    "true_emergency"
]

missing_columns = [
    col for col in required_columns
    if col not in data.columns
]

if missing_columns:
    raise ValueError(
        f"Missing required columns: {missing_columns}"
    )

if data["visit_id"].duplicated().any():
    raise ValueError("Duplicate visit IDs found.")

if set(data["visit_id"]) != set(ANNOTATIONS):
    missing = set(data["visit_id"]) - set(ANNOTATIONS)
    extra = set(ANNOTATIONS) - set(data["visit_id"])

    raise ValueError(
        f"Annotation ID mismatch.\n"
        f"Missing annotations: {missing}\n"
        f"Unknown annotation IDs: {extra}"
    )


# ============================================================
# 5. CREATE ANNOTATION COLUMNS
# ============================================================

annotation_columns = [
    "evidence_phrase",
    "clinical_concept",
    "temporality",
    "review_notes"
]

for column in annotation_columns:
    data[column] = ""


# ============================================================
# 6. APPLY ANNOTATIONS
# ============================================================

for index, row in data.iterrows():

    visit_id = row["visit_id"]

    evidence, concept, temporality, notes = (
        ANNOTATIONS[visit_id]
    )

    data.at[index, "evidence_phrase"] = evidence
    data.at[index, "clinical_concept"] = concept
    data.at[index, "temporality"] = temporality
    data.at[index, "review_notes"] = notes


# ============================================================
# 7. VALIDATE ANNOTATION RESULTS
# ============================================================

print("\n========== ANNOTATION SUMMARY ==========")

print("Total records:", len(data))

print("\nClinical concept distribution:")

print(
    data["clinical_concept"]
    .value_counts()
    .to_string()
)

print("\nTemporality distribution:")

print(
    data["temporality"]
    .value_counts()
    .to_string()
)

print(
    "\nRecords without evidence phrase:",
    (data["evidence_phrase"] == "").sum()
)

print(
    "Records marked uncertain:",
    (data["clinical_concept"] == "uncertain").sum()
)

print(
    "Records marked no_evidence:",
    (data["clinical_concept"] == "no_evidence").sum()
)


# ============================================================
# 8. SAVE COMPLETED ANNOTATIONS
# ============================================================

data.to_csv(OUTPUT_PATH, index=False)

print("\nAnnotation file saved successfully:")
print(OUTPUT_PATH)


# ============================================================
# 9. FINAL VERIFICATION
# ============================================================

verified = pd.read_csv(OUTPUT_PATH)

assert len(verified) == len(data)

assert verified["clinical_concept"].notna().all()

assert verified["temporality"].notna().all()

print("\n========== FINAL VERIFICATION ==========")

print("Records verified:", len(verified))
print("Annotation columns:", annotation_columns)
print("All records have annotation categories.")
print("Output file verified successfully.")
