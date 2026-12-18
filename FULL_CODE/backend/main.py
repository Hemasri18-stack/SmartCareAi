import json
import hashlib
import hmac
import os
import re
import secrets
import sqlite3
import smtplib
import time
from contextlib import asynccontextmanager, contextmanager
from uuid import UUID, uuid4
from pathlib import Path
from datetime import datetime, timezone
from email.message import EmailMessage
from typing import Any, Dict, Iterator, List, Literal, Optional
from urllib.parse import urlparse

from fastapi import FastAPI, Header, HTTPException, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from pydantic import BaseModel, Field, field_validator

from triage_engine import assess_payload, number
from auth_security import hash_password, new_opaque_token, token_digest, verify_password


BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DB_PATH = os.environ.get("SMARTCARE_DB", os.path.join(BASE_DIR, "smartcare.db"))
SESSION_SECONDS = 8 * 60 * 60
REMEMBERED_SESSION_SECONDS = 14 * 24 * 60 * 60
PASSWORD_MIN_LENGTH = 6
PASSWORD_MAX_LENGTH = 128
RESET_TOKEN_SECONDS = 20 * 60
SMTP_HOST = os.environ.get("SMARTCARE_SMTP_HOST", "").strip()
SMTP_PORT = int(os.environ.get("SMARTCARE_SMTP_PORT", "587"))
SMTP_USERNAME = os.environ.get("SMARTCARE_SMTP_USERNAME", "").strip()
SMTP_PASSWORD = os.environ.get("SMARTCARE_SMTP_PASSWORD", "")
SMTP_FROM = os.environ.get("SMARTCARE_SMTP_FROM", "").strip()
FRONTEND_URL = os.environ.get("SMARTCARE_FRONTEND_URL", "http://127.0.0.1:5173").strip().rstrip("/")
ACCOUNT_ROLES = {"patient", "doctor", "admin"}
LOCAL_FRONTEND_ORIGIN = "http://127.0.0.1:5173"


def parse_cors_origins(value: str) -> List[str]:
    origins = []
    for candidate in value.split(","):
        origin = candidate.strip().rstrip("/")
        if not origin:
            continue
        parsed = urlparse(origin)
        try:
            port = parsed.port
        except ValueError as error:
            raise ValueError("SMARTCARE_CORS_ORIGINS contains an invalid port") from error
        is_local_http = (
            parsed.scheme == "http"
            and parsed.hostname in {"localhost", "127.0.0.1", "::1"}
        )
        if (
            "*" in origin
            or parsed.scheme not in {"https", "http"}
            or not parsed.hostname
            or parsed.username is not None
            or parsed.password is not None
            or parsed.path
            or parsed.query
            or parsed.fragment
            or (parsed.scheme != "https" and not is_local_http)
        ):
            raise ValueError(
                "SMARTCARE_CORS_ORIGINS must contain exact HTTPS origins "
                "(HTTP is allowed only for localhost development)"
            )
        normalized_host = f"[{parsed.hostname}]" if ":" in parsed.hostname else parsed.hostname
        normalized_origin = f"{parsed.scheme}://{normalized_host}"
        if port is not None and not (
            (parsed.scheme == "https" and port == 443)
            or (parsed.scheme == "http" and port == 80)
        ):
            normalized_origin += f":{port}"
        if normalized_origin not in origins:
            origins.append(normalized_origin)
    return origins


CORS_ALLOWED_ORIGINS = parse_cors_origins(
    os.environ.get("SMARTCARE_CORS_ORIGINS", LOCAL_FRONTEND_ORIGIN)
)


ASSESSMENT_QUESTION_LIMIT = 10
ASSESSMENT_QUESTION_KEYS = {
    "chief_complaint", "severity", "onset", "breathing", "can_speak",
    "blue_lips", "radiating", "faint", "sweating", "heart_history",
    "sudden", "weakness", "confusion", "fever", "hydration", "duration",
    "heart_condition", "medicines", "age",
}
SUPPORTED_CONVERSATION_LANGUAGES = {"en", "hi", "hinglish"}
ASSESSMENT_QUESTION_SEQUENCES = {
    "chest": (
        "severity", "onset", "breathing", "radiating", "faint", "sweating",
        "heart_history", "age",
    ),
    "breathing": (
        "severity", "onset", "can_speak", "blue_lips", "heart_condition", "age",
    ),
    "head": ("severity", "sudden", "weakness", "confusion", "fever", "age"),
    "fever": (
        "duration", "severity", "breathing", "confusion", "hydration",
        "heart_condition", "age",
    ),
    "default": (
        "severity", "onset", "breathing", "faint", "heart_condition",
        "medicines", "age",
    ),
}
ASSESSMENT_QUESTION_PATTERNS = (
    ("chest", re.compile(r"chest|heart pain|seene|सीने|छाती|chhati")),
    ("breathing", re.compile(r"breath|breathing|saans|सांस|दम घुट|asthma")),
    ("head", re.compile(r"headache|head pain|sir dard|सिर दर्द|सर दर्द|migraine")),
    ("fever", re.compile(r"fever|bukhar|बुखार|temperature")),
)
ASSESSMENT_QUESTION_TEXT = {
    "severity": "How severe is it: mild, moderate, or severe? If there is pain, give a score from 0 to 10.",
    "onset": "When did it start? Did it begin suddenly or gradually?",
    "breathing": "Are you short of breath now, or finding it hard to breathe?",
    "can_speak": "Can you speak a full sentence without stopping for breath?",
    "blue_lips": "Do your lips or face look blue or grey?",
    "radiating": "Does the chest discomfort spread to your arm, jaw, back, or shoulder?",
    "faint": "Have you fainted, nearly fainted, or become unusually dizzy?",
    "sweating": "Are you having cold sweats or nausea with the chest discomfort?",
    "heart_history": "Have you ever been told you have a heart condition or had a heart attack?",
    "sudden": "Did this severe headache start suddenly, like a thunderclap?",
    "weakness": "Do you have new weakness or numbness on one side, or trouble speaking?",
    "confusion": "Are you unusually confused, very drowsy, or difficult to wake?",
    "fever": "Do you have a fever, stiff neck, or a new rash?",
    "hydration": "Are you able to drink and pass urine as usual?",
    "duration": "How long have you had the fever or other symptoms?",
    "heart_condition": "Do you have any ongoing medical conditions, such as heart disease, diabetes, or asthma?",
    "medicines": "What medicines do you currently take, if any?",
    "age": "How old are you? If this is for a child, please give their age.",
}
AFFIRMATIVE_ANSWERS = (
    "yes", "yeah", "y", "haan", "han", "ji", "हां", "हाँ", "जी हां", "जी हाँ",
    "bilkul",
)
NEGATIVE_ANSWERS = (
    "no", "nope", "nahi", "nahin", "na", "नहीं", "जी नहीं",
)
UNKNOWN_ANSWERS = (
    "not sure", "unsure", "i don't know", "i do not know", "don't know",
    "do not know", "unknown", "prefer not to answer", "prefer not",
)
DANGER_ANSWER_SYMPTOMS = {
    "breathing": ("yes", "shortness of breath at rest"),
    "can_speak": ("no", "unable to speak full sentences due to breathlessness"),
    "blue_lips": ("yes", "blue lips or face"),
    "radiating": ("yes", "chest pain radiating to arm"),
    "faint": ("yes", "fainted or nearly fainted"),
    "sweating": ("yes", "cold sweats with symptoms"),
    "sudden": ("yes", "sudden severe headache"),
    "weakness": ("yes", "new one-sided weakness or speech difficulty"),
    "confusion": ("yes", "new confusion or difficulty waking"),
    "hydration": ("no", "unable to drink or pass urine normally"),
}


@asynccontextmanager
async def lifespan(_: FastAPI):
    init_db()
    yield


app = FastAPI(title="MedQ API", version="1.0.0", lifespan=lifespan)
app.add_middleware(
    CORSMiddleware,
    allow_origins=CORS_ALLOWED_ORIGINS,
    allow_credentials=True,
    allow_methods=["GET", "POST", "PATCH", "OPTIONS"],
    allow_headers=["Authorization", "Content-Type", "X-Assessment-Token", "Idempotency-Key", "X-CSRF-Token"],
)


def role_is_blocked(path: str, method: str, role: str) -> bool:
    if role == "patient":
        staff_only_prefixes = (
            "/nurse-alerts",
            "/queue",
            "/nurse-review-queue",
            "/analytics",
            "/evaluation",
            "/safety-policy",
            "/admin",
        )
        if path.startswith(staff_only_prefixes):
            return True
        if path == "/patients" and method != "GET":
            return True
        if path.startswith("/patients/") and path.endswith("/status"):
            return True
    if role == "doctor" and path.startswith(("/evaluation", "/admin")):
        return True
    return False


def authenticate_session_token(token: str) -> Optional[Dict[str, Optional[str]]]:
    digest = token_digest(token)
    now = int(time.time())
    with db() as connection:
        row = connection.execute(
            """SELECT s.user_id, u.full_name, u.email, u.role, u.status, u.patient_id
               FROM auth_sessions s JOIN users u ON u.id=s.user_id
               WHERE s.token_hash=? AND s.expires_at>?""",
            (digest, now),
        ).fetchone()
        if row is None or row["status"] != "active":
            return None
        return {
            "sub": row["user_id"],
            "user_id": row["user_id"],
            "name": row["full_name"],
            "email": row["email"],
            "role": row["role"],
            "patient_id": row["patient_id"],
        }


@app.middleware("http")
async def session_authentication_middleware(request: Request, call_next):
    is_cors_preflight = (
        request.method == "OPTIONS"
        and request.headers.get("origin")
        and request.headers.get("access-control-request-method")
    )
    if is_cors_preflight:
        return await call_next(request)
    public_paths = {
        "/health", "/docs", "/openapi.json", "/redoc",
        "/auth/register", "/auth/login", "/auth/csrf",
    }
    if request.url.path in public_paths:
        return await call_next(request)
    if request.method in {"POST", "PATCH", "PUT", "DELETE"}:
        if request.headers.get("origin") and request.headers.get("origin").rstrip("/") not in CORS_ALLOWED_ORIGINS:
            return JSONResponse(status_code=403, content={"detail": "Request origin is not allowed."})
        csrf = request.headers.get("x-csrf-token", "")
        if not csrf:
            return JSONResponse(status_code=403, content={"detail": "CSRF token required."})
    authorization = request.headers.get("authorization", "")
    scheme, separator, token = authorization.partition(" ")
    token = token.strip() if separator and scheme.casefold() == "bearer" else request.cookies.get("medq_session", "")
    if not token:
        return JSONResponse(status_code=401, content={"detail": "A valid MedQ session is required."})
    auth_context = authenticate_session_token(token)
    if auth_context is None:
        return JSONResponse(status_code=401, content={"detail": "Session expired or account unavailable. Sign in again."})
    request.state.auth_context = auth_context
    if role_is_blocked(
        request.url.path,
        request.method,
        auth_context["role"],
    ):
        return JSONResponse(status_code=403, content={"detail": "This action is not permitted for this MedQ role."})
    return await call_next(request)


@contextmanager
def db() -> Iterator[sqlite3.Connection]:
    connection = sqlite3.connect(DB_PATH)
    connection.row_factory = sqlite3.Row
    connection.execute("PRAGMA foreign_keys = ON")
    try:
        yield connection
        connection.commit()
    except Exception:
        connection.rollback()
        raise
    finally:
        connection.close()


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
            CREATE TABLE IF NOT EXISTS assessment_sessions (
                id TEXT PRIMARY KEY,
                request_id TEXT NOT NULL UNIQUE,
                token_hash TEXT NOT NULL,
                language TEXT NOT NULL,
                patient_id TEXT REFERENCES patients(id),
                question_count INTEGER NOT NULL DEFAULT 0
                    CHECK(question_count >= 0 AND question_count <= 10),
                questions_json TEXT NOT NULL DEFAULT '[]',
                responses_json TEXT NOT NULL DEFAULT '[]',
                complaint TEXT,
                age_years REAL,
                red_flags_json TEXT NOT NULL DEFAULT '[]',
                missing_information_json TEXT NOT NULL DEFAULT '[]',
                assessment_json TEXT,
                status TEXT NOT NULL DEFAULT 'active'
                    CHECK(status IN ('active', 'completed', 'interrupted', 'nurse_review')),
                interruption_reason TEXT,
                created_at TEXT NOT NULL,
                updated_at TEXT NOT NULL,
                completed_at TEXT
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
                patient_id TEXT REFERENCES patients(id),
                assessment_session_id TEXT REFERENCES assessment_sessions(id)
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
        if "assessment_session_id" not in alert_columns:
            connection.execute(
                "ALTER TABLE nurse_alerts ADD COLUMN assessment_session_id TEXT REFERENCES assessment_sessions(id)"
            )
        session_columns = {
            row["name"] for row in connection.execute("PRAGMA table_info(assessment_sessions)")
        }
        if "request_id" not in session_columns:
            connection.execute(
                "ALTER TABLE assessment_sessions ADD COLUMN request_id TEXT"
            )
        connection.execute(
            """
            CREATE UNIQUE INDEX IF NOT EXISTS idx_nurse_alerts_active_patient
            ON nurse_alerts(patient_id)
            WHERE patient_id IS NOT NULL AND acknowledged_at IS NULL
            """
        )
        connection.execute(
            """
            CREATE UNIQUE INDEX IF NOT EXISTS idx_nurse_alerts_active_assessment_session
            ON nurse_alerts(assessment_session_id)
            WHERE assessment_session_id IS NOT NULL AND acknowledged_at IS NULL
            """
        )
        connection.execute(
            """
            CREATE UNIQUE INDEX IF NOT EXISTS idx_assessment_sessions_request_id
            ON assessment_sessions(request_id)
            WHERE request_id IS NOT NULL
            """
        )
        connection.execute(
            """
            CREATE TABLE IF NOT EXISTS nurse_alert_assessments (
                assessment_id TEXT PRIMARY KEY,
                fingerprint TEXT NOT NULL,
                alert_id TEXT NOT NULL REFERENCES nurse_alerts(id),
                created_at TEXT NOT NULL
            )
            """
        )
        connection.execute(
            """
            CREATE TABLE IF NOT EXISTS nurse_alert_association_events (
                id TEXT PRIMARY KEY,
                alert_id TEXT NOT NULL REFERENCES nurse_alerts(id),
                previous_patient_id TEXT REFERENCES patients(id),
                patient_id TEXT NOT NULL REFERENCES patients(id),
                linked_by_sub TEXT NOT NULL,
                linked_by_role TEXT NOT NULL,
                source TEXT NOT NULL CHECK(source IN ('assessment_retry', 'staff_link')),
                linked_at TEXT NOT NULL
            )
            """
        )
        connection.execute(
            """
            CREATE INDEX IF NOT EXISTS idx_nurse_alert_assessments_alert_id
            ON nurse_alert_assessments(alert_id)
            """
        )
        connection.execute(
            """
            CREATE INDEX IF NOT EXISTS idx_nurse_alert_association_events_alert_id
            ON nurse_alert_association_events(alert_id, linked_at)
            """
        )
        connection.execute(
            """
            CREATE TABLE IF NOT EXISTS users (
                id TEXT PRIMARY KEY,
                full_name TEXT NOT NULL,
                email TEXT NOT NULL COLLATE NOCASE UNIQUE,
                password_hash TEXT NOT NULL,
                phone TEXT,
                role TEXT NOT NULL CHECK(role IN ('patient', 'doctor', 'admin')),
                status TEXT NOT NULL CHECK(status IN ('active', 'pending_approval', 'deactivated')),
                patient_id TEXT REFERENCES patients(id),
                registered_at TEXT NOT NULL,
                doctor_approved_at TEXT,
                doctor_approved_by TEXT REFERENCES users(id),
                CHECK(role != 'doctor' OR status != 'active' OR doctor_approved_at IS NOT NULL)
            )
            """
        )
        connection.execute("CREATE INDEX IF NOT EXISTS idx_users_role_status ON users(role, status)")
        connection.execute(
            """
            CREATE TABLE IF NOT EXISTS auth_sessions (
                token_hash TEXT PRIMARY KEY,
                user_id TEXT NOT NULL REFERENCES users(id) ON DELETE CASCADE,
                created_at INTEGER NOT NULL,
                expires_at INTEGER NOT NULL,
                remembered INTEGER NOT NULL DEFAULT 0 CHECK(remembered IN (0, 1))
            )
            """
        )
        connection.execute("CREATE INDEX IF NOT EXISTS idx_auth_sessions_user ON auth_sessions(user_id)")
        connection.execute("CREATE INDEX IF NOT EXISTS idx_auth_sessions_expiry ON auth_sessions(expires_at)")
        connection.execute(
            """
            CREATE TABLE IF NOT EXISTS password_reset_tokens (
                token_hash TEXT PRIMARY KEY,
                user_id TEXT NOT NULL REFERENCES users(id) ON DELETE CASCADE,
                created_at INTEGER NOT NULL,
                expires_at INTEGER NOT NULL,
                used_at INTEGER
            )
            """
        )
        connection.execute(
            """
            CREATE TABLE IF NOT EXISTS auth_login_attempts (
                attempt_key TEXT PRIMARY KEY,
                failures INTEGER NOT NULL DEFAULT 0,
                window_started_at INTEGER NOT NULL,
                locked_until INTEGER NOT NULL DEFAULT 0
            )
            """
        )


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


class NurseAlertPatientLinkInput(BaseModel):
    patient_id: str = Field(min_length=1, max_length=64)


class AssessmentSessionInput(BaseModel):
    language: str = Field(min_length=2, max_length=20)
    first_question_text: str = Field(min_length=1, max_length=1000)
    request_id: str = Field(min_length=36, max_length=36)
    access_token: str = Field(min_length=64, max_length=64)
    patient_id: Optional[str] = Field(default=None, max_length=64)

    @field_validator("request_id")
    @classmethod
    def valid_request_id(cls, value):
        try:
            return str(UUID(value))
        except ValueError as error:
            raise ValueError("Request ID must be a UUID") from error

    @field_validator("access_token")
    @classmethod
    def valid_access_token(cls, value):
        if re.fullmatch(r"[0-9a-f]{64}", value) is None:
            raise ValueError("Access token must be 32 bytes encoded as lowercase hex")
        return value


class AssessmentQuestionInput(BaseModel):
    key: str = Field(min_length=1, max_length=40)
    text: str = Field(min_length=1, max_length=1000)

    @field_validator("key")
    @classmethod
    def supported_question_key(cls, value):
        if value not in ASSESSMENT_QUESTION_KEYS or value == "chief_complaint":
            raise ValueError("Unsupported follow-up question")
        return value


class AssessmentAnswerInput(BaseModel):
    question_key: str = Field(min_length=1, max_length=40)
    answer: Optional[str] = Field(default=None, max_length=2000)
    skipped: bool = False
    next_question: Optional[AssessmentQuestionInput] = None

    @field_validator("question_key")
    @classmethod
    def supported_answer_key(cls, value):
        if value not in ASSESSMENT_QUESTION_KEYS:
            raise ValueError("Unsupported assessment question")
        return value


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


@app.get("/auth/oidc-config")
def oidc_configuration():
    return {
        "enabled": OIDC_CONFIGURATION_COMPLETE,
        "issuer": OIDC_ISSUER or None,
        "client_id": OIDC_CLIENT_ID or None,
        "audience": OIDC_AUDIENCE or None,
    }


@app.get("/auth/me")
def authenticated_profile(request: Request):
    return request.state.auth_context


@app.get("/nurse-alerts")
def list_nurse_alerts():
    with db() as connection:
        rows = connection.execute(
            "SELECT * FROM nurse_alerts WHERE acknowledged_at IS NULL ORDER BY CASE urgency WHEN 'emergency' THEN 0 WHEN 'urgent' THEN 1 ELSE 2 END, created_at"
        ).fetchall()
        return [nurse_alert_response(connection, row) for row in rows]


def nurse_alert_response(
    connection: sqlite3.Connection,
    row: sqlite3.Row,
) -> Dict[str, Any]:
    result = dict(row)
    assessment_rows = connection.execute(
        "SELECT assessment_id FROM nurse_alert_assessments WHERE alert_id=? ORDER BY created_at, assessment_id",
        (row["id"],),
    ).fetchall()
    link_rows = connection.execute(
        """
        SELECT previous_patient_id, patient_id, linked_by_sub, linked_by_role, source, linked_at
        FROM nurse_alert_association_events
        WHERE alert_id=?
        ORDER BY linked_at, id
        """,
        (row["id"],),
    ).fetchall()
    result["assessment_ids"] = [item["assessment_id"] for item in assessment_rows]
    result["association_history"] = [dict(item) for item in link_rows]
    result["association_status"] = "linked" if row["patient_id"] else "unlinked"
    result["is_anonymous"] = row["patient_id"] is None
    return result


def highest_alert_urgency(existing: str, requested: str) -> str:
    urgency_rank = {"emergency": 0, "urgent": 1, "review": 2}
    return existing if urgency_rank[existing] <= urgency_rank[requested] else requested


@app.post("/nurse-alerts", status_code=201)
def create_nurse_alert(payload: NurseAlertInput):
    created_at = datetime.now().isoformat()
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
            alert_urgency = row["urgency"]
        else:
            alert_id = str(uuid4())
            connection.execute(
                "INSERT INTO nurse_alerts (id, urgency, complaint, reason, language, created_at) VALUES (?, ?, ?, ?, ?, ?)",
                (alert_id, payload.urgency, payload.complaint.strip(), payload.reason.strip(), payload.language.strip() or "Unknown", created_at),
            )
        row = connection.execute(
            "SELECT * FROM nurse_alerts WHERE id=?",
            (alert_id,),
        ).fetchone()
        return nurse_alert_response(connection, row)


def link_nurse_alert_to_patient(
    connection: sqlite3.Connection,
    alert_id: str,
    patient_id: str,
    auth_context: Dict[str, Optional[str]],
    source: str,
) -> sqlite3.Row:
    patient = connection.execute(
        "SELECT id FROM patients WHERE id=?",
        (patient_id,),
    ).fetchone()
    if patient is None:
        raise HTTPException(status_code=404, detail="Patient not found")
    alert = connection.execute(
        "SELECT * FROM nurse_alerts WHERE id=?",
        (alert_id,),
    ).fetchone()
    if alert is None:
        raise HTTPException(status_code=404, detail="Nurse alert not found")
    if alert["patient_id"] == patient_id:
        return alert
    if alert["patient_id"] is not None:
        raise HTTPException(
            status_code=409,
            detail="Nurse alert is already linked to a different patient",
        )
    existing_active = connection.execute(
        """
        SELECT id FROM nurse_alerts
        WHERE patient_id=? AND acknowledged_at IS NULL AND id<>?
        """,
        (patient_id, alert_id),
    ).fetchone()
    if existing_active is not None:
        raise HTTPException(
            status_code=409,
            detail="Resolve the patient's existing active alert before linking this alert",
        )
    actor_sub = auth_context.get("sub")
    actor_role = auth_context.get("role")
    if (
        not isinstance(actor_sub, str)
        or not actor_sub.strip()
        or not isinstance(actor_role, str)
        or not actor_role.strip()
    ):
        raise HTTPException(status_code=500, detail="Authenticated actor context is incomplete")

    linked_at = datetime.now().isoformat()
    connection.execute(
        "UPDATE nurse_alerts SET patient_id=? WHERE id=? AND patient_id IS NULL",
        (patient_id, alert_id),
    )
    connection.execute(
        """
        INSERT INTO nurse_alert_association_events (
            id, alert_id, previous_patient_id, patient_id, linked_by_sub,
            linked_by_role, source, linked_at
        ) VALUES (?, ?, NULL, ?, ?, ?, ?, ?)
        """,
        (
            str(uuid4()),
            alert_id,
            patient_id,
            actor_sub,
            actor_role,
            source,
            linked_at,
        ),
    )
    return connection.execute(
        "SELECT * FROM nurse_alerts WHERE id=?",
        (alert_id,),
    ).fetchone()


@app.patch("/nurse-alerts/{alert_id}/link")
def link_nurse_alert(
    alert_id: str,
    payload: NurseAlertPatientLinkInput,
    request: Request,
):
    with db() as connection:
        connection.execute("BEGIN IMMEDIATE")
        row = link_nurse_alert_to_patient(
            connection,
            alert_id,
            payload.patient_id,
            request.state.auth_context,
            "staff_link",
        )
        return nurse_alert_response(connection, row)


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


def assessment_session_row(
    connection: sqlite3.Connection,
    session_id: str,
    access_token: str,
    auth_context: Dict[str, Optional[str]],
) -> sqlite3.Row:
    row = connection.execute(
        "SELECT * FROM assessment_sessions WHERE id=?",
        (session_id,),
    ).fetchone()
    if row is None or not hmac.compare_digest(
        row["token_hash"],
        hashlib.sha256(access_token.encode("utf-8")).hexdigest(),
    ):
        raise HTTPException(status_code=404, detail="Assessment session not found")
    if (
        auth_context["role"] == "patient"
        and row["patient_id"] != auth_context["patient_id"]
    ):
        raise HTTPException(status_code=404, detail="Assessment session not found")
    return row


def assessment_session_response(
    connection: sqlite3.Connection,
    row: sqlite3.Row,
) -> Dict[str, Any]:
    questions = json.loads(row["questions_json"])
    responses = json.loads(row["responses_json"])
    response_by_key = {item["question_key"]: item for item in responses}
    questions_with_responses = [
        {**question, "response": response_by_key.get(question["key"])}
        for question in questions
    ]
    current_question = next(
        (
            question
            for question in questions_with_responses
            if question["response"] is None
        ),
        None,
    )
    alert_row = connection.execute(
        """
        SELECT * FROM nurse_alerts
        WHERE assessment_session_id=?
        ORDER BY created_at DESC
        LIMIT 1
        """,
        (row["id"],),
    ).fetchone()
    return {
        "id": row["id"],
        "language": row["language"],
        "patient_id": row["patient_id"],
        "question_count": row["question_count"],
        "question_limit": ASSESSMENT_QUESTION_LIMIT,
        "questions": questions_with_responses,
        "responses": responses,
        "current_question": current_question if row["status"] == "active" else None,
        "complaint": row["complaint"],
        "age_years": row["age_years"],
        "red_flags": json.loads(row["red_flags_json"]),
        "missing_information": json.loads(row["missing_information_json"]),
        "assessment": json.loads(row["assessment_json"]) if row["assessment_json"] else None,
        "status": row["status"],
        "interruption_reason": row["interruption_reason"],
        "nurse_alert": dict(alert_row) if alert_row else None,
        "created_at": row["created_at"],
        "updated_at": row["updated_at"],
        "completed_at": row["completed_at"],
    }


def next_assessment_question(
    complaint: Optional[str],
    questions: List[Dict[str, Any]],
    responses: List[Dict[str, Any]],
) -> Optional[Dict[str, str]]:
    normalized_complaint = (complaint or "").casefold()
    sequence_name = next(
        (
            name
            for name, pattern in ASSESSMENT_QUESTION_PATTERNS
            if pattern.search(normalized_complaint)
        ),
        "default",
    )
    issued_keys = {question["key"] for question in questions}
    answered_keys = {response["question_key"] for response in responses}
    for key in ASSESSMENT_QUESTION_SEQUENCES[sequence_name]:
        if key not in issued_keys and key not in answered_keys:
            return {"key": key, "text": ASSESSMENT_QUESTION_TEXT[key]}
    return None


def session_nurse_alert(
    connection: sqlite3.Connection,
    session_id: str,
    urgency: str,
    complaint: str,
    reason: str,
    language: str,
) -> Dict[str, Any]:
    created_at = datetime.now().isoformat()
    candidate_id = str(uuid4())
    session = connection.execute(
        "SELECT patient_id FROM assessment_sessions WHERE id=?",
        (session_id,),
    ).fetchone()
    if session is None:
        raise RuntimeError("Cannot create an alert for a missing assessment session")
    patient_id = session["patient_id"]
    connection.execute(
        """
        INSERT OR IGNORE INTO nurse_alerts (
            id, urgency, complaint, reason, language, created_at,
            patient_id, assessment_session_id
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?)
        """,
        (
            candidate_id,
            urgency,
            complaint[:2000] or "No complaint was captured",
            reason[:1000],
            language,
            created_at,
            patient_id,
            session_id,
        ),
    )
    row = connection.execute(
        """
        SELECT id, urgency FROM nurse_alerts
        WHERE assessment_session_id=? AND acknowledged_at IS NULL
        """,
        (session_id,),
    ).fetchone()
    if row is None and patient_id:
        row = connection.execute(
            """
            SELECT id, urgency FROM nurse_alerts
            WHERE patient_id=? AND acknowledged_at IS NULL
            """,
            (patient_id,),
        ).fetchone()
        if row is not None:
            connection.execute(
                "UPDATE nurse_alerts SET assessment_session_id=? WHERE id=?",
                (session_id, row["id"]),
            )
    if row is None:
        raise RuntimeError("Could not persist the assessment-session nurse alert")
    final_urgency = highest_alert_urgency(row["urgency"], urgency)
    connection.execute(
        """
        UPDATE nurse_alerts
        SET urgency=?, complaint=?, reason=?, language=?, created_at=?,
            patient_id=?, assessment_session_id=?
        WHERE id=?
        """,
        (
            final_urgency,
            complaint[:2000] or "No complaint was captured",
            reason[:1000],
            language,
            created_at,
            patient_id,
            session_id,
            row["id"],
        ),
    )
    updated = connection.execute(
        "SELECT * FROM nurse_alerts WHERE id=?",
        (row["id"],),
    ).fetchone()
    return nurse_alert_response(connection, updated)


def answer_polarity(answer: Optional[str]) -> Optional[str]:
    normalized = re.sub(
        r"\s+",
        " ",
        re.sub(r"[^\w']+", " ", (answer or "").strip().casefold()),
    ).strip()
    if not normalized:
        return None
    begins_with = lambda values: any(
        normalized == value or normalized.startswith(value + " ")
        for value in values
    )
    if begins_with(UNKNOWN_ANSWERS):
        return "unknown"
    if begins_with(AFFIRMATIVE_ANSWERS):
        return "yes"
    if begins_with(NEGATIVE_ANSWERS):
        return "no"
    return None


def assessment_age_from_answer(answer: Optional[str]) -> Optional[float]:
    match = re.search(r"\b(\d{1,3}(?:\.\d+)?)\b", answer or "")
    if match is None:
        return None
    age = number(match.group(1))
    return age if age is not None and 0 <= age <= 120 else None


def update_assessment_session(
    connection: sqlite3.Connection,
    row: sqlite3.Row,
    payload: AssessmentAnswerInput,
) -> Dict[str, Any]:
    questions = json.loads(row["questions_json"])
    responses = json.loads(row["responses_json"])
    previous_response = next(
        (item for item in responses if item["question_key"] == payload.question_key),
        None,
    )
    answer_text = payload.answer.strip() if payload.answer else None
    if payload.skipped:
        answer_text = None
    if previous_response is not None:
        if (
            previous_response["answer"] == answer_text
            and previous_response["skipped"] == payload.skipped
        ):
            return assessment_session_response(connection, row)
        raise HTTPException(status_code=409, detail="This question already has a different saved answer")
    if row["status"] != "active":
        raise HTTPException(status_code=409, detail="Assessment session is no longer active")
    if not payload.skipped and not answer_text:
        raise HTTPException(status_code=422, detail="Answer the question or choose Skip")

    current_question = next(
        (question for question in questions if question["key"] == payload.question_key),
        None,
    )
    if current_question is None or current_question["key"] != questions[-1]["key"]:
        raise HTTPException(status_code=409, detail="Answer the current assessment question")

    complaint = row["complaint"]
    age_years = row["age_years"]
    evidence: Optional[str] = None
    missing_information = json.loads(row["missing_information_json"])
    if payload.question_key == "chief_complaint":
        complaint = answer_text or "Complaint not provided"
        if not answer_text:
            missing_information.append("chief_complaint")
    elif payload.question_key == "age":
        age_years = assessment_age_from_answer(answer_text)
        if age_years is None:
            missing_information.append("age")
    elif payload.question_key in DANGER_ANSWER_SYMPTOMS and not payload.skipped:
        expected_polarity, symptom = DANGER_ANSWER_SYMPTOMS[payload.question_key]
        polarity = answer_polarity(answer_text)
        if polarity == expected_polarity:
            evidence = symptom
        elif polarity in (None, "unknown"):
            missing_information.append(payload.question_key)
    elif payload.skipped:
        missing_information.append(payload.question_key)

    responses.append({
        "question_key": payload.question_key,
        "answer": answer_text,
        "skipped": payload.skipped,
        "symptom_evidence": evidence,
        "recorded_at": datetime.now().isoformat(),
    })
    symptom_evidence = [
        item["symptom_evidence"]
        for item in responses
        if item.get("symptom_evidence")
    ]
    answer_context = [
        item["answer"]
        for item in responses
        if item["question_key"] != "chief_complaint"
        and item.get("answer")
        and answer_polarity(item["answer"]) != "unknown"
    ]
    enriched_complaint = ". ".join(
        part for part in [complaint, *answer_context, *symptom_evidence] if part
    )
    assessment = assess_payload({
        "chief_complaint": enriched_complaint,
        "age_years": age_years,
    })
    red_flags = assessment.get("red_flags", [])
    updated_at = datetime.now().isoformat()
    status = "active"
    interruption_reason = None
    completed_at = None
    alert = None
    level = assessment.get("triage_level")
    level_number = number(level)
    emergency = (
        level_number is not None
        and level_number <= 2
    ) or assessment.get("safety_status") == "EMERGENCY"
    if emergency:
        status = "interrupted"
        completed_at = updated_at
        interruption_reason = (
            "The existing triage safety rules returned an emergency-level assessment. "
            "Routine questions stopped for immediate nurse review."
        )
        alert = session_nurse_alert(
            connection,
            row["id"],
            "emergency",
            complaint or "No complaint was captured",
            interruption_reason,
            row["language"],
        )
    elif level_number == 3:
        alert = session_nurse_alert(
            connection,
            row["id"],
            "urgent",
            complaint or "No complaint was captured",
            "The existing triage rules returned a Level 3 assessment; timely clinical review is required.",
            row["language"],
        )
    elif payload.skipped:
        alert = session_nurse_alert(
            connection,
            row["id"],
            "review",
            complaint or "No complaint was captured",
            f"Patient skipped the assessment question: {current_question['text']}",
            row["language"],
        )
    next_question = (
        next_assessment_question(complaint, questions, responses)
        if status == "active"
        else None
    )
    if status == "active" and next_question:
        if any(question["key"] == next_question["key"] for question in questions):
            raise HTTPException(status_code=409, detail="Duplicate assessment questions are not allowed")
        if row["question_count"] >= ASSESSMENT_QUESTION_LIMIT:
            status = "nurse_review"
            completed_at = updated_at
            interruption_reason = (
                "The 10-question limit was reached before this assessment could continue. "
                "A nurse must complete the review."
            )
            alert = session_nurse_alert(
                connection,
                row["id"],
                "review",
                complaint or "No complaint was captured",
                interruption_reason,
                row["language"],
            )
        else:
            questions.append({
                "key": next_question["key"],
                "text": next_question["text"],
            })
    elif status == "active":
        completed_at = updated_at
        if assessment.get("triage_level") == "ABSTAIN" or missing_information:
            status = "nurse_review"
            interruption_reason = (
                "The conversation ended with missing or insufficient information. "
                "A nurse must review the assessment."
            )
            alert = session_nurse_alert(
                connection,
                row["id"],
                "review",
                complaint or "No complaint was captured",
                interruption_reason,
                row["language"],
            )
        else:
            status = "completed"

    question_count = len(questions)
    connection.execute(
        """
        UPDATE assessment_sessions
        SET question_count=?, questions_json=?, responses_json=?, complaint=?,
            age_years=?, red_flags_json=?, missing_information_json=?,
            assessment_json=?, status=?, interruption_reason=?, updated_at=?,
            completed_at=?
        WHERE id=?
        """,
        (
            question_count,
            json.dumps(questions, ensure_ascii=False),
            json.dumps(responses, ensure_ascii=False),
            complaint,
            age_years,
            json.dumps(list(dict.fromkeys(red_flags)), ensure_ascii=False),
            json.dumps(list(dict.fromkeys(missing_information)), ensure_ascii=False),
            json.dumps(assessment, ensure_ascii=False),
            status,
            interruption_reason,
            updated_at,
            completed_at,
            row["id"],
        ),
    )
    updated_row = connection.execute(
        "SELECT * FROM assessment_sessions WHERE id=?",
        (row["id"],),
    ).fetchone()
    response = assessment_session_response(connection, updated_row)
    if alert:
        response["nurse_alert"] = alert
    return response


@app.post("/assessment-sessions", status_code=201)
def create_assessment_session(payload: AssessmentSessionInput, request: Request):
    session_id = str(uuid4())
    access_token = payload.access_token
    token_hash = hashlib.sha256(access_token.encode("utf-8")).hexdigest()
    created_at = datetime.now().isoformat()
    supported = payload.language in SUPPORTED_CONVERSATION_LANGUAGES
    auth_context = request.state.auth_context
    patient_id = payload.patient_id
    if auth_context["role"] == "patient":
        linked_patient_id = auth_context["patient_id"]
        if patient_id is not None and patient_id != linked_patient_id:
            raise HTTPException(status_code=403, detail="Patients may only link their own assessment session")
        patient_id = linked_patient_id
    questions = (
        [{"key": "chief_complaint", "text": payload.first_question_text.strip()}]
        if supported
        else []
    )
    status = "active" if supported else "nurse_review"
    reason = None if supported else (
        "Automated questions are not verified for this language. "
        "A nurse or interpreter is required."
    )
    with db() as connection:
        connection.execute("BEGIN IMMEDIATE")
        existing = connection.execute(
            "SELECT * FROM assessment_sessions WHERE request_id=?",
            (payload.request_id,),
        ).fetchone()
        if existing is not None:
            if not hmac.compare_digest(existing["token_hash"], token_hash):
                raise HTTPException(status_code=409, detail="This session request has already been used")
            existing_questions = json.loads(existing["questions_json"])
            if (
                existing["language"] != payload.language
                or existing["patient_id"] != patient_id
                or (
                    existing_questions
                    and existing_questions[0]["text"] != payload.first_question_text.strip()
                )
            ):
                raise HTTPException(status_code=409, detail="Session request does not match the saved assessment")
            response = assessment_session_response(connection, existing)
            response["access_token"] = access_token
            return response
        if patient_id:
            exists = connection.execute(
                "SELECT 1 FROM patients WHERE id=?",
                (patient_id,),
            ).fetchone()
            if exists is None:
                raise HTTPException(status_code=404, detail="Patient not found")
        connection.execute(
            """
            INSERT INTO assessment_sessions (
                id, request_id, token_hash, language, patient_id, question_count,
                questions_json, responses_json, missing_information_json,
                status, interruption_reason, created_at, updated_at, completed_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?, '[]', '[]', ?, ?, ?, ?, ?)
            """,
            (
                session_id,
                payload.request_id,
                token_hash,
                payload.language,
                patient_id,
                len(questions),
                json.dumps(questions, ensure_ascii=False),
                status,
                reason,
                created_at,
                created_at,
                created_at if not supported else None,
            ),
        )
        row = connection.execute(
            "SELECT * FROM assessment_sessions WHERE id=?",
            (session_id,),
        ).fetchone()
        response = assessment_session_response(connection, row)
        if not supported:
            response["nurse_alert"] = session_nurse_alert(
                connection,
                session_id,
                "review",
                "No complaint was captured",
                reason,
                payload.language,
            )
    response["access_token"] = access_token
    return response


@app.get("/assessment-sessions/{session_id}")
def get_assessment_session(
    session_id: str,
    request: Request,
    x_assessment_token: str = Header(...),
):
    with db() as connection:
        row = assessment_session_row(
            connection,
            session_id,
            x_assessment_token,
            request.state.auth_context,
        )
        return assessment_session_response(connection, row)


@app.post("/assessment-sessions/{session_id}/answers")
def answer_assessment_session(
    session_id: str,
    payload: AssessmentAnswerInput,
    request: Request,
    x_assessment_token: str = Header(...),
):
    with db() as connection:
        connection.execute("BEGIN IMMEDIATE")
        row = assessment_session_row(
            connection,
            session_id,
            x_assessment_token,
            request.state.auth_context,
        )
        return update_assessment_session(connection, row, payload)


@app.post("/predict")
def predict(
    payload: Dict[str, Any],
    request: Request,
    idempotency_key: str = Header(..., alias="Idempotency-Key"),
):
    auth_context = request.state.auth_context
    visit_id = payload.get("visit_id")
    if visit_id is not None and not isinstance(visit_id, str):
        raise HTTPException(status_code=422, detail="visit_id must be a patient record ID")
    visit_id = visit_id.strip() if isinstance(visit_id, str) else None
    visit_id = visit_id or None
    try:
        assessment_id = str(UUID(idempotency_key))
    except ValueError as error:
        raise HTTPException(status_code=422, detail="Idempotency-Key must be a UUID") from error
    if (
        auth_context["role"] == "patient"
        and visit_id is not None
        and visit_id != auth_context["patient_id"]
    ):
        raise HTTPException(status_code=404, detail="Patient record not found")
    if payload.get("nurse_alert_id") is not None:
        raise HTTPException(
            status_code=422,
            detail="Use Idempotency-Key to retry an assessment; alert IDs do not identify assessments",
        )
    assessment = assess_payload(payload)
    fingerprint_payload = {
        key: value
        for key, value in payload.items()
        if key not in {"visit_id", "nurse_alert_id"}
    }
    fingerprint = hashlib.sha256(
        json.dumps(
            fingerprint_payload,
            sort_keys=True,
            separators=(",", ":"),
            ensure_ascii=False,
        ).encode("utf-8")
    ).hexdigest()

    candidate_patient_id = visit_id
    if auth_context["role"] == "patient" and candidate_patient_id is None:
        candidate_patient_id = auth_context["patient_id"]
    linked_patient_id = None
    response = dict(assessment)
    with db() as connection:
        connection.execute("BEGIN IMMEDIATE")
        patient = None
        if candidate_patient_id:
            patient = connection.execute(
                "SELECT id, chief_complaint FROM patients WHERE id=?",
                (candidate_patient_id,),
            ).fetchone()
            if patient is None and auth_context["role"] != "patient":
                raise HTTPException(status_code=404, detail="Patient record not found")
            if patient is not None:
                linked_patient_id = candidate_patient_id

        if linked_patient_id:
            complaint = payload.get("chief_complaint") or payload.get("complaint")
            if not isinstance(complaint, str) or not complaint.strip():
                complaint = patient["chief_complaint"]
            else:
                complaint = complaint.strip()
            connection.execute(
                """
                UPDATE patients SET payload=?, chief_complaint=?, triage_level=?,
                    department=?, status=?, red_flags=?, confidence=?, assessment=?,
                    updated_at=? WHERE id=?
                """,
                (
                    json.dumps(payload),
                    complaint,
                    str(assessment["triage_level"]),
                    assessment["department"],
                    patient_status_for_assessment(assessment),
                    json.dumps(assessment["red_flags"]),
                    assessment["confidence"],
                    json.dumps(assessment),
                    datetime.now().isoformat(),
                    linked_patient_id,
                ),
            )

        existing_assessment = connection.execute(
            """
            SELECT a.fingerprint, a.alert_id
            FROM nurse_alert_assessments AS a
            WHERE a.assessment_id=?
            """,
            (assessment_id,),
        ).fetchone()
        if existing_assessment is not None:
            if not hmac.compare_digest(existing_assessment["fingerprint"], fingerprint):
                raise HTTPException(
                    status_code=409,
                    detail="Idempotency-Key was already used for a different assessment",
                )
            alert = connection.execute(
                "SELECT * FROM nurse_alerts WHERE id=?",
                (existing_assessment["alert_id"],),
            ).fetchone()
            if alert is None:
                raise HTTPException(status_code=409, detail="Saved nurse alert is no longer available")
            if linked_patient_id and alert["patient_id"] is None:
                alert = link_nurse_alert_to_patient(
                    connection,
                    alert["id"],
                    linked_patient_id,
                    auth_context,
                    "assessment_retry",
                )
            elif linked_patient_id and alert["patient_id"] != linked_patient_id:
                raise HTTPException(
                    status_code=409,
                    detail="This assessment is already associated with a different patient",
                )
            elif linked_patient_id is None and alert["patient_id"] is not None:
                linked_patient_id = alert["patient_id"]
            response["nurse_alert"] = nurse_alert_response(connection, alert)
        else:
            alert_details = prediction_alert_details(assessment, payload)
            if alert_details is not None:
                response["nurse_alert"] = record_prediction_alert(
                    connection,
                    assessment_id,
                    fingerprint,
                    alert_details,
                    linked_patient_id,
                )

    response["assessment_id"] = assessment_id
    response["patient_id"] = linked_patient_id
    response["association_status"] = "linked" if linked_patient_id else "unlinked"
    response["is_anonymous"] = linked_patient_id is None
    return response


def prediction_alert_details(
    assessment: Dict[str, Any],
    payload: Dict[str, Any],
) -> Optional[Dict[str, str]]:
    level = assessment["triage_level"]
    quality = assessment.get("data_quality") or {}
    red_flags = assessment.get("red_flags") or []
    if level == "ABSTAIN":
        urgency = "review"
        reason = assessment.get("abstention_reason") or "Insufficient usable clinical information"
    elif level in (1, 2, "1", "2") or red_flags:
        urgency = "emergency"
        reason = (
            f"Red flags detected: {', '.join(red_flags)}"
            if red_flags
            else f"Emergency triage level {level} requires immediate clinical review"
        )
    elif level in (3, "3"):
        urgency = "urgent"
        reason = f"Triage level {level} requires urgent clinical review"
    elif (
        quality.get("measurement_verification_required")
        or quality.get("age_verification_required")
    ):
        urgency = "review"
        reason = "Assessment contains measurements or age requiring manual verification"
    else:
        return None

    complaint = payload.get("chief_complaint") or payload.get("complaint")
    complaint_text = complaint.strip() if isinstance(complaint, str) else ""
    language = payload.get("language")
    return {
        "urgency": urgency,
        "complaint": complaint_text[:2000] or "Complaint not provided",
        "reason": reason[:1000],
        "language": str(language or "Unknown")[:40],
    }


def record_prediction_alert(
    connection: sqlite3.Connection,
    assessment_id: str,
    fingerprint: str,
    details: Dict[str, str],
    patient_id: Optional[str],
) -> Dict[str, Any]:
    created_at = datetime.now().isoformat()
    if patient_id:
        existing = connection.execute(
            """
            SELECT * FROM nurse_alerts
            WHERE patient_id=? AND acknowledged_at IS NULL
            """,
            (patient_id,),
        ).fetchone()
    else:
        existing = None

    if existing is None:
        alert_id = str(uuid4())
        connection.execute(
            """
            INSERT INTO nurse_alerts (
                id, urgency, complaint, reason, language, created_at, patient_id
            ) VALUES (?, ?, ?, ?, ?, ?, ?)
            """,
            (
                alert_id,
                details["urgency"],
                details["complaint"],
                details["reason"],
                details["language"],
                created_at,
                patient_id,
            ),
        )
    else:
        alert_id = existing["id"]
        connection.execute(
            """
            UPDATE nurse_alerts
            SET urgency=?, complaint=?, reason=?, language=?, created_at=?
            WHERE id=?
            """,
            (
                highest_alert_urgency(existing["urgency"], details["urgency"]),
                details["complaint"],
                details["reason"],
                details["language"],
                created_at,
                alert_id,
            ),
        )
    connection.execute(
        """
        INSERT INTO nurse_alert_assessments (
            assessment_id, fingerprint, alert_id, created_at
        ) VALUES (?, ?, ?, ?)
        """,
        (assessment_id, fingerprint, alert_id, created_at),
    )
    alert = connection.execute(
        "SELECT * FROM nurse_alerts WHERE id=?",
        (alert_id,),
    ).fetchone()
    return nurse_alert_response(connection, alert)


def patient_status_for_assessment(assessment: Dict[str, Any]) -> str:
    level = assessment["triage_level"]
    if level == "ABSTAIN":
        return "Nurse review"
    if level in (1, 2, "1", "2"):
        return "Clinical review"
    return "Waiting"


@app.get("/patients")
def list_patients(request: Request):
    auth_context = request.state.auth_context
    with db() as connection:
        if auth_context["role"] == "patient":
            patient_id = auth_context["patient_id"]
            if not patient_id:
                raise HTTPException(status_code=403, detail="Patient account is not linked to a record")
            rows = connection.execute(
                "SELECT * FROM patients WHERE id=?",
                (patient_id,),
            ).fetchall()
        else:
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
            WHERE status IN ('Waiting', 'Clinical review', 'Nurse review')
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
    waiting = sum(
        1 for patient in patients
        if patient["status"] in {"Waiting", "Clinical review", "Nurse review"}
    )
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
