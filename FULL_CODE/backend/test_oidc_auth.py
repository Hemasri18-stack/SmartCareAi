import os
import tempfile
import unittest
from datetime import datetime, timedelta, timezone
from time import sleep
from types import SimpleNamespace
from unittest.mock import patch
from uuid import uuid4

import jwt
from cryptography.hazmat.primitives.asymmetric import ec, rsa
from fastapi.testclient import TestClient

import main


class FakeJwksClient:
    def __init__(self, public_key):
        self.public_key = public_key

    def get_signing_key_from_jwt(self, token):
        jwt.get_unverified_header(token)
        return SimpleNamespace(key=self.public_key)


class OIDCTokenValidationTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.private_key = rsa.generate_private_key(public_exponent=65537, key_size=2048)
        cls.public_key = cls.private_key.public_key()

    def setUp(self):
        self.config_patches = [
            patch.object(main, "OIDC_CONFIGURATION_COMPLETE", True),
            patch.object(main, "OIDC_ISSUER", "https://issuer.example.test"),
            patch.object(main, "OIDC_AUDIENCE", "medq-api"),
            patch.object(main, "OIDC_ROLE_CLAIM", "roles"),
            patch.object(main, "OIDC_PATIENT_ID_CLAIM", "medq_patient_id"),
            patch.object(main, "OIDC_ROLE_MAP", {
                "medq-patient": "patient",
                "medq-nurse": "nurse",
                "medq-doctor": "doctor",
                "medq-admin": "admin",
            }),
            patch.object(main, "OIDC_JWKS_CLIENT", FakeJwksClient(self.public_key)),
        ]
        for item in self.config_patches:
            item.start()

    def tearDown(self):
        for item in reversed(self.config_patches):
            item.stop()

    def issue_token(self, signing_key=None, algorithm="RS256", **claim_overrides):
        now = datetime.now(timezone.utc)
        claims = {
            "iss": "https://issuer.example.test",
            "aud": "medq-api",
            "sub": "synthetic-subject",
            "iat": now,
            "exp": now + timedelta(minutes=5),
            "roles": ["medq-doctor"],
            "medq_patient_id": None,
            "name": "Synthetic OIDC User",
            "email": "oidc-user@example.test",
        }
        claims.update(claim_overrides)
        return jwt.encode(claims, signing_key or self.private_key, algorithm=algorithm)

    def test_valid_token_maps_only_configured_identity_claims(self):
        token = self.issue_token()
        context = main.authenticate_oidc_bearer(token)

        self.assertEqual(context, {
            "sub": "synthetic-subject",
            "role": "doctor",
            "patient_id": None,
            "name": "Synthetic OIDC User",
            "email": "oidc-user@example.test",
        })

    def test_invalid_audience_and_expired_tokens_are_rejected(self):
        wrong_audience = self.issue_token(aud="different-api")
        missing_audience = self.issue_token(aud=None)
        expired = self.issue_token(
            exp=datetime.now(timezone.utc) - timedelta(minutes=1),
        )

        with self.assertRaises(main.OIDCAuthorizationError):
            main.authenticate_oidc_bearer(wrong_audience)
        with self.assertRaises(main.OIDCAuthorizationError):
            main.authenticate_oidc_bearer(missing_audience)
        with self.assertRaises(main.OIDCAuthorizationError):
            main.authenticate_oidc_bearer(expired)

    def test_invalid_signature_and_wrong_issuer_are_rejected(self):
        other_key = rsa.generate_private_key(public_exponent=65537, key_size=2048)
        invalid_signature = self.issue_token(signing_key=other_key)
        wrong_issuer = self.issue_token(iss="https://attacker.example.test")
        missing_issuer_claims = jwt.decode(
            self.issue_token(),
            options={"verify_signature": False},
        )
        missing_issuer_claims.pop("iss")
        missing_issuer = jwt.encode(missing_issuer_claims, self.private_key, algorithm="RS256")

        with self.assertRaises(main.OIDCAuthorizationError):
            main.authenticate_oidc_bearer(invalid_signature)
        with self.assertRaises(main.OIDCAuthorizationError):
            main.authenticate_oidc_bearer(wrong_issuer)
        with self.assertRaises(main.OIDCAuthorizationError):
            main.authenticate_oidc_bearer(missing_issuer)

    def test_es256_is_permitted_and_hmac_is_rejected(self):
        private_key = ec.generate_private_key(ec.SECP256R1())
        es256_token = self.issue_token(
            signing_key=private_key,
            algorithm="ES256",
        )
        with patch.object(
            main,
            "OIDC_JWKS_CLIENT",
            FakeJwksClient(private_key.public_key()),
        ):
            context = main.authenticate_oidc_bearer(es256_token)
        self.assertEqual(context["role"], "doctor")

        hmac_token = jwt.encode(
            {
                "iss": "https://issuer.example.test",
                "aud": "medq-api",
                "sub": "synthetic-subject",
                "iat": datetime.now(timezone.utc),
                "exp": datetime.now(timezone.utc) + timedelta(minutes=5),
                "roles": ["medq-doctor"],
            },
            "not-a-trusted-jwks-key-with-sufficient-length",
            algorithm="HS256",
        )
        with self.assertRaises(main.OIDCAuthorizationError):
            main.authenticate_oidc_bearer(hmac_token)

    def test_missing_role_claim_is_rejected(self):
        token = self.issue_token(roles=None)

        with self.assertRaises(main.OIDCAuthorizationError):
            main.authenticate_oidc_bearer(token)

    def test_patient_role_requires_a_linked_patient_claim(self):
        token = self.issue_token(roles=["medq-patient"])

        with self.assertRaises(main.OIDCAuthorizationError):
            main.authenticate_oidc_bearer(token)

    def test_multiple_mapped_roles_are_rejected_as_ambiguous(self):
        token = self.issue_token(roles=["medq-doctor", "medq-admin"])

        with self.assertRaises(main.OIDCAuthorizationError):
            main.authenticate_oidc_bearer(token)


class OIDCAccessControlTests(unittest.TestCase):
    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.db_path_override = patch.object(
            main,
            "DB_PATH",
            os.path.join(self.temp_dir.name, "oidc.db"),
        )
        self.db_path_override.start()
        self.config_override = patch.object(main, "OIDC_CONFIGURATION_COMPLETE", True)
        self.config_override.start()
        self.auth_override = patch.object(
            main,
            "authenticate_oidc_bearer",
            side_effect=self.authenticate_test_token,
        )
        self.auth_override.start()
        self.client = TestClient(main.app)
        self.client.__enter__()
        self.client.headers.update({"Authorization": "Bearer staff"})

    def tearDown(self):
        self.client.__exit__(None, None, None)
        self.auth_override.stop()
        self.config_override.stop()
        self.db_path_override.stop()
        self.temp_dir.cleanup()

    @staticmethod
    def authenticate_test_token(token):
        if token.startswith("patient:"):
            return {
                "sub": token,
                "role": "patient",
                "patient_id": token.removeprefix("patient:"),
                "name": None,
                "email": None,
            }
        if token in {"nurse", "admin"}:
            return {
                "sub": f"synthetic-{token}",
                "role": token,
                "patient_id": None,
                "name": f"Synthetic {token.title()}",
                "email": None,
            }
        return {
            "sub": "synthetic-staff",
            "role": "doctor",
            "patient_id": None,
            "name": "Synthetic Staff",
            "email": None,
        }

    def register_patient(self, name):
        response = self.client.post("/patients", json={
            "name": name,
            "age_years": 42,
            "chief_complaint": "mild headache",
        })
        self.assertEqual(response.status_code, 201, response.text)
        return response.json()["patient"]["id"]

    def test_unconfigured_oidc_fails_closed_for_patient_data(self):
        with patch.object(main, "OIDC_CONFIGURATION_COMPLETE", False):
            self.assertEqual(self.client.get("/health").status_code, 200)
            self.assertEqual(
                self.client.get("/auth/oidc-config").json()["enabled"],
                False,
            )
            response = self.client.get("/patients")

        self.assertEqual(response.status_code, 503)

    def test_patient_access_is_scoped_and_staff_routes_are_forbidden(self):
        first_patient_id = self.register_patient("Synthetic patient one")
        sleep(0.01)
        second_patient_id = self.register_patient("Synthetic patient two")

        patient_headers = {"Authorization": f"Bearer patient:{first_patient_id}"}
        records = self.client.get("/patients", headers=patient_headers)
        self.assertEqual(records.status_code, 200, records.text)
        self.assertEqual([item["id"] for item in records.json()], [first_patient_id])
        self.assertEqual(self.client.get("/queue", headers=patient_headers).status_code, 403)
        self.assertEqual(
            self.client.post("/patients", json={
                "name": "Unauthorized synthetic patient",
                "age_years": 30,
                "chief_complaint": "headache",
            }, headers=patient_headers).status_code,
            403,
        )

        access_token = "a" * 64
        session_response = self.client.post(
            "/assessment-sessions",
            headers=patient_headers,
            json={
                "language": "en",
                "first_question_text": "Describe your concern.",
                "request_id": str(uuid4()),
                "access_token": access_token,
            },
        )
        self.assertEqual(session_response.status_code, 201, session_response.text)
        self.assertEqual(session_response.json()["patient_id"], first_patient_id)
        other_patient_headers = {"Authorization": f"Bearer patient:{second_patient_id}"}
        other_owner = self.client.get(
            f"/assessment-sessions/{session_response.json()['id']}",
            headers={
                **other_patient_headers,
                "X-Assessment-Token": access_token,
            },
        )
        self.assertEqual(other_owner.status_code, 404)

    def test_missing_bearer_token_is_rejected(self):
        response = self.client.get("/patients", headers={"Authorization": ""})

        self.assertEqual(response.status_code, 401)

    def test_invalid_bearer_token_is_rejected_by_backend(self):
        with patch.object(
            main,
            "authenticate_oidc_bearer",
            side_effect=main.OIDCAuthorizationError("invalid test token"),
        ):
            response = self.client.get(
                "/patients",
                headers={"Authorization": "Bearer invalid"},
            )

        self.assertEqual(response.status_code, 401)

    def test_cors_preflight_is_allowed_without_a_bearer_token(self):
        response = self.client.options(
            "/patients",
            headers={
                "Origin": "http://127.0.0.1:5173",
                "Access-Control-Request-Method": "GET",
                "Access-Control-Request-Headers": "authorization,content-type,idempotency-key",
            },
        )

        self.assertEqual(response.status_code, 200, response.text)
        self.assertEqual(
            response.headers["access-control-allow-origin"],
            "http://127.0.0.1:5173",
        )
        self.assertIn(
            "authorization",
            response.headers["access-control-allow-headers"].casefold(),
        )
        self.assertIn(
            "idempotency-key",
            response.headers["access-control-allow-headers"].casefold(),
        )

    def test_disallowed_cors_origin_is_rejected(self):
        response = self.client.options(
            "/patients",
            headers={
                "Origin": "https://untrusted.example.test",
                "Access-Control-Request-Method": "GET",
                "Access-Control-Request-Headers": "authorization",
            },
        )

        self.assertEqual(response.status_code, 400)
        self.assertNotIn("access-control-allow-origin", response.headers)

    def test_allowed_actual_origin_receives_cors_header(self):
        response = self.client.get(
            "/health",
            headers={"Origin": "http://127.0.0.1:5173"},
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(
            response.headers["access-control-allow-origin"],
            "http://127.0.0.1:5173",
        )

    def test_cors_configuration_rejects_wildcard_and_insecure_remote_origin(self):
        for value in ("*", "https://*.example.test", "http://untrusted.example.test"):
            with self.subTest(value=value), self.assertRaises(ValueError):
                main.parse_cors_origins(value)
        self.assertEqual(main.parse_cors_origins(""), [])
        self.assertEqual(
            main.parse_cors_origins("https://medq.example.test:443"),
            ["https://medq.example.test"],
        )

    def test_nurse_doctor_admin_and_patient_routes_follow_role_policy(self):
        nurse_headers = {"Authorization": "Bearer nurse"}
        self.assertEqual(self.client.get("/queue", headers=nurse_headers).status_code, 200)
        self.assertEqual(self.client.get("/analytics", headers=nurse_headers).status_code, 403)
        self.assertEqual(self.client.get("/nurse-alerts", headers=nurse_headers).status_code, 200)
        self.assertEqual(self.client.get("/evaluation", headers=nurse_headers).status_code, 403)

        doctor_headers = {"Authorization": "Bearer staff"}
        self.assertEqual(self.client.get("/analytics", headers=doctor_headers).status_code, 200)
        self.assertEqual(self.client.get("/evaluation", headers=doctor_headers).status_code, 403)
        self.assertEqual(self.client.get("/nurse-alerts", headers=doctor_headers).status_code, 200)

        admin_headers = {"Authorization": "Bearer admin"}
        self.assertEqual(self.client.get("/analytics", headers=admin_headers).status_code, 200)
        self.assertEqual(self.client.get("/nurse-alerts", headers=admin_headers).status_code, 200)
        self.assertEqual(self.client.get("/safety-policy", headers=admin_headers).status_code, 200)

        patient_headers = {"Authorization": "Bearer patient:unlinked"}
        self.assertEqual(self.client.get("/nurse-alerts", headers=patient_headers).status_code, 403)
        self.assertEqual(
            self.client.patch(
                "/nurse-alerts/alert-id/link",
                json={"patient_id": "patient-id"},
                headers=patient_headers,
            ).status_code,
            403,
        )


if __name__ == "__main__":
    unittest.main()
