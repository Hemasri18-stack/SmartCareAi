
import pandas as pd
from pathlib import Path

# --------------------------------------------------
# 1. PATHS
# --------------------------------------------------

ROOT = Path(__file__).resolve().parents[2]

RED_FLAG_PATH = ROOT / "data" / "red_flag_codes.csv"

OUTPUT_DIR = ROOT / "FULL_CODE" / "nlp" / "reports"
OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

OUTPUT_PATH = OUTPUT_DIR / "red_flag_vocabulary_coverage.csv"


# --------------------------------------------------
# 2. PRELIMINARY COVERAGE ASSESSMENT
# --------------------------------------------------

coverage = {
    "RF_CHEST_PAIN_CARDIAC": (
        "Partial",
        "chest_pain",
        "Cardiac equivalents such as ghabrahat, sweating and epigastric discomfort"
    ),
    "RF_STROKE_SIGNS": (
        "Partial",
        "weakness",
        "Face droop, one-sided weakness and slurred speech"
    ),
    "RF_RESP_DISTRESS": (
        "Partial",
        "breathing_difficulty",
        "Severe respiratory distress, inability to speak and child chest indrawing"
    ),
    "RF_ALTERED_SENSORIUM": (
        "Missing",
        "",
        "Confusion, drowsiness, unresponsiveness and disorientation"
    ),
    "RF_SEIZURE": (
        "Missing",
        "",
        "Fits and convulsions"
    ),
    "RF_SEVERE_BLEEDING": (
        "Missing",
        "",
        "Vomiting blood, black stools and coughing blood"
    ),
    "RF_PREGNANCY_BLEEDING": (
        "Missing",
        "",
        "Vaginal bleeding during pregnancy and postpartum bleeding"
    ),
    "RF_ECLAMPSIA_SIGNS": (
        "Partial",
        "abdominal_pain",
        "Pregnancy context, severe headache, visual disturbance and facial swelling"
    ),
    "RF_REDUCED_FETAL_MOVEMENT": (
        "Missing",
        "",
        "Reduced or absent fetal movement"
    ),
    "RF_POISONING": (
        "Missing",
        "",
        "Pesticide, chemical and medication overdose exposure"
    ),
    "RF_SNAKEBITE": (
        "Missing",
        "",
        "Snakebite and exposure history"
    ),
    "RF_SCORPION_STING": (
        "Partial",
        "vomiting; breathing_difficulty",
        "Scorpion sting, sweating and cold limbs"
    ),
    "RF_SEVERE_DEHYDRATION": (
        "Partial",
        "diarrhoea; vomiting; urine_reduction; weakness",
        "Sunken eyes, inability to drink, lethargy and slow skin pinch"
    ),
    "RF_HIGH_FEVER_INFANT": (
        "Partial",
        "fever",
        "Age-specific infant fever threshold and age context"
    ),
    "RF_CHILD_DANGER_SIGNS": (
        "Partial",
        "vomiting; weakness",
        "Unable to drink, vomiting everything, lethargy and child-specific danger signs"
    ),
    "RF_SEPSIS_SIGNS": (
        "Partial",
        "fever; urine_reduction; weakness",
        "Cold clammy skin, fever with confusion and chemotherapy context"
    ),
    "RF_MENINGITIS_SIGNS": (
        "Partial",
        "fever",
        "Neck stiffness and age-dependent fever with altered consciousness"
    ),
    "RF_DENGUE_WARNING": (
        "Partial",
        "fever; abdominal_pain; vomiting",
        "Fever duration, warning signs, bleeding gums, giddiness and exclusion of alternative sources"
    ),
    "RF_SUICIDAL": (
        "Missing",
        "",
        "Self-harm thoughts, suicide attempts and intent"
    ),
    "RF_ACUTE_PSYCHOSIS_AGITATION": (
        "Missing",
        "",
        "Acute agitation, violent behaviour and danger to others"
    ),
    "RF_TRAUMA_MAJOR": (
        "Missing",
        "",
        "High-energy accidents, falls from height and head injury"
    ),
    "RF_ANAPHYLAXIS": (
        "Partial",
        "breathing_difficulty",
        "Lip, tongue and facial swelling and allergic exposure"
    ),
    "RF_DKA_SIGNS": (
        "Partial",
        "vomiting; abdominal_pain; breathing_difficulty",
        "Diabetes context, high glucose, deep breathing and drowsiness"
    ),
    "RF_HYPOGLYCAEMIA": (
        "Partial",
        "weakness",
        "Diabetes medication context, sweating, shaking and confusion"
    ),
    "RF_HEAT_STROKE": (
        "Partial",
        "weakness",
        "Heat exposure, very hot body, confusion and collapse"
    ),
    "RF_ACUTE_ABDOMEN": (
        "Partial",
        "abdominal_pain",
        "Abdominal distension, absent stool or gas and painful hernia"
    ),
    "RF_THUNDERCLAP_HEADACHE": (
        "Missing",
        "",
        "Sudden worst-ever headache"
    ),
    "RF_TESTICULAR_TORSION": (
        "Missing",
        "",
        "Sudden severe testicular pain"
    ),
    "RF_EYE_EMERGENCY": (
        "Missing",
        "",
        "Chemical eye exposure and sudden vision loss"
    ),
    "RF_BURNS_MAJOR": (
        "Missing",
        "",
        "Major burns, facial burns and inhalation injury"
    ),
}


# --------------------------------------------------
# 3. LOAD OFFICIAL RED-FLAG DEFINITIONS
# --------------------------------------------------

print("Loading official red-flag definitions...")

red_flags = pd.read_csv(RED_FLAG_PATH)

assert len(red_flags) == 30, (
    f"Expected 30 red flags, found {len(red_flags)}"
)

assert set(red_flags["code"]) == set(coverage.keys()), (
    "Coverage mapping does not match official red-flag codes."
)


# --------------------------------------------------
# 4. CREATE COVERAGE INVENTORY
# --------------------------------------------------

rows = []

for _, record in red_flags.iterrows():

    code = record["code"]
    status, related, missing = coverage[code]

    rows.append({
        "red_flag_code": code,
        "official_definition": record["definition"],
        "coverage_status": status,
        "related_existing_symptoms": related,
        "missing_clinical_concepts": missing
    })

inventory = pd.DataFrame(rows)


# --------------------------------------------------
# 5. SAVE REPORT
# --------------------------------------------------

inventory.to_csv(OUTPUT_PATH, index=False)

print("\n===== RED-FLAG VOCABULARY COVERAGE =====")
print(inventory[
    ["red_flag_code", "coverage_status",
     "related_existing_symptoms"]
].to_string(index=False))

print("\n===== COVERAGE SUMMARY =====")
print(inventory["coverage_status"].value_counts())

print("\nTotal red-flag concepts:", len(inventory))
print("Output saved to:")
print(OUTPUT_PATH)
