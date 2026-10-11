from django.contrib.auth import get_user_model
from django.test import TestCase


class PageTests(TestCase):
    def test_guest_is_redirected_to_login(self):
        self.assertRedirects(self.client.get("/"), "/login/?next=/")

    def test_auth_pages_render(self):
        for path in ["/login/", "/register/"]:
            response = self.client.get(path)
            self.assertEqual(response.status_code, 200)
            self.assertContains(response, "Rumbo", html=False)

    def test_dashboard_renders_user_name_safely(self):
        user = get_user_model().objects.create_user(
            email="test@example.com", first_name="<script>alert(1)</script>"
        )
        self.client.force_login(user)
        response = self.client.get("/")
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "&lt;script&gt;")
        self.assertNotContains(response, "<script>alert(1)</script>")

    def test_health_is_public(self):
        self.assertJSONEqual(self.client.get("/health/").content, {"status": "ok"})
