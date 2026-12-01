from datetime import date
from decimal import Decimal
from unittest.mock import patch

from django.urls import reverse
from rest_framework import status
from rest_framework.test import APITestCase

from apps.core.models import User, Label, Membership
from .models import Transaction, TransactionType


class FinancialTimelineTest(APITestCase):

    @classmethod
    def setUpTestData(cls):
        cls.user = User.objects.create_user(
            username="timeline_user",
            password="test123",
        )

        cls.label = Label.objects.create(
            name="Timeline Label",
        )

        cls.other_label = Label.objects.create(
            name="Other Label",
        )

        cls.empty_label = Label.objects.create(
            name="Empty Label",
        )

        Membership.objects.create(
            user=cls.user,
            label=cls.label,
        )

        Membership.objects.create(
            user=cls.user,
            label=cls.empty_label,
        )

        transactions = [
            (cls.label, "income", "100.00", "EUR", date(2026, 1, 10)),
            (cls.label, "income", "50.00", "EUR", date(2026, 1, 20)),
            (cls.label, "expense", "40.00", "EUR", date(2026, 1, 25)),
            (cls.label, "expense", "30.00", "EUR", date(2026, 3, 10)),
            (cls.label, "income", "500.00", "PLN", date(2026, 1, 15)),
            (cls.label, "expense", "100.00", "PLN", date(2026, 1, 20)),
            (cls.label, "income", "999.00", "EUR", date(2025, 12, 31)),
            (cls.label, "income", "888.00", "EUR", date(2026, 12, 2)),
            (cls.other_label, "income", "9999.00", "EUR", date(2026, 1, 10)),
        ]

        for label, transaction_type, amount, currency, transaction_date in transactions:
            Transaction.objects.create(
                label=label,
                transaction_type=transaction_type,
                amount=Decimal(amount),
                currency=currency,
                date=transaction_date,
            )

    def setUp(self):
        self.client.force_authenticate(user=self.user)
        self.url = reverse("financial-timeline")

    def get_timeline(self, **params):
        query = {
            "label": self.label.id,
            "date_from": "2026-01-01",
            "date_to": "2026-03-31",
        }

        query.update(params)

        return self.client.get(self.url, query)

    def test_monthly_aggregation(self):
        response = self.get_timeline()

        self.assertEqual(
            response.status_code,
            status.HTTP_200_OK,
        )

        january = response.data["currencies"]["EUR"][0]

        self.assertEqual(january["month"], "2026-01")
        self.assertEqual(january["income"], "150.00")
        self.assertEqual(january["expenses"], "40.00")
        self.assertEqual(january["balance"], "110.00")

    def test_months_without_transactions_are_zero(self):
        response = self.get_timeline()

        self.assertEqual(
            response.status_code,
            status.HTTP_200_OK,
        )

        february = response.data["currencies"]["EUR"][1]

        self.assertEqual(february["month"], "2026-02")
        self.assertEqual(february["income"], "0.00")
        self.assertEqual(february["expenses"], "0.00")
        self.assertEqual(february["balance"], "0.00")

    def test_negative_monthly_balance(self):
        response = self.get_timeline()

        self.assertEqual(
            response.status_code,
            status.HTTP_200_OK,
        )

        march = response.data["currencies"]["EUR"][2]

        self.assertEqual(march["income"], "0.00")
        self.assertEqual(march["expenses"], "30.00")
        self.assertEqual(march["balance"], "-30.00")

    def test_currencies_are_separated(self):
        response = self.get_timeline()

        self.assertEqual(
            response.status_code,
            status.HTTP_200_OK,
        )

        currencies = response.data["currencies"]

        self.assertCountEqual(
            currencies.keys(),
            ["EUR", "PLN"],
        )

        self.assertEqual(
            currencies["EUR"][0]["income"],
            "150.00",
        )

        self.assertEqual(
            currencies["PLN"][0]["income"],
            "500.00",
        )

        self.assertEqual(
            currencies["PLN"][0]["balance"],
            "400.00",
        )

    def test_custom_date_range(self):
        response = self.get_timeline(
            date_from="2026-01-15",
            date_to="2026-01-31",
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_200_OK,
        )

        months = response.data["currencies"]["EUR"]

        self.assertEqual(len(months), 1)
        self.assertEqual(months[0]["income"], "50.00")
        self.assertEqual(months[0]["expenses"], "40.00")
        self.assertEqual(months[0]["balance"], "10.00")

    @patch(
        "apps.economics.views.timezone.localdate",
        return_value=date(2026, 12, 1),
    )
    def test_default_twelve_month_range(self, mock_localdate):
        response = self.client.get(
            self.url,
            {"label": self.label.id},
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_200_OK,
        )

        self.assertEqual(
            response.data["date_from"],
            "2026-01-01",
        )

        self.assertEqual(
            response.data["date_to"],
            "2026-12-01",
        )

        months = response.data["currencies"]["EUR"]

        self.assertEqual(len(months), 12)
        self.assertEqual(months[0]["month"], "2026-01")
        self.assertEqual(months[-1]["month"], "2026-12")
        self.assertEqual(months[-1]["income"], "0.00")

    def test_transactions_from_other_labels_are_excluded(self):
        response = self.get_timeline()

        self.assertEqual(
            response.status_code,
            status.HTTP_200_OK,
        )

        self.assertEqual(
            response.data["currencies"]["EUR"][0]["income"],
            "150.00",
        )

    def test_inaccessible_label_returns_403(self):
        response = self.get_timeline(
            label=self.other_label.id,
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_403_FORBIDDEN,
        )

    def test_missing_label_returns_400(self):
        response = self.client.get(self.url)

        self.assertEqual(
            response.status_code,
            status.HTTP_400_BAD_REQUEST,
        )

    def test_invalid_label_returns_400(self):
        response = self.get_timeline(label="abc")

        self.assertEqual(
            response.status_code,
            status.HTTP_400_BAD_REQUEST,
        )

    def test_invalid_date_returns_400(self):
        response = self.get_timeline(
            date_from="invalid-date",
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_400_BAD_REQUEST,
        )

    def test_reversed_date_range_returns_400(self):
        response = self.get_timeline(
            date_from="2026-03-01",
            date_to="2026-01-01",
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_400_BAD_REQUEST,
        )

    def test_range_over_sixty_months_returns_400(self):
        response = self.get_timeline(
            date_from="2020-01-01",
            date_to="2026-12-31",
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_400_BAD_REQUEST,
        )

    def test_empty_label_returns_empty_currencies(self):
        response = self.get_timeline(
            label=self.empty_label.id,
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_200_OK,
        )

        self.assertEqual(
            response.data["currencies"],
            {},
        )

    def test_unauthenticated_user_cannot_access_timeline(self):
        self.client.force_authenticate(user=None)

        response = self.get_timeline()

        self.assertEqual(
            response.status_code,
            status.HTTP_403_FORBIDDEN,
        )