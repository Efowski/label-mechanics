from datetime import date

from django.urls import reverse
from rest_framework import status
from rest_framework.test import APITestCase

from apps.core.models import User, Label, Membership, Release
from .models import Campaign


class CampaignLabelFilteringTest(APITestCase):

    @classmethod
    def setUpTestData(cls):
        cls.user = User.objects.create_user(
            username="campaign_filter_user",
            password="test123",
        )

        cls.label_a = Label.objects.create(name="Label A")
        cls.label_b = Label.objects.create(name="Label B")
        cls.label_c = Label.objects.create(name="Label C")

        Membership.objects.create(
            user=cls.user,
            label=cls.label_a,
        )

        Membership.objects.create(
            user=cls.user,
            label=cls.label_b,
        )

        cls.release_a = Release.objects.create(
            label=cls.label_a,
            title="Release A",
            artist="Artist A",
            catalog_number="A001",
        )

        cls.release_b = Release.objects.create(
            label=cls.label_b,
            title="Release B",
            artist="Artist B",
            catalog_number="B001",
        )

        cls.release_c = Release.objects.create(
            label=cls.label_c,
            title="Release C",
            artist="Artist C",
            catalog_number="C001",
        )

        cls.campaign_a = Campaign.objects.create(
            release=cls.release_a,
            name="Campaign A",
            campaign_type=Campaign.CampaignType.SOCIAL,
            start_date=date(2026, 11, 1),
        )

        cls.campaign_b = Campaign.objects.create(
            release=cls.release_b,
            name="Campaign B",
            campaign_type=Campaign.CampaignType.PAID_ADS,
            start_date=date(2026, 11, 1),
        )

        cls.campaign_c = Campaign.objects.create(
            release=cls.release_c,
            name="Campaign C",
            campaign_type=Campaign.CampaignType.OUTREACH,
            start_date=date(2026, 11, 1),
        )

    def setUp(self):
        self.client.force_authenticate(user=self.user)

    def assert_response_ids(self, response, expected_ids):
        self.assertEqual(
            response.status_code,
            status.HTTP_200_OK,
        )

        self.assertCountEqual(
            [item["id"] for item in response.data],
            expected_ids,
        )

    def test_campaigns_without_label_filter(self):
        response = self.client.get(
            reverse("campaigns-list"),
        )

        self.assert_response_ids(
            response,
            [self.campaign_a.id, self.campaign_b.id],
        )

    def test_campaigns_filtered_by_label_a(self):
        response = self.client.get(
            reverse("campaigns-list"),
            {"label": self.label_a.id},
        )

        self.assert_response_ids(
            response,
            [self.campaign_a.id],
        )

    def test_campaigns_filtered_by_label_b(self):
        response = self.client.get(
            reverse("campaigns-list"),
            {"label": self.label_b.id},
        )

        self.assert_response_ids(
            response,
            [self.campaign_b.id],
        )

    def test_campaigns_from_inaccessible_label(self):
        response = self.client.get(
            reverse("campaigns-list"),
            {"label": self.label_c.id},
        )

        self.assert_response_ids(response, [])

    def test_campaigns_from_nonexistent_label(self):
        response = self.client.get(
            reverse("campaigns-list"),
            {"label": 999999},
        )

        self.assert_response_ids(response, [])

    def test_campaigns_invalid_label_parameter(self):
        response = self.client.get(
            reverse("campaigns-list"),
            {"label": "abc"},
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_400_BAD_REQUEST,
        )