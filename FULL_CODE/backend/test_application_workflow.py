import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from uuid import uuid4

from fastapi.testclient import TestClient

import main


class ApplicationWorkflowTests(unittest.TestCase):
    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.db_path = os.path.join(self.temp_dir.name, "workflow.db")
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

    def tearDown(self):
        self.auth_override.stop()
        self.oidc_config_override.stop()
        self.db_path_override.stop()
        self.temp_dir.cleanup()

    def test_import_does_not_initialize_default_database(self):
        import_env = os.environ.copy()
        import_env["SMARTCARE_DB"] = self.db_path
        subprocess.run(
            [sys.executable, "-c", "import main"],
            cwd=Path(__file__).resolve().parent,
            env=import_env,
            check=True,
            capture_output=True,
            text=True,
        )
        self.assertFalse(Path(self.db_path).exists())

    def test_patient_assessment_alert_queue_status_and_restart_persist(self):
        with TestClient(main.app) as client:
            client.headers.update({"Authorization": "Bearer synthetic-test-token"})
            self.assertEqual(client.get("/health").status_code, 200)

            registration = client.post("/patients", json={
                "name": "Synthetic workflow patient",
                "age_years": 42,
                "sex": "Other",
                "chief_complaint": "fever",
            })
            self.assertEqual(registration.status_code, 201)
            patient_id = registration.json()["patient"]["id"]

            assessment = client.post("/predict", json={
                "visit_id": patient_id,
                "age_years": 42,
                "chief_complaint": "chest pain with shortness of breath",
            }, headers={"Idempotency-Key": str(uuid4())})
            self.assertEqual(assessment.status_code, 200)
            self.assertEqual(assessment.json()["triage_level"], 2)
            self.assertEqual(assessment.json()["nurse_alert"]["urgency"], "emergency")

            patient = next(
                item for item in client.get("/patients").json()
                if item["id"] == patient_id
            )
            self.assertEqual(patient["complaint"], "chest pain with shortness of breath")
            self.assertEqual(
                patient["payload"]["chief_complaint"],
                "chest pain with shortness of breath",
            )
            self.assertEqual(patient["status"], "Clinical review")

            alert = client.post("/nurse-alerts", json={
                "urgency": "emergency",
                "complaint": patient["complaint"],
                "reason": "Synthetic workflow emergency review",
                "patient_id": patient_id,
            })
            self.assertEqual(alert.status_code, 201)
            alert_id = alert.json()["id"]
            self.assertEqual(alert.json()["patient_id"], patient_id)

            queue = client.get("/queue").json()
            self.assertEqual([item["id"] for item in queue], [patient_id])
            self.assertEqual(client.get("/nurse-alerts").json()[0]["id"], alert_id)

            acknowledged = client.patch(f"/nurse-alerts/{alert_id}/acknowledge")
            self.assertEqual(acknowledged.status_code, 200)
            self.assertEqual(client.get("/nurse-alerts").json(), [])

            updated = client.patch(
                f"/patients/{patient_id}/status",
                json={"status": "Completed"},
            )
            self.assertEqual(updated.status_code, 200)
            self.assertEqual(updated.json()["status"], "Completed")
            self.assertEqual(client.get("/queue").json(), [])
            self.assertEqual(client.get("/analytics").json()["waiting"], 0)

        with TestClient(main.app) as restarted_client:
            restarted_client.headers.update({"Authorization": "Bearer synthetic-test-token"})
            persisted = restarted_client.get("/patients").json()
            self.assertEqual(len(persisted), 1)
            self.assertEqual(persisted[0]["id"], patient_id)
            self.assertEqual(persisted[0]["status"], "Completed")
            self.assertEqual(restarted_client.get("/nurse-alerts").json(), [])


if __name__ == "__main__":
    unittest.main()
