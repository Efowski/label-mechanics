
from datetime import date

from rest_framework import status
from rest_framework.test import APITestCase

from apps.core.models import (
    User,
    Label,
    Membership,
    Release,
)

from .models import (
    Campaign,
    CampaignMetric,
    Coverage,
)


class CampaignFilteringTest(APITestCase):

    @classmethod
    def setUpTestData(cls):
        cls.user = User.objects.create_user(
            username="campaign_filter_user",
            password="test123",
        )

        cls.label_a = Label.objects.create(name="Label A")
        cls.label_b = Label.objects.create(name="Label B")
        cls.label_c = Label.objects.create(name="Label C")

        for label in (cls.label_a, cls.label_b):
            Membership.objects.create(
                user=cls.user,
                label=label,
            )

        cls.release_a = Release.objects.create(
            label=cls.label_a,
            title="Album A",
            artist="Artist A",
            catalog_number="FILTER-001",
        )

        cls.release_b = Release.objects.create(
            label=cls.label_b,
            title="Album B",
            artist="Artist B",
            catalog_number="FILTER-002",
        )

        cls.release_c = Release.objects.create(
            label=cls.label_c,
            title="Album C",
            artist="Artist C",
            catalog_number="FILTER-003",
        )

        cls.campaign_a = Campaign.objects.create(
            release=cls.release_a,
            name="Social Campaign",
            campaign_type="social",
            start_date=date(2026, 1, 1),
        )

        cls.campaign_b = Campaign.objects.create(
            release=cls.release_a,
            name="Outreach Campaign",
            campaign_type="outreach",
            start_date=date(2026, 2, 1),
        )

        cls.campaign_c = Campaign.objects.create(
            release=cls.release_b,
            name="Paid Campaign",
            campaign_type="paid_ads",
            start_date=date(2026, 3, 1),
        )

        cls.foreign_campaign = Campaign.objects.create(
            release=cls.release_c,
            name="Private Campaign",
            campaign_type="social",
            start_date=date(2026, 4, 1),
        )

        cls.metric_a = CampaignMetric.objects.create(
            campaign=cls.campaign_a,
            metric_type="views",
            value="1000.00",
        )

        cls.metric_b = CampaignMetric.objects.create(
            campaign=cls.campaign_a,
            metric_type="clicks",
            value="50.00",
        )

        cls.metric_c = CampaignMetric.objects.create(
            campaign=cls.campaign_b,
            metric_type="promos_sent",
            value="100.00",
        )

        cls.metric_d = CampaignMetric.objects.create(
            campaign=cls.campaign_c,
            metric_type="views",
            value="5000.00",
        )

        cls.foreign_metric = CampaignMetric.objects.create(
            campaign=cls.foreign_campaign,
            metric_type="views",
            value="9999.00",
        )

        cls.coverage_a = Coverage.objects.create(
            campaign=cls.campaign_a,
            coverage_type="online_review",
            publication="Music Magazine A",
            url="https://example.com/review-a",
        )

        cls.coverage_b = Coverage.objects.create(
            campaign=cls.campaign_b,
            coverage_type="interview",
            publication="Music Magazine B",
            url="https://example.com/interview-b",
        )

        cls.coverage_c = Coverage.objects.create(
            campaign=cls.campaign_b,
            coverage_type="online_review",
            publication="Music Magazine C",
            url="https://example.com/review-c",
        )

        cls.coverage_d = Coverage.objects.create(
            campaign=cls.campaign_c,
            coverage_type="feature",
            publication="Music Magazine D",
            url="https://example.com/feature-d",
        )

        cls.foreign_coverage = Coverage.objects.create(
            campaign=cls.foreign_campaign,
            coverage_type="online_review",
            publication="Private Magazine",
            url="https://example.com/private",
        )

    def setUp(self):
        self.client.force_authenticate(user=self.user)

        self.campaigns_url = "/api/campaigns/"
        self.metrics_url = "/api/campaign-metrics/"
        self.coverage_url = "/api/coverage/"

    def assert_results(self, url, params, expected):
        response = self.client.get(url, params)

        self.assertEqual(
            response.status_code,
            status.HTTP_200_OK,
            response.data,
        )

        self.assertCountEqual(
            [item["id"] for item in response.data],
            [item.pk for item in expected],
        )

    def assert_invalid_filter(self, url, params, field):
        response = self.client.get(url, params)

        self.assertEqual(
            response.status_code,
            status.HTTP_400_BAD_REQUEST,
            response.data,
        )

        self.assertIn(field, response.data)

    # CAMPAIGNS

    def test_campaigns_only_accessible_labels(self):
        self.assert_results(
            self.campaigns_url,
            {},
            [
                self.campaign_a,
                self.campaign_b,
                self.campaign_c,
            ],
        )

    def test_campaigns_filter_by_label(self):
        self.assert_results(
            self.campaigns_url,
            {"label": self.label_a.pk},
            [self.campaign_a, self.campaign_b],
        )

    def test_campaigns_filter_by_release(self):
        self.assert_results(
            self.campaigns_url,
            {"release": self.release_b.pk},
            [self.campaign_c],
        )

    def test_campaigns_filter_by_type(self):
        self.assert_results(
            self.campaigns_url,
            {"campaign_type": "social"},
            [self.campaign_a],
        )

    def test_campaigns_filter_by_foreign_label(self):
        self.assert_results(
            self.campaigns_url,
            {"label": self.label_c.pk},
            [],
        )

    def test_campaigns_filter_by_foreign_release(self):
        self.assert_results(
            self.campaigns_url,
            {"release": self.release_c.pk},
            [],
        )

    def test_campaigns_combined_filters(self):
        self.assert_results(
            self.campaigns_url,
            {
                "label": self.label_a.pk,
                "release": self.release_a.pk,
                "campaign_type": "outreach",
            },
            [self.campaign_b],
        )

    def test_campaigns_conflicting_filters(self):
        self.assert_results(
            self.campaigns_url,
            {
                "label": self.label_b.pk,
                "release": self.release_a.pk,
            },
            [],
        )

    def test_campaigns_invalid_type(self):
        self.assert_invalid_filter(
            self.campaigns_url,
            {"campaign_type": "invalid"},
            "campaign_type",
        )

    def test_campaigns_ordering(self):
        response = self.client.get(self.campaigns_url)

        self.assertEqual(
            response.status_code,
            status.HTTP_200_OK,
        )

        self.assertEqual(
            [item["id"] for item in response.data],
            [
                self.campaign_c.pk,
                self.campaign_b.pk,
                self.campaign_a.pk,
            ],
        )

    # CAMPAIGN METRICS

    def test_metrics_only_accessible_labels(self):
        self.assert_results(
            self.metrics_url,
            {},
            [
                self.metric_a,
                self.metric_b,
                self.metric_c,
                self.metric_d,
            ],
        )

    def test_metrics_filter_by_label(self):
        self.assert_results(
            self.metrics_url,
            {"label": self.label_a.pk},
            [
                self.metric_a,
                self.metric_b,
                self.metric_c,
            ],
        )

    def test_metrics_filter_by_campaign(self):
        self.assert_results(
            self.metrics_url,
            {"campaign": self.campaign_a.pk},
            [self.metric_a, self.metric_b],
        )

    def test_metrics_filter_by_type(self):
        self.assert_results(
            self.metrics_url,
            {"metric_type": "views"},
            [self.metric_a, self.metric_d],
        )

    def test_metrics_filter_by_foreign_label(self):
        self.assert_results(
            self.metrics_url,
            {"label": self.label_c.pk},
            [],
        )

    def test_metrics_filter_by_foreign_campaign(self):
        self.assert_results(
            self.metrics_url,
            {"campaign": self.foreign_campaign.pk},
            [],
        )

    def test_metrics_combined_filters(self):
        self.assert_results(
            self.metrics_url,
            {
                "label": self.label_a.pk,
                "campaign": self.campaign_a.pk,
                "metric_type": "clicks",
            },
            [self.metric_b],
        )

    def test_metrics_conflicting_filters(self):
        self.assert_results(
            self.metrics_url,
            {
                "label": self.label_b.pk,
                "campaign": self.campaign_a.pk,
            },
            [],
        )

    def test_metrics_invalid_type(self):
        self.assert_invalid_filter(
            self.metrics_url,
            {"metric_type": "invalid"},
            "metric_type",
        )

    def test_metrics_ordering(self):
        response = self.client.get(self.metrics_url)

        self.assertEqual(
            response.status_code,
            status.HTTP_200_OK,
        )

        self.assertEqual(
            [item["id"] for item in response.data],
            [
                self.metric_b.pk,
                self.metric_c.pk,
                self.metric_a.pk,
                self.metric_d.pk,
            ],
        )

    # COVERAGE

    def test_coverage_only_accessible_labels(self):
        self.assert_results(
            self.coverage_url,
            {},
            [
                self.coverage_a,
                self.coverage_b,
                self.coverage_c,
                self.coverage_d,
            ],
        )

    def test_coverage_filter_by_label(self):
        self.assert_results(
            self.coverage_url,
            {"label": self.label_a.pk},
            [
                self.coverage_a,
                self.coverage_b,
                self.coverage_c,
            ],
        )

    def test_coverage_filter_by_campaign(self):
        self.assert_results(
            self.coverage_url,
            {"campaign": self.campaign_b.pk},
            [self.coverage_b, self.coverage_c],
        )

    def test_coverage_filter_by_type(self):
        self.assert_results(
            self.coverage_url,
            {"coverage_type": "online_review"},
            [self.coverage_a, self.coverage_c],
        )

    def test_coverage_filter_by_foreign_label(self):
        self.assert_results(
            self.coverage_url,
            {"label": self.label_c.pk},
            [],
        )

    def test_coverage_filter_by_foreign_campaign(self):
        self.assert_results(
            self.coverage_url,
            {"campaign": self.foreign_campaign.pk},
            [],
        )

    def test_coverage_combined_filters(self):
        self.assert_results(
            self.coverage_url,
            {
                "label": self.label_a.pk,
                "campaign": self.campaign_b.pk,
                "coverage_type": "interview",
            },
            [self.coverage_b],
        )

    def test_coverage_conflicting_filters(self):
        self.assert_results(
            self.coverage_url,
            {
                "label": self.label_b.pk,
                "campaign": self.campaign_b.pk,
            },
            [],
        )

    def test_coverage_invalid_type(self):
        self.assert_invalid_filter(
            self.coverage_url,
            {"coverage_type": "invalid"},
            "coverage_type",
        )

    def test_coverage_ordering(self):
        response = self.client.get(self.coverage_url)

        self.assertEqual(
            response.status_code,
            status.HTTP_200_OK,
        )

        self.assertEqual(
            [item["id"] for item in response.data],
            [
                self.coverage_d.pk,
                self.coverage_c.pk,
                self.coverage_b.pk,
                self.coverage_a.pk,
            ],
        )

    # SHARED FILTER VALIDATION

    def test_invalid_id_filters(self):
        endpoints = [
            (self.campaigns_url, ["label", "release"]),
            (self.metrics_url, ["label", "campaign"]),
            (self.coverage_url, ["label", "campaign"]),
        ]

        invalid_values = [
            "",
            "abc",
            "0",
            "-1",
            "1.5",
            "9223372036854775808",
            "１２",
        ]

        for url, fields in endpoints:
            for field in fields:
                for value in invalid_values:
                    with self.subTest(
                        url=url,
                        field=field,
                        value=value,
                    ):
                        self.assert_invalid_filter(
                            url,
                            {field: value},
                            field,
                        )

    def test_nonexistent_id_filters(self):
        endpoints = [
            (self.campaigns_url, ["label", "release"]),
            (self.metrics_url, ["label", "campaign"]),
            (self.coverage_url, ["label", "campaign"]),
        ]

        for url, fields in endpoints:
            for field in fields:
                with self.subTest(url=url, field=field):
                    self.assert_results(
                        url,
                        {field: 999999},
                        [],
                    )
