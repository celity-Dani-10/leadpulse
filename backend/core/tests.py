from django.contrib.auth import get_user_model
from django.urls import reverse
from rest_framework.test import APITestCase
from rest_framework import status

from .models import Lead, ActivityLog

User = get_user_model()


def make_user(email, role, password="Passw0rd!123"):
    user = User.objects.create_user(email=email, password=password, role=role, full_name=email.split("@")[0])
    return user


class AuthAndPermissionTests(APITestCase):
    """Covers the required 'auth rules' test coverage."""

    def setUp(self):
        self.admin = make_user("admin@test.com", User.ROLE_ADMIN)
        self.admin.is_staff = True
        self.admin.is_superuser = True
        self.admin.save()
        self.member_a = make_user("member.a@test.com", User.ROLE_MEMBER)
        self.member_b = make_user("member.b@test.com", User.ROLE_MEMBER)

        self.lead_assigned_to_a = Lead.objects.create(
            full_name="Lead One", email="l1@example.com", assigned_to=self.member_a,
        )

    def auth(self, user):
        self.client.force_authenticate(user=user)

    def test_unauthenticated_cannot_list_leads(self):
        url = reverse("lead-list")
        resp = self.client.get(url)
        self.assertEqual(resp.status_code, status.HTTP_401_UNAUTHORIZED)

    def test_any_authenticated_user_can_view_all_leads(self):
        self.auth(self.member_b)
        resp = self.client.get(reverse("lead-list"))
        self.assertEqual(resp.status_code, status.HTTP_200_OK)
        self.assertEqual(resp.data["count"], 1)

    def test_member_cannot_edit_lead_not_assigned_to_them(self):
        self.auth(self.member_b)  # lead is assigned to member_a, not member_b
        url = reverse("lead-detail", args=[self.lead_assigned_to_a.id])
        resp = self.client.patch(url, {"status": "contacted"}, format="json")
        self.assertEqual(resp.status_code, status.HTTP_403_FORBIDDEN)

    def test_member_can_edit_lead_assigned_to_them(self):
        self.auth(self.member_a)
        url = reverse("lead-detail", args=[self.lead_assigned_to_a.id])
        resp = self.client.patch(url, {"status": "contacted"}, format="json")
        self.assertEqual(resp.status_code, status.HTTP_200_OK)
        self.assertEqual(resp.data["status"], "contacted")

    def test_member_cannot_reassign_a_lead(self):
        self.auth(self.member_a)
        url = reverse("lead-detail", args=[self.lead_assigned_to_a.id])
        resp = self.client.patch(url, {"assigned_to_id": self.member_b.id}, format="json")
        self.assertEqual(resp.status_code, status.HTTP_400_BAD_REQUEST)

    def test_member_cannot_delete_lead(self):
        self.auth(self.member_a)
        url = reverse("lead-detail", args=[self.lead_assigned_to_a.id])
        resp = self.client.delete(url)
        self.assertEqual(resp.status_code, status.HTTP_403_FORBIDDEN)

    def test_admin_can_delete_lead(self):
        self.auth(self.admin)
        url = reverse("lead-detail", args=[self.lead_assigned_to_a.id])
        resp = self.client.delete(url)
        self.assertEqual(resp.status_code, status.HTTP_204_NO_CONTENT)

    def test_admin_can_reassign_lead(self):
        self.auth(self.admin)
        url = reverse("lead-detail", args=[self.lead_assigned_to_a.id])
        resp = self.client.patch(url, {"assigned_to_id": self.member_b.id}, format="json")
        self.assertEqual(resp.status_code, status.HTTP_200_OK)
        self.assertEqual(resp.data["assigned_to"]["id"], self.member_b.id)

    def test_member_cannot_access_user_list(self):
        self.auth(self.member_a)
        resp = self.client.get(reverse("user-list"))
        self.assertEqual(resp.status_code, status.HTTP_403_FORBIDDEN)


class CoreFlowTests(APITestCase):
    """Covers the required 'at least two core flows' test coverage."""

    def setUp(self):
        self.admin = make_user("admin2@test.com", User.ROLE_ADMIN)
        self.admin.is_staff = True
        self.admin.is_superuser = True
        self.admin.save()

    def test_public_capture_flow_creates_lead_and_activity_entry(self):
        """Flow 1: public form submission -> lead exists -> visible to staff -> activity logged."""
        url = reverse("public-lead-create")
        payload = {
            "full_name": "Priya Shah", "email": "priya@example.com",
            "phone": "9999999999", "company": "Shah Retail", "message": "Interested in a quote",
        }
        resp = self.client.post(url, payload, format="json")
        self.assertEqual(resp.status_code, status.HTTP_201_CREATED)

        lead = Lead.objects.get(email="priya@example.com")
        self.assertEqual(lead.status, Lead.STATUS_NEW)
        self.assertIsNone(lead.assigned_to)

        activity = ActivityLog.objects.filter(lead=lead, action=ActivityLog.ACTION_CREATED)
        self.assertTrue(activity.exists())

        # It should now be visible to an authenticated staff member.
        self.client.force_authenticate(user=self.admin)
        list_resp = self.client.get(reverse("lead-list"))
        emails = [row["email"] for row in list_resp.data["results"]]
        self.assertIn("priya@example.com", emails)

    def test_status_update_flow_writes_activity_trail(self):
        """Flow 2: admin assigns + progresses a lead through the pipeline,
        and every transition lands in the activity trail with a note attached."""
        lead = Lead.objects.create(full_name="Sam Lee", email="sam@example.com")
        self.client.force_authenticate(user=self.admin)

        member = make_user("member.c@test.com", User.ROLE_MEMBER)
        url = reverse("lead-detail", args=[lead.id])

        resp = self.client.patch(url, {"assigned_to_id": member.id}, format="json")
        self.assertEqual(resp.status_code, status.HTTP_200_OK)

        resp = self.client.patch(url, {"status": "qualified"}, format="json")
        self.assertEqual(resp.status_code, status.HTTP_200_OK)

        note_url = reverse("lead-notes", args=[lead.id])
        resp = self.client.post(note_url, {"content": "Had a great discovery call"}, format="json")
        self.assertEqual(resp.status_code, status.HTTP_201_CREATED)

        actions = list(
            ActivityLog.objects.filter(lead=lead).order_by("created_at").values_list("action", flat=True)
        )
        self.assertIn(ActivityLog.ACTION_ASSIGNED, actions)
        self.assertIn(ActivityLog.ACTION_STATUS_CHANGED, actions)
        self.assertIn(ActivityLog.ACTION_NOTE_ADDED, actions)
