from django.contrib.auth import get_user_model
from django.core.cache import cache
from django.db import IntegrityError, transaction
from django.test import TestCase
from rest_framework.test import APIClient

User = get_user_model()
PASSWORD = "A-new-chapter!2026"


class AccountApiTests(TestCase):
    def setUp(self):
        cache.clear()
        self.client = APIClient()
        self.user = User.objects.create_user(
            email="ana@example.com", password=PASSWORD, first_name="Ana"
        )

    def test_anonymous_cannot_read_profile(self):
        self.assertEqual(self.client.get("/api/v1/me/").status_code, 403)

    def test_registration_normalizes_email_and_hashes_password(self):
        response = self.client.post(
            "/api/v1/auth/register/",
            {
                "email": "MARIO@Example.COM",
                "password": PASSWORD,
                "first_name": "Mario",
            },
        )
        self.assertEqual(response.status_code, 201, response.data)
        user = User.objects.get(email="mario@example.com")
        self.assertTrue(user.check_password(PASSWORD))
        self.assertNotIn("password", response.data)
        self.assertEqual(self.client.get("/api/v1/me/").data["id"], user.pk)

    def test_registration_rejects_weak_password(self):
        response = self.client.post(
            "/api/v1/auth/register/",
            {
                "email": "new@example.com",
                "password": "123",
                "first_name": "Nueva",
            },
        )
        self.assertEqual(response.status_code, 400)
        self.assertIn("password", response.data)
        self.assertFalse(User.objects.filter(email="new@example.com").exists())

    def test_duplicate_email_has_validation_error(self):
        response = self.client.post(
            "/api/v1/auth/register/",
            {
                "email": "ANA@EXAMPLE.COM",
                "password": PASSWORD,
                "first_name": "Otra",
            },
        )
        self.assertEqual(response.status_code, 400)
        self.assertEqual(User.objects.count(), 1)

    def test_database_rejects_case_insensitive_duplicate_email(self):
        with self.assertRaises(IntegrityError), transaction.atomic():
            User.objects.create(email="ANA@EXAMPLE.COM")

    def test_login_accepts_email_in_uppercase(self):
        response = self.client.post(
            "/api/v1/auth/login/", {"email": "ANA@EXAMPLE.COM", "password": PASSWORD}
        )
        self.assertEqual(response.status_code, 200)
        self.assertEqual(self.client.get("/api/v1/me/").data["id"], self.user.pk)

    def test_inactive_user_cannot_login(self):
        self.user.is_active = False
        self.user.save(update_fields=["is_active"])
        response = self.client.post(
            "/api/v1/auth/login/", {"email": self.user.email, "password": PASSWORD}
        )
        self.assertEqual(response.status_code, 403)

    def test_cannot_escalate_own_permissions(self):
        self.client.force_login(self.user)
        response = self.client.patch(
            "/api/v1/me/",
            {
                "is_staff": True,
                "is_superuser": True,
                "email": "other@example.com",
                "first_name": "Anita",
            },
        )
        self.assertEqual(response.status_code, 200)
        self.user.refresh_from_db()
        self.assertFalse(self.user.is_staff)
        self.assertFalse(self.user.is_superuser)
        self.assertEqual(self.user.email, "ana@example.com")
        self.assertEqual(self.user.first_name, "Anita")

    def test_password_change_retains_current_session(self):
        self.client.force_login(self.user)
        response = self.client.post(
            "/api/v1/me/password/",
            {"current_password": PASSWORD, "new_password": "Another-great-journey!2040"},
        )
        self.assertEqual(response.status_code, 204)
        self.user.refresh_from_db()
        self.assertTrue(self.user.check_password("Another-great-journey!2040"))
        self.assertEqual(self.client.get("/api/v1/me/").status_code, 200)

    def test_wrong_current_password_does_not_change_password(self):
        self.client.force_login(self.user)
        response = self.client.post(
            "/api/v1/me/password/",
            {"current_password": "wrong", "new_password": "Another-great-journey!2040"},
        )
        self.assertEqual(response.status_code, 400)
        self.user.refresh_from_db()
        self.assertTrue(self.user.check_password(PASSWORD))

    def test_logout_removes_session(self):
        self.client.force_login(self.user)
        self.assertEqual(self.client.post("/api/v1/auth/logout/").status_code, 204)
        self.assertEqual(self.client.get("/api/v1/me/").status_code, 403)


class CsrfTests(TestCase):
    def setUp(self):
        self.client = APIClient(enforce_csrf_checks=True)
        self.user = User.objects.create_user(email="ana@example.com", password=PASSWORD)

    def test_anonymous_login_requires_csrf_token(self):
        response = self.client.post(
            "/api/v1/auth/login/", {"email": self.user.email, "password": PASSWORD}
        )
        self.assertEqual(response.status_code, 403)

    def test_registration_requires_csrf_token(self):
        response = self.client.post(
            "/api/v1/auth/register/",
            {"email": "new@example.com", "password": PASSWORD, "first_name": "Ana"},
        )
        self.assertEqual(response.status_code, 403)

    def test_login_with_csrf_then_write_with_rotated_token(self):
        token = self.client.get("/api/v1/auth/csrf/").data["csrfToken"]
        response = self.client.post(
            "/api/v1/auth/login/",
            {"email": self.user.email, "password": PASSWORD},
            HTTP_X_CSRFTOKEN=token,
        )
        self.assertEqual(response.status_code, 200)
        self.assertEqual(self.client.patch("/api/v1/me/", {"first_name": "Ana"}).status_code, 403)
        rotated = self.client.cookies["csrftoken"].value
        self.assertEqual(
            self.client.patch(
                "/api/v1/me/", {"first_name": "Ana"}, HTTP_X_CSRFTOKEN=rotated
            ).status_code,
            200,
        )
