from datetime import timedelta

from django.contrib.auth.models import User
from django.test import TestCase
from django.urls import reverse
from django.utils import timezone

from .models import CIO, Event, Membership


class ProfileFlowRegressionTests(TestCase):
	def setUp(self):
		self.owner = User.objects.create_user(username="owner", password="pw12345")
		self.owner.profile.role = "cio"
		self.owner.profile.save(update_fields=["role"])

		self.member = User.objects.create_user(username="member", password="pw12345")
		self.other = User.objects.create_user(username="other", password="pw12345")

		self.cio = CIO.objects.create(
			name="Robotics Club",
			description="Builds robots",
			created_by=self.owner,
			status="public",
		)

	def test_create_event_rejects_past_datetime(self):
		self.client.login(username="owner", password="pw12345")
		past_input = (timezone.localtime(timezone.now()) - timedelta(hours=2)).strftime("%Y-%m-%dT%H:%M")

		response = self.client.post(
			reverse("profiles:create_event", args=[self.cio.id]),
			{
				"title": "Past Event",
				"description": "Should fail",
				"date": past_input,
			},
		)

		self.assertEqual(response.status_code, 200)
		self.assertContains(response, "must be in the future")
		self.assertFalse(Event.objects.filter(title="Past Event").exists())

	def test_rsvp_rejected_for_past_event(self):
		Membership.objects.create(user=self.member, cio=self.cio, status="approved")
		past_event = Event.objects.create(
			title="Old Meetup",
			description="Already happened",
			date=timezone.now() - timedelta(days=1),
			cio=self.cio,
			host=self.owner,
		)

		self.client.login(username="member", password="pw12345")
		response = self.client.post(reverse("profiles:rsvp_event", args=[self.cio.id, past_event.id]))

		self.assertEqual(response.status_code, 302)
		self.assertIn("rsvp=closed", response.url)
		self.assertFalse(past_event.attendees.filter(id=self.member.id).exists())

	def test_inbox_only_shows_users_from_shared_cio(self):
		Membership.objects.create(user=self.member, cio=self.cio, status="approved")

		isolated_owner = User.objects.create_user(username="isolated_owner", password="pw12345")
		isolated_owner.profile.role = "cio"
		isolated_owner.profile.save(update_fields=["role"])
		isolated_cio = CIO.objects.create(
			name="Isolated CIO",
			description="No overlap",
			created_by=isolated_owner,
			status="public",
		)
		Membership.objects.create(user=self.other, cio=isolated_cio, status="approved")

		self.client.login(username="owner", password="pw12345")
		response = self.client.get(reverse("profiles:inbox"))

		self.assertEqual(response.status_code, 200)
		available_usernames = {
			entry["user"].username for entry in response.context["new_chat_users"]
		}
		self.assertIn("member", available_usernames)
		self.assertNotIn("other", available_usernames)

	def test_cio_user_can_request_to_join_other_cio(self):
		other_owner = User.objects.create_user(username="owner2", password="pw12345")
		other_owner.profile.role = "cio"
		other_owner.profile.save(update_fields=["role"])
		target_cio = CIO.objects.create(
			name="Chess Club",
			description="Board games",
			created_by=other_owner,
			status="public",
		)

		self.client.login(username="owner", password="pw12345")
		response = self.client.post(reverse("profiles:request_join", args=[target_cio.id]))

		self.assertEqual(response.status_code, 302)
		self.assertTrue(
			Membership.objects.filter(user=self.owner, cio=target_cio, status="pending").exists()
		)
