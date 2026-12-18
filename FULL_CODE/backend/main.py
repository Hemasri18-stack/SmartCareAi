import json
import os
import sqlite3
import time
from uuid import uuid4
from pathlib import Path
from datetime import datetime
from typing import Any, Dict, List, Literal, Optional

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field, field_validator

from triage_engine import assess_payload, number


BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DB_PATH = os.environ.get("SMARTCARE_DB", os.path.join(BASE_DIR, "smartcare.db"))

app = FastAPI(title="MedQ API", version="1.0.0")
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=False,
    allow_methods=["*"],
    allow_headers=["*"],
)


def db():
    connection = sqlite3.connect(DB_PATH)
    connection.row_factory = sqlite3.Row
    connection.execute("PRAGMA foreign_keys = ON")
    return connection


def init_db():
    with db() as connection:
        connection.execute(
            """
            CREATE TABLE IF NOT EXISTS patients (
                id TEXT PRIMARY KEY,
                name TEXT NOT NULL,
                age_years REAL,
                sex TEXT,
                contact TEXT,
                chief_complaint TEXT,
                duration TEXT,
                severity TEXT,
                conditions TEXT,
                medications TEXT,
                payload TEXT NOT NULL,
                triage_level TEXT,
                department TEXT,
                status TEXT NOT NULL,
                wait_minutes INTEGER NOT NULL DEFAULT 0,
                red_flags TEXT,
                confidence REAL,
                assessment TEXT,
                created_at TEXT NOT NULL,
                updated_at TEXT NOT NULL
            )
            """
        )
        connection.execute(
            """
            CREATE TABLE IF NOT EXISTS nurse_alerts (
                id TEXT PRIMARY KEY,
                urgency TEXT NOT NULL,
                complaint TEXT NOT NULL,
                reason TEXT NOT NULL,
                language TEXT NOT NULL,
                created_at TEXT NOT NULL,
                acknowledged_at TEXT,
                patient_id TEXT REFERENCES patients(id)
            )
            """
        )
        alert_columns = {
            row["name"] for row in connection.execute("PRAGMA table_info(nurse_alerts)")
        }
        if "patient_id" not in alert_columns:
            connection.execute(
                "ALTER TABLE nurse_alerts ADD COLUMN patient_id TEXT REFERENCES patients(id)"
            )
        connection.execute(
            """
            CREATE UNIQUE INDEX IF NOT EXISTS idx_nurse_alerts_active_patient
            ON nurse_alerts(patient_id)
            WHERE patient_id IS NOT NULL AND acknowledged_at IS NULL
            """
        )


init_db()


class PatientInput(BaseModel):
    name: str = Field(min_length=1)
    age_years: Optional[float] = Field(default=None, ge=0, le=120)
    age: Optional[float] = None
    age_months: Optional[float] = Field(default=None, ge=0, le=24)
    sex: Optional[str] = None
    contact: Optional[str] = None
    chief_complaint: Optional[str] = None
    complaint: Optional[str] = None
    duration: Optional[str] = None
    severity: Optional[str] = None
    conditions: Optional[str] = None
    medications: Optional[str] = None
    bp_systolic: Optional[float] = None
    bp_diastolic: Optional[float] = None
    bp: Optional[str] = None
    pulse_bpm: Optional[float] = None
    pulse: Optional[float] = None
    temp_c: Optional[float] = None
    temp: Optional[float] = None
    spo2_pct: Optional[float] = None
    spo2: Optional[float] = None
    respiratory_rate: Optional[float] = None
    resp: Optional[float] = None
    pain_score: Optional[float] = None
    pain: Optional[float] = None
    pregnant: Optional[str] = None
    pregnancy_status: Optional[str] = None
    hx_pregnant: Optional[int] = None
    visit_id: Optional[str] = None

    @field_validator("age_years", "age", "bp_systolic", "bp_diastolic", "pulse_bpm", "pulse",
                     "temp_c", "temp", "spo2_pct", "spo2", "respiratory_rate", "resp",
                     "pain_score", "pain", "age_months", mode="before")
    @classmethod
    def empty_numeric_fields_to_none(cls, value):
        if value == "" or value is None:
            return None
        return value

    @field_validator("name")
    @classmethod
    def name_required(cls, value):
        value = value.strip()
        if not value:
            raise ValueError("Patient name is required")
        return value

    @field_validator("bp")
    @classmethod
    def validate_bp(cls, value):
        if not value:
            return value
        parts = str(value).replace("/", " ").split()
        if len(parts) != 2:
            raise ValueError("Blood pressure must use systolic/diastolic format")
        s, d = (number(part) for part in parts)
        if s is None or d is None:
            raise ValueError("Blood pressure must contain numeric values")
        return value


class StatusInput(BaseModel):
    status: str


class NurseAlertInput(BaseModel):
    urgency: Literal["emergency", "urgent", "review"]
    complaint: str = Field(min_length=1, max_length=2000)
    reason: str = Field(min_length=1, max_length=1000)
    language: str = Field(default="Unknown", max_length=40)
    alert_id: Optional[str] = Field(default=None, max_length=36)
    patient_id: Optional[str] = Field(default=None, max_length=64)


def value_or_alias(payload: Dict[str, Any], key: str, alias: str) -> Any:
    value = payload.get(key)
    return payload.get(alias) if value is None or value == "" else value


def normalize_patient(payload: Dict[str, Any]) -> Dict[str, Any]:
    normalized = dict(payload)
    normalized["age_years"] = value_or_alias(payload, "age_years", "age")
    if normalized["age_years"] is None and payload.get("age_months") is not None:
        normalized["age_years"] = float(payload["age_months"]) / 12.0
    normalized["chief_complaint"] = payload.get("chief_complaint") or payload.get("complaint")
    normalized["pulse_bpm"] = value_or_alias(payload, "pulse_bpm", "pulse")
    normalized["temp_c"] = value_or_alias(payload, "temp_c", "temp")
    normalized["spo2_pct"] = value_or_alias(payload, "spo2_pct", "spo2")
    normalized["respiratory_rate"] = value_or_alias(payload, "respiratory_rate", "resp")
    normalized["pain_score"] = value_or_alias(payload, "pain_score", "pain")
    if payload.get("hx_pregnant") == 1:
        normalized["pregnant"] = "Y"
    if normalized.get("bp_systolic") is None and payload.get("bp"):
        parts = str(payload["bp"]).replace("/", " ").split()
        if len(parts) == 2:
            normalized["bp_systolic"] = number(parts[0])
            normalized["bp_diastolic"] = number(parts[1])
    return normalized


def patient_from_row(row: sqlite3.Row) -> Dict[str, Any]:
    payload = json.loads(row["payload"])
    assessment = json.loads(row["assessment"]) if row["assessment"] else None
    is_abstained = row["triage_level"] == "ABSTAIN"
    return {
        "id": row["id"],
        "name": row["name"],
        "age": row["age_years"],
        "age_years": row["age_years"],
        "sex": row["sex"],
        "contact": row["contact"],
        "complaint": row["chief_complaint"],
        "chief_complaint": row["chief_complaint"],
        "arrival": datetime.fromisoformat(row["created_at"]).strftime("%H:%M"),
        "level": row["triage_level"] or "—",
        "triage_level": row["triage_level"],
        "department": None if is_abstained else row["department"] or "Pending review",
        "status": row["status"],
        "requires_nurse_assessment": is_abstained,
        "abstention_reason": (
            assessment.get("abstention_reason") if is_abstained and assessment else None
        ),
        "wait": row["wait_minutes"],
        "wait_minutes": row["wait_minutes"],
        "red_flags": json.loads(row["red_flags"]) if row["red_flags"] else [],
        "confidence": row["confidence"],
        "assessment": assessment,
        "created_at": row["created_at"],
        "payload": payload,
    }


@app.get("/health")
def health():
    return {"status": "ok", "service": "MedQ", "model": "safety-rule-and-NLP engine", "timestamp": datetime.now().isoformat()}


@app.get("/nurse-alerts")
def list_nurse_alerts():
    with db() as connection:
        rows = connection.execute(
            "SELECT * FROM nurse_alerts WHERE acknowledged_at IS NULL ORDER BY CASE urgency WHEN 'emergency' THEN 0 WHEN 'urgent' THEN 1 ELSE 2 END, created_at"
        ).fetchall()
    return [dict(row) for row in rows]


def highest_alert_urgency(existing: str, requested: str) -> str:
    urgency_rank = {"emergency": 0, "urgent": 1, "review": 2}
    return existing if urgency_rank[existing] <= urgency_rank[requested] else requested


@app.post("/nurse-alerts", status_code=201)
def create_nurse_alert(payload: NurseAlertInput):
    created_at = datetime.now().isoformat()
    alert_patient_id = payload.patient_id
    alert_urgency = payload.urgency
    with db() as connection:
        if payload.patient_id:
            patient = connection.execute(
                "SELECT id FROM patients WHERE id=?",
                (payload.patient_id,),
            ).fetchone()
            if patient is None:
                raise HTTPException(status_code=404, detail="Patient not found for nurse alert")
        if payload.alert_id:
            row = connection.execute(
                "SELECT urgency, patient_id FROM nurse_alerts WHERE id=? AND acknowledged_at IS NULL",
                (payload.alert_id,),
            ).fetchone()
            if row is None:
                raise HTTPException(status_code=404, detail="Active nurse alert not found for escalation")
            alert_urgency = highest_alert_urgency(row["urgency"], payload.urgency)
            result = connection.execute(
                "UPDATE nurse_alerts SET urgency=?, complaint=?, reason=?, language=?, created_at=? WHERE id=? AND acknowledged_at IS NULL",
                (alert_urgency, payload.complaint.strip(), payload.reason.strip(), payload.language.strip() or "Unknown", created_at, payload.alert_id),
            )
            if result.rowcount == 0:
                raise HTTPException(status_code=404, detail="Active nurse alert not found for escalation")
            alert_id = payload.alert_id
            alert_patient_id = row["patient_id"]
        elif payload.patient_id:
            candidate_id = str(uuid4())
            connection.execute(
                """
                INSERT INTO nurse_alerts (
                    id, urgency, complaint, reason, language, created_at, patient_id
                ) VALUES (?, ?, ?, ?, ?, ?, ?)
                ON CONFLICT(patient_id)
                WHERE patient_id IS NOT NULL AND acknowledged_at IS NULL
                DO UPDATE SET
                    urgency=CASE
                        WHEN nurse_alerts.urgency='emergency' OR excluded.urgency='emergency' THEN 'emergency'
                        WHEN nurse_alerts.urgency='urgent' OR excluded.urgency='urgent' THEN 'urgent'
                        ELSE 'review'
                    END,
                    complaint=excluded.complaint,
                    reason=excluded.reason,
                    language=excluded.language,
                    created_at=excluded.created_at
                """,
                (
                    candidate_id,
                    payload.urgency,
                    payload.complaint.strip(),
                    payload.reason.strip(),
                    payload.language.strip() or "Unknown",
                    created_at,
                    payload.patient_id,
                ),
            )
            row = connection.execute(
                "SELECT id, urgency FROM nurse_alerts WHERE patient_id=? AND acknowledged_at IS NULL",
                (payload.patient_id,),
            ).fetchone()
            alert_id = row["id"]
            alert_patient_id = payload.patient_id
            alert_urgency = row["urgency"]
        else:
            alert_id = str(uuid4())
            connection.execute(
                "INSERT INTO nurse_alerts (id, urgency, complaint, reason, language, created_at) VALUES (?, ?, ?, ?, ?, ?)",
                (alert_id, payload.urgency, payload.complaint.strip(), payload.reason.strip(), payload.language.strip() or "Unknown", created_at),
            )
    return {
        "id": alert_id,
        "urgency": alert_urgency,
        "complaint": payload.complaint.strip(),
        "reason": payload.reason.strip(),
        "language": payload.language.strip() or "Unknown",
        "created_at": created_at,
        "acknowledged_at": None,
        "patient_id": alert_patient_id,
    }


def create_abstention_alert(
    assessment: Dict[str, Any],
    complaint: Any,
    patient_id: Optional[str] = None,
    nurse_alert_id: Optional[str] = None,
) -> Dict[str, Any]:
    complaint_text = str(complaint or "").strip()[:2000] or "Complaint not provided"
    reason = assessment.get("abstention_reason") or "Insufficient usable clinical information"
    payload = NurseAlertInput(
        urgency="review",
        complaint=complaint_text,
        reason=reason,
        patient_id=patient_id,
    )
    if patient_id or not nurse_alert_id:
        return create_nurse_alert(payload)

    with db() as connection:
        row = connection.execute(
            "SELECT id FROM nurse_alerts WHERE id=? AND patient_id IS NULL AND acknowledged_at IS NULL",
            (nurse_alert_id,),
        ).fetchone()
    if row is None:
        return create_nurse_alert(payload)

    payload.alert_id = nurse_alert_id
    try:
        return create_nurse_alert(payload)
    except HTTPException as error:
        if error.status_code != 404:
            raise
        return create_nurse_alert(NurseAlertInput(
            urgency="review",
            complaint=complaint_text,
            reason=reason,
        ))


@app.patch("/nurse-alerts/{alert_id}/acknowledge")
def acknowledge_nurse_alert(alert_id: str):
    acknowledged_at = datetime.now().isoformat()
    with db() as connection:
        result = connection.execute(
            "UPDATE nurse_alerts SET acknowledged_at=? WHERE id=? AND acknowledged_at IS NULL",
            (acknowledged_at, alert_id),
        )
        if result.rowcount == 0:
            raise HTTPException(status_code=404, detail="Active nurse alert not found")
    return {"id": alert_id, "acknowledged_at": acknowledged_at}


@app.post("/predict")
def predict(payload: Dict[str, Any]):
    assessment = assess_payload(payload)
    nurse_alert_id = payload.get("nurse_alert_id")
    if assessment["triage_level"] == "ABSTAIN" and nurse_alert_id is not None:
        if not isinstance(nurse_alert_id, str) or not nurse_alert_id.strip() or len(nurse_alert_id) > 36:
            raise HTTPException(status_code=422, detail="nurse_alert_id must be a non-empty alert ID")
        nurse_alert_id = nurse_alert_id.strip()
    visit_id = payload.get("visit_id")
    linked_patient_id = None
    if visit_id:
        with db() as connection:
            row = connection.execute("SELECT id FROM patients WHERE id=?", (visit_id,)).fetchone()
            if row:
                level = assessment["triage_level"]
                level_value = str(level)
                status = patient_status_for_assessment(assessment)
                connection.execute(
                    "UPDATE patients SET payload=?, triage_level=?, department=?, status=?, red_flags=?, confidence=?, assessment=?, updated_at=? WHERE id=?",
                    (
                        json.dumps(payload),
                        level_value,
                        assessment["department"],
                        status,
                        json.dumps(assessment["red_flags"]),
                        assessment["confidence"],
                        json.dumps(assessment),
                        datetime.now().isoformat(),
                        visit_id,
                    ),
                )
                linked_patient_id = visit_id
    response = dict(assessment)
    if assessment["triage_level"] == "ABSTAIN":
        response["nurse_alert"] = create_abstention_alert(
            assessment,
            payload.get("chief_complaint") or payload.get("complaint"),
            linked_patient_id,
            nurse_alert_id,
        )
    return response


def patient_status_for_assessment(assessment: Dict[str, Any]) -> str:
    level = assessment["triage_level"]
    if level == "ABSTAIN":
        return "Nurse review"
    if level in (1, 2, "1", "2"):
        return "Clinical review"
    return "Waiting"


@app.get("/patients")
def list_patients():
    with db() as connection:
        rows = connection.execute("SELECT * FROM patients ORDER BY created_at DESC").fetchall()
    return [patient_from_row(row) for row in rows]


@app.post("/patients", status_code=201)
def create_patient(payload: PatientInput):
    data = normalize_patient(payload.model_dump())
    complaint = data.get("chief_complaint") or ""
    if not complaint.strip():
        raise HTTPException(status_code=422, detail="Chief complaint is required")
    if data.get("age_years") is None:
        raise HTTPException(status_code=422, detail="Age is required")

    assessment = assess_payload(data)
    level = assessment["triage_level"]
    patient_id = f"OPD-{int(time.time()*1000)}"
    now = datetime.now().isoformat()
    level_value = str(level)
    status = patient_status_for_assessment(assessment)

    with db() as connection:
        connection.execute(
            """
            INSERT INTO patients (
                id,name,age_years,sex,contact,chief_complaint,duration,severity,conditions,medications,
                payload,triage_level,department,status,wait_minutes,red_flags,confidence,assessment,created_at,updated_at
            ) VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)
            """,
            (
                patient_id, data["name"], data["age_years"], data.get("sex"), data.get("contact"),
                complaint, data.get("duration"), data.get("severity"), data.get("conditions"),
                data.get("medications"), json.dumps(data), level_value, assessment["department"],
                status, 0, json.dumps(assessment["red_flags"]), assessment["confidence"],
                json.dumps(assessment), now, now,
            ),
        )
    nurse_alert = None
    if level == "ABSTAIN":
        nurse_alert = create_abstention_alert(assessment, complaint, patient_id)
    with db() as connection:
        row = connection.execute("SELECT * FROM patients WHERE id=?", (patient_id,)).fetchone()
    response = {"patient": patient_from_row(row), "assessment": assessment}
    if nurse_alert is not None:
        response["nurse_alert"] = nurse_alert
    return response


@app.patch("/patients/{patient_id}/status")
def update_status(patient_id: str, payload: StatusInput):
    allowed = {
        "Waiting", "Clinical review", "Nurse review", "In consultation", "Completed", "Discharged",
    }
    if payload.status not in allowed:
        raise HTTPException(status_code=422, detail=f"Status must be one of: {sorted(allowed)}")
    with db() as connection:
        result = connection.execute(
            "UPDATE patients SET status=?, updated_at=? WHERE id=?",
            (payload.status, datetime.now().isoformat(), patient_id),
        )
        if result.rowcount == 0:
            raise HTTPException(status_code=404, detail="Patient not found")
        row = connection.execute("SELECT * FROM patients WHERE id=?", (patient_id,)).fetchone()
    return patient_from_row(row)


@app.get("/queue")
def queue():
    with db() as connection:
        rows = connection.execute(
            """
            SELECT * FROM patients
            WHERE status != 'Discharged'
            ORDER BY CASE
                WHEN triage_level = '1' THEN 1
                WHEN triage_level = '2' THEN 2
                WHEN status = 'Nurse review' THEN 3
                WHEN triage_level = '3' THEN 4
                WHEN triage_level = '4' THEN 5
                WHEN triage_level = '5' THEN 6
                ELSE 7
            END, created_at
            """
        ).fetchall()
    return [patient_from_row(row) for row in rows]


@app.get("/nurse-review-queue")
def nurse_review_queue():
    with db() as connection:
        rows = connection.execute(
            """
            SELECT * FROM patients
            WHERE status = 'Nurse review'
            ORDER BY created_at
            """
        ).fetchall()
    return [patient_from_row(row) for row in rows]


@app.get("/safety-policy")
def safety_policy():
    return {
        "missed_emergency_cost": 20,
        "under_triage_cost_per_level": 2,
        "over_triage_cost_per_level": 1,
        "over_triage_cost_cap": 4,
        "abstain_assessable_cost": 1.5,
        "abstain_emergency_or_unassessable_cost": 0,
        "hidden_emergency_levels": [1, 2],
        "priority_levels": {
            "1": "Resuscitation / immediate",
            "2": "Emergent / within 10-15 minutes",
            "3": "Urgent",
            "4": "Less urgent",
            "5": "Non-urgent",
        },
        "hard_override": True,
        "abstention_supported": True,
        "assessment_method": "deterministic_rules_and_keyword_matching",
        "confidence_calibrated": False,
        "class_probabilities_calibrated": False,
        "emergency_recall": "Reported by the official labeled/evaluation data, not inferred from live synthetic records.",
    }


@app.get("/evaluation")
def evaluation():
    project_root = Path(BASE_DIR).resolve().parent
    report_path = project_root / "evaluation" / "baseline_train_score.json"
    rule_engine_report_path = project_root / "evaluation" / "live_engine_holdout_score.json"
    wait_path = project_root / "evaluation" / "wait_reduction_report.json"
    report = json.loads(report_path.read_text(encoding="utf-8")) if report_path.exists() else None
    rule_engine_report = (
        json.loads(rule_engine_report_path.read_text(encoding="utf-8"))
        if rule_engine_report_path.exists()
        else None
    )
    wait = json.loads(wait_path.read_text(encoding="utf-8")) if wait_path.exists() else None
    if report is None and rule_engine_report is None:
        raise HTTPException(status_code=404, detail="No evaluation report is available")
    return {
        "dataset": "Labelled training data",
        "hidden_test_recall_available": False,
        "baseline": report,
        "rule_engine_holdout": rule_engine_report,
        "wait_reduction": wait,
        "disclaimer": "Hidden test emergency recall cannot be reported until hidden labels are evaluated.",
    }


@app.get("/analytics")
def analytics():
    with db() as connection:
        rows = connection.execute("SELECT * FROM patients").fetchall()
    patients = [patient_from_row(row) for row in rows]
    distribution = {str(level): 0 for level in range(1, 6)}
    departments: Dict[str, int] = {}
    for patient in patients:
        level = patient["triage_level"]
        if level in distribution:
            distribution[level] += 1
        department = patient["department"]
        if department:
            departments[department] = departments.get(department, 0) + 1
    waiting = sum(1 for patient in patients if patient["status"] != "Discharged")
    return {
        "patient_count": len(patients),
        "waiting": waiting,
        "triage_distribution": distribution,
        "department_workload": departments,
        "assessments": sum(1 for patient in patients if patient["assessment"]),
        "emergency_count": sum(1 for patient in patients if patient["triage_level"] in ("1", "2")),
        "abstain_count": sum(
            1 for patient in patients
            if patient["triage_level"] is None or patient["triage_level"] == "ABSTAIN"
        ),
        "missed_emergency_penalty": 20,
    }
