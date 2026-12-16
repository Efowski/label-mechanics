
from datetime import date
from decimal import Decimal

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


class CampaignReportsTest(APITestCase):

    @classmethod
    def setUpTestData(cls):
        cls.user = User.objects.create_user(
            username="campaign_reports_user",
            password="test123",
        )

        cls.label = Label.objects.create(
            name="Reports Label",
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
            title="Reports Album",
            artist="Test Artist",
            catalog_number="REPORT-001",
        )

        cls.foreign_release = Release.objects.create(
            label=cls.foreign_label,
            title="Foreign Album",
            artist="Foreign Artist",
            catalog_number="REPORT-002",
        )

        cls.social = Campaign.objects.create(
            release=cls.release,
            name="Social Campaign",
            campaign_type="social",
            start_date=date(2026, 1, 1),
        )

        cls.paid = Campaign.objects.create(
            release=cls.release,
            name="Paid Campaign",
            campaign_type="paid_ads",
            start_date=date(2026, 1, 1),
        )

        cls.outreach = Campaign.objects.create(
            release=cls.release,
            name="Outreach Campaign",
            campaign_type="outreach",
            start_date=date(2026, 1, 1),
        )

        cls.other = Campaign.objects.create(
            release=cls.release,
            name="Other Campaign",
            campaign_type="other",
            start_date=date(2026, 1, 1),
        )

        cls.foreign_campaign = Campaign.objects.create(
            release=cls.foreign_release,
            name="Foreign Campaign",
            campaign_type="social",
            start_date=date(2026, 1, 1),
        )

    def setUp(self):
        self.client.force_authenticate(user=self.user)

    # HELPERS

    def add_metric(self, campaign, metric_type, value):
        return CampaignMetric.objects.create(
            campaign=campaign,
            metric_type=metric_type,
            value=Decimal(str(value)),
        )

    def add_transaction(
        self,
        campaign,
        amount,
        currency="EUR",
        transaction_type="expense",
    ):
        return Transaction.objects.create(
            label=campaign.release.label,
            release=campaign.release,
            campaign=campaign,
            transaction_type=transaction_type,
            category="promotion",
            amount=Decimal(str(amount)),
            currency=currency,
            date=date(2026, 1, 10),
        )

    def add_coverage(self, campaign, publication):
        return Coverage.objects.create(
            campaign=campaign,
            coverage_type="print_review",
            publication=publication,
            url="",
        )

    def get_report(self, campaign):
        response = self.client.get(
            f"/api/campaigns/{campaign.pk}/"
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_200_OK,
            response.data,
        )

        return response.json()

    def assert_decimal(self, actual, expected):
        self.assertEqual(
            Decimal(str(actual)),
            Decimal(str(expected)),
        )

    # CAMPAIGN COSTS

    def test_campaign_without_expenses(self):
        report = self.get_report(self.social)

        self.assertEqual(report["total_cost"], {})

    def test_campaign_cost_single_currency(self):
        self.add_transaction(self.social, "100.00")
        self.add_transaction(self.social, "50.00")

        report = self.get_report(self.social)

        self.assert_decimal(
            report["total_cost"]["EUR"],
            "150.00",
        )

    def test_campaign_cost_multiple_currencies(self):
        self.add_transaction(self.social, "100.00", "EUR")
        self.add_transaction(self.social, "50.00", "EUR")
        self.add_transaction(self.social, "200.00", "USD")
        self.add_transaction(self.social, "300.00", "PLN")

        report = self.get_report(self.social)
        costs = report["total_cost"]

        self.assertEqual(
            set(costs),
            {"EUR", "USD", "PLN"},
        )

        self.assert_decimal(costs["EUR"], "150.00")
        self.assert_decimal(costs["USD"], "200.00")
        self.assert_decimal(costs["PLN"], "300.00")

    def test_campaign_cost_excludes_income(self):
        self.add_transaction(self.social, "100.00")

        self.add_transaction(
            self.social,
            "500.00",
            transaction_type="income",
        )

        report = self.get_report(self.social)

        self.assert_decimal(
            report["total_cost"]["EUR"],
            "100.00",
        )

    def test_campaign_cost_excludes_other_campaigns(self):
        self.add_transaction(self.social, "100.00")
        self.add_transaction(self.paid, "900.00")

        report = self.get_report(self.social)

        self.assert_decimal(
            report["total_cost"]["EUR"],
            "100.00",
        )

    def test_campaign_cost_excludes_unassigned_expenses(self):
        self.add_transaction(self.social, "100.00")

        Transaction.objects.create(
            label=self.label,
            release=self.release,
            transaction_type="expense",
            category="promotion",
            amount="500.00",
            currency="EUR",
            date=date(2026, 1, 10),
        )

        report = self.get_report(self.social)

        self.assert_decimal(
            report["total_cost"]["EUR"],
            "100.00",
        )

    def test_campaign_cost_normalizes_currency(self):
        self.add_transaction(self.social, "100.00", "EUR")
        self.add_transaction(self.social, "50.00", "eur")

        report = self.get_report(self.social)

        self.assertEqual(
            set(report["total_cost"]),
            {"EUR"},
        )

        self.assert_decimal(
            report["total_cost"]["EUR"],
            "150.00",
        )

    # SOCIAL AND PAID ADVERTISING

    def test_social_campaign_results(self):
        self.add_metric(self.social, "views", 10000)
        self.add_metric(self.social, "reach", 8000)
        self.add_metric(self.social, "clicks", 250)

        self.add_coverage(self.social, "Magazine A")

        report = self.get_report(self.social)
        summary = report["results_summary"]

        self.assert_decimal(summary["views"], 10000)
        self.assert_decimal(summary["reach"], 8000)
        self.assert_decimal(summary["link_clicks"], 250)

        self.assert_decimal(
            summary["clicks_per_100_views"],
            "2.50",
        )

        self.assertEqual(summary["coverage_count"], 1)

    def test_paid_campaign_results(self):
        self.add_metric(self.paid, "views", 25000)
        self.add_metric(self.paid, "reach", 18000)
        self.add_metric(self.paid, "clicks", 750)

        self.add_transaction(self.paid, "150.00")

        report = self.get_report(self.paid)
        summary = report["results_summary"]

        self.assert_decimal(
            summary["clicks_per_100_views"],
            "3.00",
        )

        self.assert_decimal(
            summary["cpc"]["EUR"],
            "0.20",
        )

        self.assert_decimal(
            summary["cpm"]["EUR"],
            "6.00",
        )

    def test_paid_campaign_multiple_currency_results(self):
        self.add_metric(self.paid, "views", 10000)
        self.add_metric(self.paid, "clicks", 200)

        self.add_transaction(self.paid, "100.00", "EUR")
        self.add_transaction(self.paid, "300.00", "USD")

        report = self.get_report(self.paid)
        summary = report["results_summary"]

        self.assert_decimal(
            summary["cpc"]["EUR"],
            "0.50",
        )

        self.assert_decimal(
            summary["cpc"]["USD"],
            "1.50",
        )

        self.assert_decimal(
            summary["cpm"]["EUR"],
            "10.00",
        )

        self.assert_decimal(
            summary["cpm"]["USD"],
            "30.00",
        )

    def test_social_campaign_without_metrics(self):
        self.add_transaction(self.social, "100.00")

        report = self.get_report(self.social)
        summary = report["results_summary"]

        self.assertIsNone(summary["views"])
        self.assertIsNone(summary["reach"])
        self.assertIsNone(summary["link_clicks"])
        self.assertIsNone(summary["clicks_per_100_views"])
        self.assertIsNone(summary["cpc"]["EUR"])
        self.assertIsNone(summary["cpm"]["EUR"])

    def test_social_campaign_zero_views(self):
        self.add_metric(self.social, "views", 0)
        self.add_metric(self.social, "clicks", 0)

        self.add_transaction(self.social, "100.00")

        report = self.get_report(self.social)
        summary = report["results_summary"]

        self.assertIsNone(summary["clicks_per_100_views"])
        self.assertIsNone(summary["cpc"]["EUR"])
        self.assertIsNone(summary["cpm"]["EUR"])

    def test_social_campaign_zero_clicks(self):
        self.add_metric(self.social, "views", 10000)
        self.add_metric(self.social, "clicks", 0)

        self.add_transaction(self.social, "100.00")

        report = self.get_report(self.social)
        summary = report["results_summary"]

        self.assert_decimal(
            summary["clicks_per_100_views"],
            "0.00",
        )

        self.assertIsNone(summary["cpc"]["EUR"])

        self.assert_decimal(
            summary["cpm"]["EUR"],
            "10.00",
        )

    def test_social_campaign_without_costs(self):
        self.add_metric(self.social, "views", 1000)
        self.add_metric(self.social, "clicks", 50)

        report = self.get_report(self.social)
        summary = report["results_summary"]

        self.assertEqual(summary["cpc"], {})
        self.assertEqual(summary["cpm"], {})

        self.assert_decimal(
            summary["clicks_per_100_views"],
            "5.00",
        )

    # PROMO OUTREACH

    def test_outreach_campaign_results(self):
        self.add_metric(self.outreach, "promos_sent", 100)
        self.add_metric(self.outreach, "responses", 25)

        for index in range(12):
            self.add_coverage(
                self.outreach,
                f"Magazine {index}",
            )

        self.add_transaction(self.outreach, "150.00")

        report = self.get_report(self.outreach)
        summary = report["results_summary"]

        self.assert_decimal(summary["promos_sent"], 100)
        self.assert_decimal(summary["responses"], 25)
        self.assertEqual(summary["coverage_count"], 12)

        self.assert_decimal(
            summary["response_rate"],
            "25.00",
        )

        self.assert_decimal(
            summary["coverage_rate"],
            "12.00",
        )

        self.assert_decimal(
            summary["cost_per_coverage"]["EUR"],
            "12.50",
        )

        self.assert_decimal(
            summary["cost_per_response"]["EUR"],
            "6.00",
        )

    def test_outreach_multiple_currency_costs(self):
        self.add_metric(self.outreach, "promos_sent", 100)
        self.add_metric(self.outreach, "responses", 10)

        for index in range(5):
            self.add_coverage(
                self.outreach,
                f"Magazine {index}",
            )

        self.add_transaction(self.outreach, "100.00", "EUR")
        self.add_transaction(self.outreach, "250.00", "USD")

        report = self.get_report(self.outreach)
        summary = report["results_summary"]

        self.assert_decimal(
            summary["cost_per_coverage"]["EUR"],
            "20.00",
        )

        self.assert_decimal(
            summary["cost_per_coverage"]["USD"],
            "50.00",
        )

        self.assert_decimal(
            summary["cost_per_response"]["EUR"],
            "10.00",
        )

        self.assert_decimal(
            summary["cost_per_response"]["USD"],
            "25.00",
        )

    def test_outreach_without_metrics(self):
        self.add_transaction(self.outreach, "100.00")

        report = self.get_report(self.outreach)
        summary = report["results_summary"]

        self.assertIsNone(summary["promos_sent"])
        self.assertIsNone(summary["responses"])
        self.assertIsNone(summary["response_rate"])
        self.assertIsNone(summary["coverage_rate"])

        self.assertIsNone(
            summary["cost_per_coverage"]["EUR"]
        )

        self.assertIsNone(
            summary["cost_per_response"]["EUR"]
        )

    def test_outreach_zero_promos_sent(self):
        self.add_metric(self.outreach, "promos_sent", 0)
        self.add_metric(self.outreach, "responses", 0)

        report = self.get_report(self.outreach)
        summary = report["results_summary"]

        self.assertIsNone(summary["response_rate"])
        self.assertIsNone(summary["coverage_rate"])

    def test_outreach_zero_responses_and_coverage(self):
        self.add_metric(self.outreach, "promos_sent", 100)
        self.add_metric(self.outreach, "responses", 0)

        self.add_transaction(self.outreach, "100.00")

        report = self.get_report(self.outreach)
        summary = report["results_summary"]

        self.assert_decimal(
            summary["response_rate"],
            "0.00",
        )

        self.assert_decimal(
            summary["coverage_rate"],
            "0.00",
        )

        self.assertIsNone(
            summary["cost_per_coverage"]["EUR"]
        )

        self.assertIsNone(
            summary["cost_per_response"]["EUR"]
        )

    def test_outreach_excludes_other_campaign_coverage(self):
        self.add_metric(self.outreach, "promos_sent", 100)

        self.add_coverage(self.outreach, "Magazine A")
        self.add_coverage(self.social, "Magazine B")
        self.add_coverage(self.paid, "Magazine C")

        report = self.get_report(self.outreach)
        summary = report["results_summary"]

        self.assertEqual(summary["coverage_count"], 1)

        self.assert_decimal(
            summary["coverage_rate"],
            "1.00",
        )

    # OTHER AND PERMISSIONS

    def test_other_campaign_results(self):
        self.add_coverage(self.other, "Magazine A")
        self.add_transaction(self.other, "50.00")

        report = self.get_report(self.other)

        self.assertEqual(
            report["results_summary"],
            {"coverage_count": 1},
        )

        self.assert_decimal(
            report["total_cost"]["EUR"],
            "50.00",
        )

    def test_foreign_campaign_report_is_not_accessible(self):
        response = self.client.get(
            f"/api/campaigns/{self.foreign_campaign.pk}/"
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_404_NOT_FOUND,
        )
