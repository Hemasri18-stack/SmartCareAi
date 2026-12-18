import os
import secrets
import sqlite3
import tempfile
import unittest
from unittest.mock import patch
from uuid import uuid4

from fastapi.testclient import TestClient

import main


class ConversationalSessionTests(unittest.TestCase):
    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.db_path = os.path.join(self.temp_dir.name, "conversation.db")
        self.db_path_override = patch.object(main, "DB_PATH", self.db_path)
        self.db_path_override.start()
        self.oidc_config_override = patch.object(main, "OIDC_CONFIGURATION_COMPLETE", True)
        self.oidc_config_override.start()
        self.auth_override = patch.object(
            main,
            "authenticate_oidc_bearer",
            return_value={
                "sub": "synthetic-staff",
                "role": "doctor",
                "patient_id": None,
                "name": "Synthetic Staff",
                "email": "staff@example.test",
            },
        )
        self.auth_override.start()
        self.start_client()

    def tearDown(self):
        self.client.__exit__(None, None, None)
        self.auth_override.stop()
        self.oidc_config_override.stop()
        self.db_path_override.stop()
        self.temp_dir.cleanup()

    def start_client(self):
        self.client = TestClient(main.app)
        self.client.__enter__()
        self.client.headers.update({"Authorization": "Bearer synthetic-test-token"})

    def create_session(self, language="en"):
        request_id = str(uuid4())
        access_token = secrets.token_hex(32)
        response = self.client.post("/assessment-sessions", json={
            "language": language,
            "first_question_text": "What is bothering you most today?",
            "request_id": request_id,
            "access_token": access_token,
        })
        self.assertEqual(response.status_code, 201, response.text)
        return response.json(), request_id, access_token

    def answer(self, session, token, question_key, answer, next_question=None, skipped=False):
        return self.client.post(
            f"/assessment-sessions/{session['id']}/answers",
            headers={"X-Assessment-Token": token},
            json={
                "question_key": question_key,
                "answer": answer,
                "skipped": skipped,
                "next_question": next_question,
            },
        )

    def answer_current(self, session, token, answer, skipped=False, next_question=None):
        response = self.client.get(
            f"/assessment-sessions/{session['id']}",
            headers={"X-Assessment-Token": token},
        )
        self.assertEqual(response.status_code, 200, response.text)
        current_question = response.json()["current_question"]
        self.assertIsNotNone(current_question)
        return self.answer(
            session,
            token,
            current_question["key"],
            answer,
            next_question=next_question,
            skipped=skipped,
        )

    def test_session_start_is_idempotent_and_access_token_is_required(self):
        request_id = str(uuid4())
        token = secrets.token_hex(32)
        payload = {
            "language": "en",
            "first_question_text": "What is bothering you most today?",
            "request_id": request_id,
            "access_token": token,
        }
        first = self.client.post("/assessment-sessions", json=payload)
        repeated = self.client.post("/assessment-sessions", json=payload)

        self.assertEqual(first.status_code, 201)
        self.assertEqual(repeated.status_code, 201)
        self.assertEqual(first.json()["id"], repeated.json()["id"])
        self.assertEqual(first.json()["question_count"], 1)
        self.assertEqual(first.json()["current_question"]["key"], "chief_complaint")
        self.assertEqual(
            self.client.get(f"/assessment-sessions/{first.json()['id']}").status_code,
            422,
        )
        self.assertEqual(
            self.client.get(
                f"/assessment-sessions/{first.json()['id']}",
                headers={"X-Assessment-Token": secrets.token_hex(32)},
            ).status_code,
            404,
        )
        conflict = self.client.post("/assessment-sessions", json={
            **payload,
            "access_token": secrets.token_hex(32),
        })
        self.assertEqual(conflict.status_code, 409)
        with sqlite3.connect(self.db_path) as connection:
            count = connection.execute(
                "SELECT COUNT(*) FROM assessment_sessions"
            ).fetchone()[0]
            stored_token_hash = connection.execute(
                "SELECT token_hash FROM assessment_sessions"
            ).fetchone()[0]
        self.assertEqual(count, 1)
        self.assertNotEqual(stored_token_hash, token)

    def test_answers_are_idempotent_and_resume_after_database_reopen(self):
        session, _, token = self.create_session()
        payload = {
            "question_key": "chief_complaint",
            "answer": "intermittent wrist pain",
            "skipped": False,
            "next_question": {"key": "severity", "text": "How severe is it?"},
        }
        first = self.client.post(
            f"/assessment-sessions/{session['id']}/answers",
            headers={"X-Assessment-Token": token},
            json=payload,
        )
        repeated = self.client.post(
            f"/assessment-sessions/{session['id']}/answers",
            headers={"X-Assessment-Token": token},
            json=payload,
        )

        self.assertEqual(first.status_code, 200, first.text)
        self.assertEqual(repeated.status_code, 200, repeated.text)
        self.assertEqual(repeated.json()["question_count"], 2)
        self.assertEqual(len(repeated.json()["responses"]), 1)
        self.assertEqual(repeated.json()["current_question"]["key"], "severity")
        self.client.__exit__(None, None, None)
        self.start_client()
        resumed = self.client.get(
            f"/assessment-sessions/{session['id']}",
            headers={"X-Assessment-Token": token},
        )
        self.assertEqual(resumed.status_code, 200)
        self.assertEqual(resumed.json()["responses"][0]["answer"], "intermittent wrist pain")
        self.assertEqual(resumed.json()["current_question"]["key"], "severity")

    def test_backend_selects_complaint_questions_and_ignores_client_sequence(self):
        session, _, token = self.create_session()
        first = self.answer(
            session,
            token,
            "chief_complaint",
            "fever and cough",
            {"key": "age", "text": "Client-selected age question"},
        )

        self.assertEqual(first.status_code, 200, first.text)
        self.assertEqual(first.json()["current_question"]["key"], "duration")
        self.assertEqual(
            first.json()["current_question"]["text"],
            main.ASSESSMENT_QUESTION_TEXT["duration"],
        )
        second = self.answer_current(session, token, "3 days")
        self.assertEqual(second.status_code, 200, second.text)
        self.assertEqual(second.json()["current_question"]["key"], "severity")
        self.assertEqual(
            [question["key"] for question in second.json()["questions"]],
            ["chief_complaint", "duration", "severity"],
        )

    def test_emergency_assessment_interrupts_and_persists_alert(self):
        session, _, token = self.create_session()
        response = self.answer(
            session,
            token,
            "chief_complaint",
            "chest pain with shortness of breath",
            {"key": "severity", "text": "How severe is it?"},
        )

        self.assertEqual(response.status_code, 200, response.text)
        result = response.json()
        self.assertEqual(result["status"], "interrupted")
        self.assertEqual(result["question_count"], 1)
        self.assertIsNone(result["current_question"])
        self.assertEqual(result["nurse_alert"]["urgency"], "emergency")
        self.assertEqual(
            result["nurse_alert"]["assessment_session_id"],
            session["id"],
        )
        self.assertEqual(len(main.list_nurse_alerts()), 1)

    def test_emergency_session_reuses_and_links_existing_patient_alert(self):
        registration = self.client.post("/patients", json={
            "name": "Synthetic session patient",
            "age_years": 42,
            "chief_complaint": "mild headache",
        })
        patient_id = registration.json()["patient"]["id"]
        existing_alert = self.client.post("/nurse-alerts", json={
            "urgency": "review",
            "complaint": "mild headache",
            "reason": "Synthetic prior review",
            "patient_id": patient_id,
        }).json()
        request_id = str(uuid4())
        token = secrets.token_hex(32)
        session_response = self.client.post("/assessment-sessions", json={
            "language": "en",
            "first_question_text": "What is bothering you most today?",
            "request_id": request_id,
            "access_token": token,
            "patient_id": patient_id,
        })
        self.assertEqual(session_response.status_code, 201, session_response.text)
        session = session_response.json()

        result = self.answer(
            session,
            token,
            "chief_complaint",
            "chest pain with shortness of breath",
            {"key": "severity", "text": "How severe is it?"},
        )

        self.assertEqual(result.status_code, 200, result.text)
        alert = result.json()["nurse_alert"]
        self.assertEqual(alert["id"], existing_alert["id"])
        self.assertEqual(alert["urgency"], "emergency")
        self.assertEqual(alert["patient_id"], patient_id)
        self.assertEqual(alert["assessment_session_id"], session["id"])
        self.assertEqual(len(main.list_nurse_alerts()), 1)

    def test_safe_answers_to_positive_worded_questions_do_not_escalate(self):
        session, _, token = self.create_session()
        first = self.answer(
            session,
            token,
            "chief_complaint",
            "no breathing difficulty today",
        )
        self.assertEqual(first.status_code, 200, first.text)
        self.assertEqual(first.json()["current_question"]["key"], "severity")
        self.answer_current(session, token, "mild")
        self.answer_current(session, token, "today")
        safe_speech = self.answer_current(session, token, "yes")
        self.assertEqual(safe_speech.status_code, 200, safe_speech.text)
        self.assertEqual(safe_speech.json()["current_question"]["key"], "blue_lips")
        self.assertEqual(safe_speech.json()["status"], "active")
        self.assertIsNone(safe_speech.json()["nurse_alert"])

        fever_session, _, fever_token = self.create_session()
        self.answer(fever_session, fever_token, "chief_complaint", "fever since yesterday")
        self.answer_current(fever_session, fever_token, "1 day")
        self.answer_current(fever_session, fever_token, "mild")
        self.answer_current(fever_session, fever_token, "no")
        self.answer_current(fever_session, fever_token, "no")
        safe_hydration = self.answer_current(fever_session, fever_token, "yes")
        self.assertEqual(safe_hydration.status_code, 200, safe_hydration.text)
        self.assertEqual(safe_hydration.json()["current_question"]["key"], "heart_condition")
        self.assertEqual(safe_hydration.json()["status"], "active")
        self.assertIsNone(safe_hydration.json()["nurse_alert"])

    def test_negative_answer_to_can_speak_question_is_escalated(self):
        session, _, token = self.create_session()
        self.answer(session, token, "chief_complaint", "no breathing difficulty today")
        self.answer_current(session, token, "mild")
        self.answer_current(session, token, "today")
        response = self.answer_current(session, token, "no")

        self.assertEqual(response.status_code, 200, response.text)
        self.assertEqual(response.json()["status"], "interrupted")
        self.assertEqual(response.json()["nurse_alert"]["urgency"], "emergency")

    def test_unknown_danger_answer_is_missing_not_negative(self):
        session, _, token = self.create_session()
        self.answer(session, token, "chief_complaint", "no breathing difficulty today")
        self.answer_current(session, token, "mild")
        self.answer_current(session, token, "today")
        uncertain = self.answer_current(session, token, "I don't know")

        self.assertEqual(uncertain.status_code, 200, uncertain.text)
        self.assertEqual(uncertain.json()["status"], "active")
        self.assertIn("can_speak", uncertain.json()["missing_information"])
        self.assertIsNone(uncertain.json()["nurse_alert"])
        self.answer_current(session, token, "no")
        self.answer_current(session, token, "no")
        completed = self.answer_current(session, token, "42")
        self.assertEqual(completed.status_code, 200, completed.text)
        self.assertEqual(completed.json()["status"], "nurse_review")
        self.assertEqual(completed.json()["nurse_alert"]["urgency"], "review")

    def test_ten_question_limit_stops_and_creates_nurse_review(self):
        expanded_sequence = (
            "severity", "onset", "breathing", "can_speak", "blue_lips",
            "radiating", "faint", "sweating", "heart_history", "sudden",
            "weakness",
        )
        safe_answers = {
            "severity": "mild",
            "onset": "today",
            "breathing": "no",
            "can_speak": "yes",
            "blue_lips": "no",
            "radiating": "no",
            "faint": "no",
            "sweating": "no",
            "heart_history": "no",
            "sudden": "no",
            "weakness": "no",
        }
        with patch.dict(
            main.ASSESSMENT_QUESTION_SEQUENCES,
            {"default": expanded_sequence},
        ):
            session, _, token = self.create_session()
            current = self.answer(
                session,
                token,
                "chief_complaint",
                "intermittent wrist pain",
                {"key": "weakness", "text": "Client-selected question"},
            ).json()
            self.assertEqual(current["current_question"]["key"], "severity")
            for question_key in expanded_sequence[:9]:
                self.assertEqual(current["status"], "active")
                current = self.answer_current(
                    session,
                    token,
                    safe_answers[question_key],
                    next_question={"key": "age", "text": "Client-selected question"},
                ).json()
            limit_result = current

        self.assertEqual(limit_result["question_count"], 10)
        self.assertEqual(limit_result["status"], "nurse_review")
        self.assertIn("10-question limit", limit_result["nurse_alert"]["reason"])
        self.assertEqual(len(limit_result["questions"]), 10)


    def test_supported_languages_start_and_others_require_interpreter_review(self):
        for language in ("en", "hi", "hinglish"):
            with self.subTest(language=language):
                session, _, _ = self.create_session(language=language)
                self.assertEqual(session["status"], "active")
                self.assertEqual(session["question_count"], 1)
                self.assertEqual(session["current_question"]["key"], "chief_complaint")

        for language in ("bn", "ta", "te", "mr", "other"):
            with self.subTest(language=language):
                session, _, _ = self.create_session(language=language)
                self.assertEqual(session["status"], "nurse_review")
                self.assertEqual(session["question_count"], 0)
                self.assertIsNone(session["current_question"])
                self.assertEqual(session["nurse_alert"]["urgency"], "review")

    def test_language_is_preserved_and_cannot_change_under_an_existing_session_request(self):
        session, request_id, access_token = self.create_session(language="te")
        self.assertEqual(session["language"], "te")
        self.assertEqual(session["status"], "nurse_review")
        self.assertEqual(session["question_count"], 0)

        changed_language_retry = self.client.post("/assessment-sessions", json={
            "language": "en",
            "first_question_text": "What is bothering you most today?",
            "request_id": request_id,
            "access_token": access_token,
        })
        self.assertEqual(changed_language_retry.status_code, 409)


if __name__ == "__main__":
    unittest.main()
