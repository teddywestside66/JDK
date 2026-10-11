from datetime import timedelta

from django.contrib.auth import get_user_model
from django.test import TestCase
from django.utils import timezone
from rest_framework.test import APIClient

from apps.journal.models import Entry, Goal
from apps.journal.services import DashboardService


class JournalApiTests(TestCase):
    def setUp(self):
        self.client = APIClient()
        self.user = get_user_model().objects.create_user(
            email="ana@example.com", password="A-good-new-day!2026"
        )
        self.other = get_user_model().objects.create_user(
            email="other@example.com", password="A-good-new-day!2026"
        )
        self.client.force_login(self.user)
        self.goal = Goal.objects.create(owner=self.user, title="Aprender Python")
        self.other_goal = Goal.objects.create(owner=self.other, title="Meta privada")
        self.entry = Entry.objects.create(
            owner=self.user,
            title="Mi primer proyecto",
            body="Lo terminé",
            occurred_on=timezone.localdate(),
            goal=self.goal,
        )
        self.other_entry = Entry.objects.create(
            owner=self.other,
            title="Registro privado",
            body="Secreto",
            occurred_on=timezone.localdate(),
        )

    def test_lists_only_contain_owned_records(self):
        for path, expected in [("goals", self.goal), ("entries", self.entry)]:
            with self.subTest(path=path):
                data = self.client.get(f"/api/v1/{path}/").data
                self.assertEqual(data["count"], 1)
                self.assertEqual(data["results"][0]["id"], str(expected.pk))

    def test_other_users_records_are_not_accessible_or_mutable(self):
        for path, record in [("goals", self.other_goal), ("entries", self.other_entry)]:
            for method in ["get", "patch", "delete"]:
                with self.subTest(path=path, method=method):
                    call = getattr(self.client, method)
                    response = call(
                        f"/api/v1/{path}/{record.pk}/", {"title": "Intento"}, format="json"
                    )
                    self.assertEqual(response.status_code, 404)
            record.refresh_from_db()

    def test_cannot_complete_someone_elses_goal(self):
        self.assertEqual(
            self.client.post(f"/api/v1/goals/{self.other_goal.pk}/complete/").status_code, 404
        )

    def test_cannot_link_someone_elses_goal(self):
        response = self.client.post(
            "/api/v1/entries/",
            {
                "title": "Un logro",
                "body": "Algo nuevo",
                "kind": "achievement",
                "occurred_on": str(timezone.localdate()),
                "goal": str(self.other_goal.pk),
            },
            format="json",
        )
        self.assertEqual(response.status_code, 400)
        self.assertIn("goal", response.data)

    def test_cannot_reassign_record_owner(self):
        response = self.client.patch(
            f"/api/v1/entries/{self.entry.pk}/",
            {"owner": self.other.pk, "title": "Nuevo título"},
            format="json",
        )
        self.assertEqual(response.status_code, 200)
        self.entry.refresh_from_db()
        self.assertEqual(self.entry.owner, self.user)

    def test_create_goal_and_entry_with_default_owner(self):
        goal = self.client.post("/api/v1/goals/", {"title": "Nueva meta"}, format="json")
        self.assertEqual(goal.status_code, 201, goal.data)
        entry = self.client.post(
            "/api/v1/entries/",
            {
                "title": "Avancé",
                "body": "Un primer paso",
                "occurred_on": str(timezone.localdate()),
                "goal": goal.data["id"],
            },
            format="json",
        )
        self.assertEqual(entry.status_code, 201, entry.data)
        self.assertEqual(Entry.objects.get(pk=entry.data["id"]).owner, self.user)

    def test_future_entry_is_rejected(self):
        response = self.client.patch(
            f"/api/v1/entries/{self.entry.pk}/",
            {"occurred_on": str(timezone.localdate() + timedelta(days=1))},
            format="json",
        )
        self.assertEqual(response.status_code, 400)

    def test_progress_100_completes_goal(self):
        response = self.client.patch(
            f"/api/v1/goals/{self.goal.pk}/", {"progress": 100, "status": "active"}, format="json"
        )
        self.assertEqual(response.status_code, 200, response.data)
        self.assertEqual(response.data["status"], "completed")
        self.assertIsNotNone(response.data["completed_at"])

    def test_explicit_completion_sets_progress_and_timestamp(self):
        response = self.client.post(f"/api/v1/goals/{self.goal.pk}/complete/")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data["progress"], 100)
        first_completion = response.data["completed_at"]
        self.assertEqual(
            self.client.post(f"/api/v1/goals/{self.goal.pk}/complete/").data["completed_at"],
            first_completion,
        )

    def test_lowering_progress_reopens_completed_goal(self):
        self.client.post(f"/api/v1/goals/{self.goal.pk}/complete/")
        response = self.client.patch(
            f"/api/v1/goals/{self.goal.pk}/", {"progress": 60}, format="json"
        )
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data["status"], "active")
        self.assertIsNone(response.data["completed_at"])

    def test_reopening_without_progress_resets_to_zero(self):
        self.client.post(f"/api/v1/goals/{self.goal.pk}/complete/")
        response = self.client.patch(
            f"/api/v1/goals/{self.goal.pk}/", {"status": "active"}, format="json"
        )
        self.assertEqual(response.data["status"], "active")
        self.assertEqual(response.data["progress"], 0)

    def test_progress_outside_range_is_rejected(self):
        for progress in [-1, 101]:
            self.assertEqual(
                self.client.patch(
                    f"/api/v1/goals/{self.goal.pk}/", {"progress": progress}, format="json"
                ).status_code,
                400,
            )

    def test_deleting_goal_preserves_entries(self):
        self.assertEqual(self.client.delete(f"/api/v1/goals/{self.goal.pk}/").status_code, 204)
        self.entry.refresh_from_db()
        self.assertIsNone(self.entry.goal)

    def test_search_and_filters(self):
        self.assertEqual(
            self.client.get("/api/v1/entries/?search=proyecto&kind=achievement").data["count"], 1
        )
        self.assertEqual(self.client.get("/api/v1/entries/?kind=learning").data["count"], 0)
        self.assertEqual(self.client.get("/api/v1/goals/?status=paused").data["count"], 0)
        self.assertEqual(self.client.get("/api/v1/entries/?kind=invalid").status_code, 400)
        self.assertEqual(self.client.get("/api/v1/goals/?status=invalid").status_code, 400)

    def test_paginated_results_are_bounded(self):
        Goal.objects.bulk_create([Goal(owner=self.user, title=f"Meta {i}") for i in range(30)])
        response = self.client.get("/api/v1/goals/")
        self.assertEqual(response.data["count"], 31)
        self.assertEqual(len(response.data["results"]), 25)
        self.assertIsNotNone(response.data["next"])

    def test_dashboard_is_scoped_to_owner(self):
        response = self.client.get("/api/v1/dashboard/")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data["entries_count"], 1)
        self.assertEqual(response.data["achievements_count"], 1)
        self.assertEqual(response.data["active_goals_count"], 1)
        self.assertEqual(response.data["completed_goals_count"], 0)
        self.assertEqual(response.data["recent_entries"][0]["title"], self.entry.title)

    def test_dashboard_uses_four_queries_without_n_plus_one(self):
        for i in range(10):
            Entry.objects.create(
                owner=self.user,
                title=f"Paso {i}",
                body="Avance",
                occurred_on=timezone.localdate(),
                goal=self.goal,
            )
        with self.assertNumQueries(4):
            data = DashboardService.summarize(user=self.user)
            list(data["recent_entries"])
            list(data["upcoming_goals"])

    def test_all_journal_endpoints_require_authentication(self):
        self.client.logout()
        for path in ["entries/", "goals/", "dashboard/"]:
            self.assertEqual(self.client.get(f"/api/v1/{path}").status_code, 403)
