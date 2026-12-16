
from datetime import date

from django.db import IntegrityError, transaction
from rest_framework import status
from rest_framework.test import APITestCase

from apps.core.models import (
    User,
    Label,
    Membership,
    Release,
)
from apps.economics.models import Transaction

from .models import Campaign, CampaignMetric, Coverage


class CampaignValidationTest(APITestCase):

    @classmethod
    def setUpTestData(cls):
        cls.user = User.objects.create_user(
            username="campaign_validation_user",
            password="test123",
        )

        cls.label = Label.objects.create(
            name="Test Label",
        )

        cls.foreign_label = Label.objects.create(
            name="Foreign Label",
        )

        Membership.objects.create(
            user=cls.user,
            label=cls.label,
        )

        cls.release = Release.objects.create(
            label=cls.label,
            title="Test Album",
            artist="Test Artist",
            catalog_number="VAL-001",
        )

        cls.second_release = Release.objects.create(
            label=cls.label,
            title="Second Album",
            artist="Test Artist",
            catalog_number="VAL-002",
        )

        cls.foreign_release = Release.objects.create(
            label=cls.foreign_label,
            title="Foreign Album",
            artist="Foreign Artist",
            catalog_number="VAL-003",
        )

        cls.campaign = Campaign.objects.create(
            release=cls.release,
            name="Test Campaign",
            campaign_type="social",
            start_date=date(2026, 1, 1),
            end_date=date(2026, 1, 31),
        )

        cls.second_campaign = Campaign.objects.create(
            release=cls.second_release,
            name="Second Campaign",
            campaign_type="outreach",
            start_date=date(2026, 1, 1),
        )

        cls.foreign_campaign = Campaign.objects.create(
            release=cls.foreign_release,
            name="Foreign Campaign",
            campaign_type="social",
            start_date=date(2026, 1, 1),
        )

        cls.metric = CampaignMetric.objects.create(
            campaign=cls.campaign,
            metric_type="views",
            value="1000.00",
        )

        cls.coverage = Coverage.objects.create(
            campaign=cls.campaign,
            coverage_type="online_review",
            publication="Test Magazine",
            url="https://example.com/review",
        )

    def setUp(self):
        self.client.force_authenticate(user=self.user)

        self.campaigns_url = "/api/campaigns/"
        self.metrics_url = "/api/campaign-metrics/"
        self.coverage_url = "/api/coverage/"

        self.campaign_url = (
            f"{self.campaigns_url}{self.campaign.pk}/"
        )

        self.metric_url = (
            f"{self.metrics_url}{self.metric.pk}/"
        )

        self.coverage_detail_url = (
            f"{self.coverage_url}{self.coverage.pk}/"
        )

    def assert_bad_request(self, response, field):
        self.assertEqual(
            response.status_code,
            status.HTTP_400_BAD_REQUEST,
            response.data,
        )

        self.assertIn(field, response.data)

    # CAMPAIGNS

    def test_create_valid_campaign(self):
        response = self.client.post(
            self.campaigns_url,
            {
                "release": self.release.pk,
                "name": "New Campaign",
                "campaign_type": "social",
                "start_date": "2026-02-01",
                "end_date": "2026-02-28",
            },
            format="json",
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_201_CREATED,
            response.data,
        )

    def test_create_campaign_without_end_date(self):
        response = self.client.post(
            self.campaigns_url,
            {
                "release": self.release.pk,
                "name": "Ongoing Campaign",
                "start_date": "2026-02-01",
            },
            format="json",
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_201_CREATED,
            response.data,
        )

    def test_create_campaign_invalid_dates(self):
        response = self.client.post(
            self.campaigns_url,
            {
                "release": self.release.pk,
                "name": "Invalid Campaign",
                "start_date": "2026-02-01",
                "end_date": "2026-01-01",
            },
            format="json",
        )

        self.assert_bad_request(response, "end_date")

    def test_create_campaign_for_foreign_release(self):
        response = self.client.post(
            self.campaigns_url,
            {
                "release": self.foreign_release.pk,
                "name": "Invalid Campaign",
                "start_date": "2026-02-01",
            },
            format="json",
        )

        self.assert_bad_request(response, "release")

    def test_cannot_change_campaign_release(self):
        response = self.client.patch(
            self.campaign_url,
            {"release": self.second_release.pk},
            format="json",
        )

        self.assert_bad_request(response, "release")

        self.campaign.refresh_from_db()

        self.assertEqual(
            self.campaign.release_id,
            self.release.pk,
        )

    def test_patch_campaign_invalid_start_date(self):
        response = self.client.patch(
            self.campaign_url,
            {"start_date": "2026-02-01"},
            format="json",
        )

        self.assert_bad_request(response, "end_date")

    def test_patch_campaign_invalid_end_date(self):
        response = self.client.patch(
            self.campaign_url,
            {"end_date": "2025-12-31"},
            format="json",
        )

        self.assert_bad_request(response, "end_date")

    def test_campaign_can_clear_end_date(self):
        response = self.client.patch(
            self.campaign_url,
            {"end_date": None},
            format="json",
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_200_OK,
            response.data,
        )

        self.campaign.refresh_from_db()
        self.assertIsNone(self.campaign.end_date)

    def test_campaign_can_update_name(self):
        response = self.client.patch(
            self.campaign_url,
            {"name": "Updated Campaign"},
            format="json",
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_200_OK,
            response.data,
        )

        self.campaign.refresh_from_db()

        self.assertEqual(
            self.campaign.name,
            "Updated Campaign",
        )

    def test_cannot_delete_campaign_with_transactions(self):
        expense = Transaction.objects.create(
            label=self.label,
            release=self.release,
            campaign=self.campaign,
            transaction_type="expense",
            category="promotion",
            amount="100.00",
            currency="EUR",
            date=date(2026, 1, 10),
        )

        response = self.client.delete(self.campaign_url)

        self.assert_bad_request(response, "detail")

        self.assertTrue(
            Campaign.objects.filter(
                pk=self.campaign.pk
            ).exists()
        )

        expense.refresh_from_db()

        self.assertEqual(
            expense.campaign_id,
            self.campaign.pk,
        )

    def test_delete_campaign_without_transactions(self):
        response = self.client.delete(self.campaign_url)

        self.assertEqual(
            response.status_code,
            status.HTTP_204_NO_CONTENT,
        )

        self.assertFalse(
            Campaign.objects.filter(
                pk=self.campaign.pk
            ).exists()
        )

        self.assertFalse(
            CampaignMetric.objects.filter(
                pk=self.metric.pk
            ).exists()
        )

        self.assertFalse(
            Coverage.objects.filter(
                pk=self.coverage.pk
            ).exists()
        )

    # CAMPAIGN METRICS

    def test_create_valid_metric(self):
        response = self.client.post(
            self.metrics_url,
            {
                "campaign": self.campaign.pk,
                "metric_type": "clicks",
                "value": "50.00",
            },
            format="json",
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_201_CREATED,
            response.data,
        )

    def test_create_zero_metric(self):
        response = self.client.post(
            self.metrics_url,
            {
                "campaign": self.campaign.pk,
                "metric_type": "clicks",
                "value": "0.00",
            },
            format="json",
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_201_CREATED,
            response.data,
        )

    def test_create_negative_metric(self):
        response = self.client.post(
            self.metrics_url,
            {
                "campaign": self.campaign.pk,
                "metric_type": "clicks",
                "value": "-1.00",
            },
            format="json",
        )

        self.assert_bad_request(response, "value")

    def test_create_duplicate_metric(self):
        response = self.client.post(
            self.metrics_url,
            {
                "campaign": self.campaign.pk,
                "metric_type": "views",
                "value": "2000.00",
            },
            format="json",
        )

        self.assert_bad_request(response, "non_field_errors")

    def test_same_metric_type_in_different_campaign(self):
        response = self.client.post(
            self.metrics_url,
            {
                "campaign": self.second_campaign.pk,
                "metric_type": "views",
                "value": "2000.00",
            },
            format="json",
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_201_CREATED,
            response.data,
        )

    def test_update_metric_value(self):
        response = self.client.patch(
            self.metric_url,
            {"value": "2500.00"},
            format="json",
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_200_OK,
            response.data,
        )

        self.metric.refresh_from_db()
        self.assertEqual(self.metric.value, 2500)

    def test_update_metric_to_negative_value(self):
        response = self.client.patch(
            self.metric_url,
            {"value": "-100.00"},
            format="json",
        )

        self.assert_bad_request(response, "value")

        self.metric.refresh_from_db()
        self.assertEqual(self.metric.value, 1000)

    def test_cannot_change_metric_campaign(self):
        response = self.client.patch(
            self.metric_url,
            {"campaign": self.second_campaign.pk},
            format="json",
        )

        self.assert_bad_request(response, "campaign")

    def test_cannot_change_metric_to_existing_type(self):
        CampaignMetric.objects.create(
            campaign=self.campaign,
            metric_type="clicks",
            value="50.00",
        )

        response = self.client.patch(
            self.metric_url,
            {"metric_type": "clicks"},
            format="json",
        )

        self.assert_bad_request(response, "non_field_errors")

    def test_create_metric_for_foreign_campaign(self):
        response = self.client.post(
            self.metrics_url,
            {
                "campaign": self.foreign_campaign.pk,
                "metric_type": "views",
                "value": "1000.00",
            },
            format="json",
        )

        self.assert_bad_request(response, "campaign")

    def test_database_rejects_duplicate_metric(self):
        with self.assertRaises(IntegrityError):
            with transaction.atomic():
                CampaignMetric.objects.create(
                    campaign=self.campaign,
                    metric_type="views",
                    value="500.00",
                )

    def test_database_rejects_negative_metric(self):
        with self.assertRaises(IntegrityError):
            with transaction.atomic():
                CampaignMetric.objects.create(
                    campaign=self.campaign,
                    metric_type="clicks",
                    value="-1.00",
                )

    # COVERAGE

    def test_create_online_review_with_url(self):
        response = self.client.post(
            self.coverage_url,
            {
                "campaign": self.campaign.pk,
                "coverage_type": "online_review",
                "publication": "Online Magazine",
                "url": "https://example.com/new-review",
            },
            format="json",
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_201_CREATED,
            response.data,
        )

    def test_online_review_requires_url(self):
        response = self.client.post(
            self.coverage_url,
            {
                "campaign": self.campaign.pk,
                "coverage_type": "online_review",
                "publication": "Online Magazine",
            },
            format="json",
        )

        self.assert_bad_request(response, "url")

    def test_print_review_without_url(self):
        response = self.client.post(
            self.coverage_url,
            {
                "campaign": self.campaign.pk,
                "coverage_type": "print_review",
                "publication": "Printed Zine",
            },
            format="json",
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_201_CREATED,
            response.data,
        )

        self.assertEqual(response.data["url"], "")

    def test_interview_without_url(self):
        response = self.client.post(
            self.coverage_url,
            {
                "campaign": self.campaign.pk,
                "coverage_type": "interview",
                "publication": "Printed Magazine",
            },
            format="json",
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_201_CREATED,
            response.data,
        )

    def test_cannot_remove_online_review_url(self):
        response = self.client.patch(
            self.coverage_detail_url,
            {"url": ""},
            format="json",
        )

        self.assert_bad_request(response, "url")

    def test_cannot_convert_print_review_without_url(self):
        coverage = Coverage.objects.create(
            campaign=self.campaign,
            coverage_type="print_review",
            publication="Printed Zine",
            url="",
        )

        response = self.client.patch(
            f"{self.coverage_url}{coverage.pk}/",
            {"coverage_type": "online_review"},
            format="json",
        )

        self.assert_bad_request(response, "url")

    def test_cannot_change_coverage_campaign(self):
        response = self.client.patch(
            self.coverage_detail_url,
            {"campaign": self.second_campaign.pk},
            format="json",
        )

        self.assert_bad_request(response, "campaign")

    def test_create_coverage_for_foreign_campaign(self):
        response = self.client.post(
            self.coverage_url,
            {
                "campaign": self.foreign_campaign.pk,
                "coverage_type": "print_review",
                "publication": "Foreign Magazine",
            },
            format="json",
        )

        self.assert_bad_request(response, "campaign")

    def test_coverage_rejects_invalid_url(self):
        response = self.client.post(
            self.coverage_url,
            {
                "campaign": self.campaign.pk,
                "coverage_type": "online_review",
                "publication": "Online Magazine",
                "url": "invalid-url",
            },
            format="json",
        )

        self.assert_bad_request(response, "url")

    def test_update_coverage_publication(self):
        response = self.client.patch(
            self.coverage_detail_url,
            {"publication": "Updated Magazine"},
            format="json",
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_200_OK,
            response.data,
        )

        self.coverage.refresh_from_db()

        self.assertEqual(
            self.coverage.publication,
            "Updated Magazine",
        )
