import json
import os
import sqlite3
import tempfile
import unittest
from contextlib import contextmanager
from datetime import datetime, timedelta
from unittest.mock import patch
from uuid import uuid4

from fastapi.testclient import TestClient
import main


class NurseAlertTests(unittest.TestCase):
    def setUp(self):
        self.original_db_path = main.DB_PATH
        self.original_db = main.db
        self.temp_dir = tempfile.TemporaryDirectory()
        main.DB_PATH = os.path.join(self.temp_dir.name, "alerts.db")
        main.db = self.temporary_db
        main.init_db()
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
        self.client = TestClient(main.app)
        self.client.headers.update({"Authorization": "Bearer synthetic-test-token"})

    def predict(self, payload, assessment_id=None):
        return self.client.post(
            "/predict",
            json=payload,
            headers={"Idempotency-Key": assessment_id or str(uuid4())},
        )

    def test_predict_requires_uuid_idempotency_key(self):
        payload = {"age_years": 40, "chief_complaint": "doctor ko dikhana hai"}
        missing = self.client.post("/predict", json=payload)
        invalid = self.client.post(
            "/predict",
            json=payload,
            headers={"Idempotency-Key": "not-a-uuid"},
        )

        self.assertEqual(missing.status_code, 422)
        self.assertEqual(invalid.status_code, 422)
        self.assertEqual(main.list_nurse_alerts(), [])

    def tearDown(self):
        self.auth_override.stop()
        self.oidc_config_override.stop()
        main.DB_PATH = self.original_db_path
        main.db = self.original_db
        self.temp_dir.cleanup()

    @contextmanager
    def temporary_db(self):
        connection = sqlite3.connect(main.DB_PATH)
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

    def test_alert_is_persisted_sorted_and_removed_after_acknowledgement(self):
        review = main.create_nurse_alert(main.NurseAlertInput(
            urgency="review",
            complaint="Symptoms unclear",
            reason="Patient skipped a follow-up question",
            language="English",
        ))
        emergency = main.create_nurse_alert(main.NurseAlertInput(
            urgency="emergency",
            complaint="Chest pain",
            reason="Emergency escalation",
            language="Hindi",
        ))

        self.assertEqual(
            [alert["id"] for alert in main.list_nurse_alerts()],
            [emergency["id"], review["id"]],
        )
        escalated = main.create_nurse_alert(main.NurseAlertInput(
            urgency="emergency",
            complaint="Symptoms unclear",
            reason="A later answer indicates immediate danger",
            language="English",
            alert_id=review["id"],
        ))
        self.assertEqual(escalated["id"], review["id"])
        self.assertEqual(len(main.list_nurse_alerts()), 2)
        self.assertEqual(
            {alert["urgency"] for alert in main.list_nurse_alerts()},
            {"emergency"},
        )
        kept_emergency = main.create_nurse_alert(main.NurseAlertInput(
            urgency="review",
            complaint="Symptoms remain unclear",
            reason="A later assessment is incomplete",
            language="English",
            alert_id=review["id"],
        ))
        self.assertEqual(kept_emergency["urgency"], "emergency")
        acknowledged = main.acknowledge_nurse_alert(emergency["id"])
        self.assertEqual(acknowledged["id"], emergency["id"])
        self.assertEqual([alert["id"] for alert in main.list_nurse_alerts()], [review["id"]])

    def test_existing_database_migration_is_idempotent_and_preserves_alerts(self):
        legacy_path = os.path.join(self.temp_dir.name, "legacy.db")
        connection = sqlite3.connect(legacy_path)
        connection.execute("CREATE TABLE patients (id TEXT PRIMARY KEY)")
        connection.execute(
            """
            CREATE TABLE nurse_alerts (
                id TEXT PRIMARY KEY,
                urgency TEXT NOT NULL,
                complaint TEXT NOT NULL,
                reason TEXT NOT NULL,
                language TEXT NOT NULL,
                created_at TEXT NOT NULL,
                acknowledged_at TEXT
            )
            """
        )
        connection.execute(
            "INSERT INTO nurse_alerts VALUES (?, ?, ?, ?, ?, ?, NULL)",
            ("legacy-alert", "review", "Unclear", "Review required", "English", "2026-01-01"),
        )
        connection.commit()
        connection.close()

        original_path = main.DB_PATH
        main.DB_PATH = legacy_path
        try:
            main.init_db()
            main.init_db()
        finally:
            main.DB_PATH = original_path

        connection = sqlite3.connect(legacy_path)
        columns = {row[1] for row in connection.execute("PRAGMA table_info(nurse_alerts)")}
        row = connection.execute(
            "SELECT id, patient_id FROM nurse_alerts WHERE id='legacy-alert'"
        ).fetchone()
        indexes = {
            row[1] for row in connection.execute("PRAGMA index_list(nurse_alerts)")
        }
        connection.close()
        self.assertIn("patient_id", columns)
        self.assertEqual(row, ("legacy-alert", None))
        self.assertIn("idx_nurse_alerts_active_patient", indexes)
        connection = sqlite3.connect(legacy_path)
        tables = {row[0] for row in connection.execute(
            "SELECT name FROM sqlite_master WHERE type='table'"
        )}
        connection.close()
        self.assertIn("nurse_alert_assessments", tables)
        self.assertIn("nurse_alert_association_events", tables)

    def test_predict_returns_abstention_fields_and_creates_persistent_alert(self):
        response = self.predict({
            "age_years": 40,
            "chief_complaint": "doctor ko dikhana hai",
        })

        self.assertEqual(response.status_code, 200)
        assessment = response.json()
        self.assertEqual(assessment["triage_level"], "ABSTAIN")
        self.assertIsNone(assessment["department"])
        self.assertIsNone(assessment["confidence"])
        self.assertTrue(assessment["requires_nurse_assessment"])
        self.assertEqual(
            assessment["abstention_reason"],
            "Insufficient usable clinical information",
        )
        self.assertEqual(assessment["nurse_alert"]["urgency"], "review")
        self.assertEqual(assessment["association_status"], "unlinked")
        self.assertTrue(assessment["is_anonymous"])
        self.assertEqual(
            assessment["nurse_alert"]["assessment_ids"],
            [assessment["assessment_id"]],
        )
        alerts = main.list_nurse_alerts()
        self.assertEqual(len(alerts), 1)
        self.assertEqual(assessment["nurse_alert"]["id"], alerts[0]["id"])
        self.assertEqual(alerts[0]["urgency"], "review")
        self.assertEqual(alerts[0]["reason"], assessment["abstention_reason"])
        self.assertIsNone(alerts[0]["patient_id"])
        self.assertEqual(alerts[0]["association_status"], "unlinked")

    def test_unsupported_telugu_triage_input_returns_review_and_persists_original_text(self):
        original = "తెలుగు లక్షణ వివరణ"
        response = self.predict({
            "age_years": 40,
            "language": "Telugu",
            "chief_complaint": original,
        })

        self.assertEqual(response.status_code, 200, response.text)
        assessment = response.json()
        self.assertEqual(assessment["triage_level"], "ABSTAIN")
        self.assertTrue(assessment["requires_nurse_assessment"])
        self.assertEqual(assessment["language_processing"]["original_text"], original)
        self.assertEqual(assessment["nurse_alert"]["complaint"], original)
        self.assertEqual(assessment["nurse_alert"]["urgency"], "review")
        self.assertEqual(assessment["nurse_alert"]["association_status"], "unlinked")

    def test_provisional_telugu_marker_without_language_declaration_persists_review(self):
        original = "appat nunchi mattuga undi"
        response = self.predict({
            "age_years": 40,
            "chief_complaint": original,
        })
        self.assertEqual(response.status_code, 200, response.text)
        assessment = response.json()
        self.assertEqual(assessment["triage_level"], "ABSTAIN")
        self.assertEqual(assessment["nurse_alert"]["urgency"], "review")
        self.assertEqual(assessment["nurse_alert"]["complaint"], original)
        self.assertEqual(assessment["nurse_alert"]["association_status"], "unlinked")

    def test_telugu_english_mixed_red_flag_is_not_lost(self):
        response = self.predict({
            "age_years": 40,
            "language": "Telugu",
            "chief_complaint": "తెలుగు వివరాలు; chest pain with shortness of breath",
        })

        self.assertEqual(response.status_code, 200, response.text)
        assessment = response.json()
        self.assertEqual(assessment["triage_level"], 2)
        self.assertIn("RF_CHEST_PAIN_CARDIAC", assessment["red_flags"])
        self.assertIn("RF_RESP_DISTRESS", assessment["red_flags"])
        self.assertEqual(assessment["nurse_alert"]["urgency"], "emergency")

    def test_existing_romanised_telugu_emergency_indicator_is_preserved(self):
        response = self.predict({
            "age_years": 40,
            "language": "Telugu",
            "chief_complaint": "spruha ledu",
        })
        self.assertEqual(response.status_code, 200, response.text)
        assessment = response.json()
        self.assertEqual(assessment["triage_level"], 2)
        self.assertIn("RF_ALTERED_SENSORIUM", assessment["red_flags"])
        self.assertEqual(assessment["nurse_alert"]["urgency"], "emergency")

    def test_unsupported_declared_language_routes_ordinary_complaint_to_review(self):
        response = self.predict({
            "age_years": 40,
            "language": "Bengali",
            "chief_complaint": "ordinary discomfort",
        })
        self.assertEqual(response.status_code, 200, response.text)
        self.assertEqual(response.json()["triage_level"], "ABSTAIN")
        self.assertEqual(response.json()["nurse_alert"]["urgency"], "review")

    def test_unsupported_declared_language_preserves_critical_vital_emergency(self):
        response = self.predict({
            "age_years": 40,
            "language": "Bengali",
            "chief_complaint": "ordinary discomfort",
            "spo2_pct": 84,
        })
        self.assertEqual(response.status_code, 200, response.text)
        self.assertEqual(response.json()["triage_level"], 1)
        self.assertEqual(response.json()["nurse_alert"]["urgency"], "emergency")

    def test_english_negated_emergency_terms_do_not_escalate(self):
        response = self.predict({
            "age_years": 40,
            "language": "English",
            "chief_complaint": "No chest pain and no difficulty breathing",
        })
        self.assertEqual(response.status_code, 200, response.text)
        assessment = response.json()
        self.assertNotIn("RF_CHEST_PAIN_CARDIAC", assessment["red_flags"])
        self.assertNotIn("RF_RESP_DISTRESS", assessment["red_flags"])
        self.assertGreater(assessment["triage_level"], 2)
        self.assertIsNone(assessment.get("nurse_alert"))

    def test_telugu_fallback_retry_with_same_idempotency_key_has_one_alert(self):
        assessment_id = str(uuid4())
        payload = {
            "age_years": 40,
            "language": "Telugu",
            "chief_complaint": "తెలుగు లక్షణ వివరణ",
        }
        first = self.predict(payload, assessment_id)
        repeated = self.predict(payload, assessment_id)
        self.assertEqual(first.status_code, 200, first.text)
        self.assertEqual(repeated.status_code, 200, repeated.text)
        self.assertEqual(first.json()["nurse_alert"]["id"], repeated.json()["nurse_alert"]["id"])
        self.assertEqual(len(main.list_nurse_alerts()), 1)

    def test_predict_surfaces_reversed_blood_pressure_for_manual_review(self):
        response = self.predict({
            "age_years": 40,
            "chief_complaint": "cough",
            "bp_systolic": 80,
            "bp_diastolic": 120,
        })

        self.assertEqual(response.status_code, 200)
        assessment = response.json()
        self.assertEqual(assessment["triage_level"], 2)
        self.assertFalse(assessment["data_quality"]["critical_vital_override"])
        self.assertTrue(assessment["data_quality"]["measurement_verification_required"])
        self.assertEqual(
            assessment["data_quality"]["invalid_vitals"][0]["name"],
            "blood_pressure",
        )

    def test_anonymous_emergency_assessment_creates_visible_unlinked_alert(self):
        response = self.predict({
            "age_years": 40,
            "chief_complaint": "chest pain with shortness of breath",
        })

        self.assertEqual(response.status_code, 200, response.text)
        body = response.json()
        self.assertEqual(body["triage_level"], 2)
        self.assertEqual(body["association_status"], "unlinked")
        self.assertIsNone(body["patient_id"])
        self.assertEqual(body["nurse_alert"]["urgency"], "emergency")
        self.assertIsNone(body["nurse_alert"]["patient_id"])
        self.assertEqual(body["nurse_alert"]["association_status"], "unlinked")
        self.assertEqual(
            [alert["id"] for alert in self.client.get("/nurse-alerts").json()],
            [body["nurse_alert"]["id"]],
        )
        with main.db() as connection:
            self.assertEqual(connection.execute("SELECT COUNT(*) FROM patients").fetchone()[0], 0)

    def test_same_idempotency_key_cannot_be_reused_for_different_assessment(self):
        assessment_id = str(uuid4())
        first = self.predict({
            "age_years": 40,
            "chief_complaint": "doctor ko dikhana hai",
        }, assessment_id)
        conflict = self.predict({
            "age_years": 40,
            "chief_complaint": "chest pain with shortness of breath",
        }, assessment_id)

        self.assertEqual(first.status_code, 200)
        self.assertEqual(conflict.status_code, 409)
        self.assertEqual(len(main.list_nurse_alerts()), 1)

    def test_invalid_visit_id_is_not_silently_left_unlinked(self):
        response = self.predict({
            "visit_id": "OPD-NOT-REGISTERED",
            "age_years": 40,
            "chief_complaint": "doctor ko dikhana hai",
        })

        self.assertEqual(response.status_code, 404)
        self.assertEqual(main.list_nurse_alerts(), [])

    def test_staff_can_link_unlinked_alert_with_auditable_patient_association(self):
        assessment = self.predict({
            "age_years": 40,
            "chief_complaint": "doctor ko dikhana hai",
        }).json()
        registration = self.client.post("/patients", json={
            "name": "Synthetic linked patient",
            "age_years": 40,
            "chief_complaint": "mild headache",
        })
        self.assertEqual(registration.status_code, 201)
        patient_id = registration.json()["patient"]["id"]

        linked = self.client.patch(
            f"/nurse-alerts/{assessment['nurse_alert']['id']}/link",
            json={"patient_id": patient_id},
        )

        self.assertEqual(linked.status_code, 200, linked.text)
        body = linked.json()
        self.assertEqual(body["patient_id"], patient_id)
        self.assertEqual(body["association_status"], "linked")
        self.assertEqual(len(body["association_history"]), 1)
        self.assertEqual(body["association_history"][0]["linked_by_sub"], "synthetic-staff")
        self.assertEqual(body["association_history"][0]["linked_by_role"], "doctor")
        self.assertEqual(body["association_history"][0]["source"], "staff_link")

        repeated = self.client.patch(
            f"/nurse-alerts/{assessment['nurse_alert']['id']}/link",
            json={"patient_id": patient_id},
        )
        self.assertEqual(repeated.status_code, 200)
        self.assertEqual(len(repeated.json()["association_history"]), 1)

    def test_same_assessment_can_be_linked_later_by_its_idempotency_key(self):
        assessment_id = str(uuid4())
        payload = {
            "age_years": 40,
            "chief_complaint": "doctor ko dikhana hai",
        }
        first = self.predict(payload, assessment_id)
        patient = self.client.post("/patients", json={
            "name": "Synthetic later-linked patient",
            "age_years": 40,
            "chief_complaint": "mild headache",
        }).json()["patient"]

        linked = self.predict(
            {**payload, "visit_id": patient["id"]},
            assessment_id,
        )

        self.assertEqual(first.status_code, 200)
        self.assertEqual(linked.status_code, 200, linked.text)
        body = linked.json()
        self.assertEqual(body["patient_id"], patient["id"])
        self.assertEqual(body["association_status"], "linked")
        self.assertEqual(body["nurse_alert"]["id"], first.json()["nurse_alert"]["id"])
        self.assertEqual(
            body["nurse_alert"]["association_history"][0]["source"],
            "assessment_retry",
        )
    def test_normal_patient_creation_does_not_create_nurse_alert(self):
        response = self.client.post("/patients", json={
            "name": "Routine patient",
            "age_years": 40,
            "chief_complaint": "medicine refill",
        })

        self.assertEqual(response.status_code, 201)
        self.assertNotEqual(response.json()["assessment"]["triage_level"], "ABSTAIN")
        self.assertEqual(main.list_nurse_alerts(), [])

    def test_new_abstaining_patient_is_persisted_for_nurse_review(self):
        response = self.client.post("/patients", json={
            "name": "Unassessed patient",
            "age_years": 40,
            "chief_complaint": "doctor ko dikhana hai",
        })

        self.assertEqual(response.status_code, 201)
        body = response.json()
        patient = body["patient"]
        self.assertEqual(body["nurse_alert"]["patient_id"], patient["id"])
        self.assertEqual(body["assessment"]["triage_level"], "ABSTAIN")
        self.assertEqual(patient["triage_level"], "ABSTAIN")
        self.assertEqual(patient["status"], "Nurse review")
        self.assertTrue(patient["requires_nurse_assessment"])
        self.assertEqual(patient["abstention_reason"], body["assessment"]["abstention_reason"])
        self.assertIsNone(patient["department"])
        self.assertIsNone(patient["confidence"])
        linked_alerts = [
            alert for alert in main.list_nurse_alerts()
            if alert["patient_id"] == patient["id"]
        ]
        self.assertEqual(len(linked_alerts), 1)

    def test_existing_patient_abstention_updates_status_and_deduplicates_alert(self):
        created = self.client.post("/patients", json={
            "name": "Returning patient",
            "age_years": 40,
            "chief_complaint": "fever",
        })
        self.assertEqual(created.status_code, 201)
        patient_id = created.json()["patient"]["id"]
        payload = {
            "visit_id": patient_id,
            "age_years": 40,
            "chief_complaint": "doctor ko dikhana hai",
        }

        first = self.predict(payload)
        self.assertEqual(first.status_code, 200)
        first_alert_response = first.json()["nurse_alert"]
        first_alert = next(
            alert for alert in main.list_nurse_alerts()
            if alert["patient_id"] == patient_id
        )
        self.assertEqual(first_alert_response["id"], first_alert["id"])
        second = self.predict(payload)
        self.assertEqual(second.status_code, 200)
        patient = next(
            patient
            for patient in self.client.get("/patients").json()
            if patient["id"] == patient_id
        )
        active_alerts = [
            alert for alert in main.list_nurse_alerts()
            if alert["patient_id"] == patient_id
        ]

        self.assertEqual(patient["triage_level"], "ABSTAIN")
        self.assertEqual(patient["status"], "Nurse review")
        self.assertEqual(len(active_alerts), 1)
        self.assertEqual(active_alerts[0]["id"], first_alert["id"])
        self.assertEqual(second.json()["nurse_alert"]["id"], first_alert["id"])
        self.assertEqual(len(active_alerts[0]["assessment_ids"]), 2)

    def test_same_anonymous_assessment_retry_reuses_alert_without_patient_link(self):
        payload = {
            "age_years": 40,
            "chief_complaint": "doctor ko dikhana hai",
        }
        assessment_id = str(uuid4())
        response = self.predict(payload, assessment_id)
        self.assertEqual(response.status_code, 200)
        alert_id = response.json()["nurse_alert"]["id"]

        for _ in range(2):
            response = self.predict(payload, assessment_id)
            self.assertEqual(response.status_code, 200)
            self.assertEqual(response.json()["nurse_alert"]["id"], alert_id)

        alerts = main.list_nurse_alerts()
        self.assertEqual(len(alerts), 1)
        self.assertEqual(alerts[0]["id"], alert_id)
        self.assertIsNone(alerts[0]["patient_id"])
        self.assertEqual(alerts[0]["complaint"], "doctor ko dikhana hai")
        self.assertEqual(alerts[0]["assessment_ids"], [assessment_id])

    def test_retry_after_acknowledgement_does_not_reopen_same_assessment_alert(self):
        assessment_id = str(uuid4())
        payload = {
            "age_years": 40,
            "chief_complaint": "doctor ko dikhana hai",
        }
        first = self.predict(payload, assessment_id)
        alert_id = first.json()["nurse_alert"]["id"]
        main.acknowledge_nurse_alert(alert_id)

        retry = self.predict(payload, assessment_id)

        self.assertEqual(retry.status_code, 200)
        self.assertEqual(retry.json()["nurse_alert"]["id"], alert_id)
        self.assertIsNotNone(retry.json()["nurse_alert"]["acknowledged_at"])
        self.assertEqual(main.list_nurse_alerts(), [])

    def test_acknowledged_anonymous_alert_is_replaced_on_later_abstention(self):
        first = self.predict({
            "age_years": 40,
            "chief_complaint": "doctor ko dikhana hai",
        })
        old_alert_id = first.json()["nurse_alert"]["id"]
        main.acknowledge_nurse_alert(old_alert_id)

        response = self.predict({
            "age_years": 40,
            "chief_complaint": "doctor ko dikhana hai",
        })

        self.assertEqual(response.status_code, 200)
        new_alert = response.json()["nurse_alert"]
        self.assertNotEqual(new_alert["id"], old_alert_id)
        self.assertEqual(len(main.list_nurse_alerts()), 1)
        self.assertIsNone(new_alert["patient_id"])

    def test_acknowledged_abstention_alert_can_be_reopened_by_new_assessment(self):
        created = self.client.post("/patients", json={
            "name": "Reviewed patient",
            "age_years": 40,
            "chief_complaint": "doctor ko dikhana hai",
        })
        patient_id = created.json()["patient"]["id"]
        old_alert = next(
            alert for alert in main.list_nurse_alerts()
            if alert["patient_id"] == patient_id
        )
        main.acknowledge_nurse_alert(old_alert["id"])
        self.assertFalse(any(
            alert["patient_id"] == patient_id for alert in main.list_nurse_alerts()
        ))

        self.predict({
            "visit_id": patient_id,
            "age_years": 40,
            "chief_complaint": "doctor ko dikhana hai",
        })
        active_alerts = [
            alert for alert in main.list_nurse_alerts()
            if alert["patient_id"] == patient_id
        ]
        self.assertEqual(len(active_alerts), 1)
        self.assertNotEqual(active_alerts[0]["id"], old_alert["id"])

    def test_nurse_review_queue_is_prioritized_above_routine_patients(self):
        abstained = self.client.post("/patients", json={
            "name": "Needs review",
            "age_years": 40,
            "chief_complaint": "doctor ko dikhana hai",
        }).json()["patient"]

        now = datetime.now()
        with main.db() as connection:
            for patient_id, level, status, offset in (
                ("routine", "5", "Waiting", 0),
                ("level-four", "4", "Waiting", 1),
                ("level-three", "3", "Waiting", 2),
                ("level-two", "2", "Clinical review", 3),
                ("emergency", "1", "Clinical review", 4),
            ):
                created_at = (now + timedelta(seconds=offset)).isoformat()
                payload = {"name": patient_id, "chief_complaint": "test"}
                assessment = {
                    "triage_level": level,
                    "department": "Emergency/Casualty" if level == "1" else "General Medicine",
                    "red_flags": [],
                }
                connection.execute(
                    """
                    INSERT INTO patients (
                        id, name, age_years, chief_complaint, payload, triage_level,
                        department, status, wait_minutes, red_flags, confidence, assessment,
                        created_at, updated_at
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, 0, '[]', NULL, ?, ?, ?)
                    """,
                    (
                        patient_id, patient_id, 40, "test", json.dumps(payload), level,
                        assessment["department"], status, json.dumps(assessment),
                        created_at, created_at,
                    ),
                )

        queue_response = self.client.get("/queue")
        review_response = self.client.get("/nurse-review-queue")
        self.assertEqual(queue_response.status_code, 200)
        self.assertEqual(review_response.status_code, 200)
        queue_ids = [patient["id"] for patient in queue_response.json()]
        self.assertLess(queue_ids.index("emergency"), queue_ids.index(abstained["id"]))
        self.assertLess(queue_ids.index("level-two"), queue_ids.index(abstained["id"]))
        self.assertLess(queue_ids.index(abstained["id"]), queue_ids.index("routine"))
        self.assertLess(queue_ids.index(abstained["id"]), queue_ids.index("level-three"))
        self.assertLess(queue_ids.index("level-three"), queue_ids.index("level-four"))
        self.assertLess(queue_ids.index("level-four"), queue_ids.index("routine"))
        self.assertEqual(
            [patient["id"] for patient in review_response.json()],
            [abstained["id"]],
        )


if __name__ == "__main__":
    unittest.main()
