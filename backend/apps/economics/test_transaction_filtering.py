from datetime import date

from django.urls import reverse
from rest_framework import status
from rest_framework.test import APITestCase

from apps.core.models import (
    User,
    Label,
    Membership,
    Release,
    Order,
)

from apps.campaigns.models import Campaign

from .models import Transaction


class TransactionFilteringTest(APITestCase):

    @classmethod
    def setUpTestData(cls):
        cls.user = User.objects.create_user(
            username="transaction_filter_user",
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

        cls.release = Release.objects.create(
            label=cls.label_a,
            title="Test Album",
            artist="Test Artist",
            catalog_number="TEST-001",
        )

        cls.campaign = Campaign.objects.create(
            release=cls.release,
            name="Test Campaign",
            campaign_type="social",
            start_date=date(2026, 1, 1),
        )

        cls.order = Order.objects.create(
            label=cls.label_a,
            order_date=date(2026, 2, 15),
            currency="EUR",
        )

        cls.transaction_a = Transaction.objects.create(
            label=cls.label_a,
            release=cls.release,
            transaction_type="expense",
            category="manufacturing",
            amount="200.00",
            currency="EUR",
            date=date(2026, 1, 10),
        )

        cls.transaction_b = Transaction.objects.create(
            label=cls.label_a,
            release=cls.release,
            campaign=cls.campaign,
            transaction_type="expense",
            category="promotion",
            amount="50.00",
            currency="PLN",
            date=date(2026, 2, 1),
        )

        cls.transaction_c = Transaction.objects.create(
            label=cls.label_a,
            order=cls.order,
            transaction_type="income",
            category="sales",
            amount="150.00",
            currency="EUR",
            date=date(2026, 2, 15),
        )

        cls.transaction_d = Transaction.objects.create(
            label=cls.label_b,
            transaction_type="income",
            category="sales",
            amount="300.00",
            currency="USD",
            date=date(2026, 3, 1),
        )

        cls.foreign_transaction = Transaction.objects.create(
            label=cls.label_c,
            transaction_type="income",
            category="sales",
            amount="500.00",
            currency="EUR",
            date=date(2026, 3, 10),
        )

    def setUp(self):
        self.client.force_authenticate(user=self.user)
        self.url = reverse("transaction-list")

    def assert_transactions(self, params, expected):
        response = self.client.get(self.url, params)

        self.assertEqual(
            response.status_code,
            status.HTTP_200_OK,
            response.data,
        )

        self.assertCountEqual(
            [item["id"] for item in response.data],
            [item.pk for item in expected],
        )

    def assert_invalid_filter(self, params, field):
        response = self.client.get(self.url, params)

        self.assertEqual(
            response.status_code,
            status.HTTP_400_BAD_REQUEST,
            response.data,
        )

        self.assertIn(field, response.data)

    # TENANT ISOLATION

    def test_list_only_accessible_transactions(self):
        self.assert_transactions(
            {},
            [
                self.transaction_a,
                self.transaction_b,
                self.transaction_c,
                self.transaction_d,
            ],
        )

    def test_filter_by_label(self):
        self.assert_transactions(
            {"label": self.label_a.pk},
            [
                self.transaction_a,
                self.transaction_b,
                self.transaction_c,
            ],
        )

    def test_filter_inaccessible_label(self):
        self.assert_transactions(
            {"label": self.label_c.pk},
            [],
        )

    def test_filter_nonexistent_label(self):
        self.assert_transactions(
            {"label": 999999},
            [],
        )

    # RELATED OBJECT FILTERS

    def test_filter_by_release(self):
        self.assert_transactions(
            {"release": self.release.pk},
            [
                self.transaction_a,
                self.transaction_b,
            ],
        )

    def test_filter_by_campaign(self):
        self.assert_transactions(
            {"campaign": self.campaign.pk},
            [self.transaction_b],
        )

    def test_filter_by_order(self):
        self.assert_transactions(
            {"order": self.order.pk},
            [self.transaction_c],
        )

    def test_conflicting_label_and_release_filters(self):
        self.assert_transactions(
            {
                "label": self.label_b.pk,
                "release": self.release.pk,
            },
            [],
        )

    # TRANSACTION TYPE AND CATEGORY

    def test_filter_by_income(self):
        self.assert_transactions(
            {"transaction_type": "income"},
            [
                self.transaction_c,
                self.transaction_d,
            ],
        )

    def test_filter_by_expense(self):
        self.assert_transactions(
            {"transaction_type": "expense"},
            [
                self.transaction_a,
                self.transaction_b,
            ],
        )

    def test_filter_by_category(self):
        self.assert_transactions(
            {"category": "promotion"},
            [self.transaction_b],
        )

    # CURRENCY

    def test_filter_by_currency(self):
        self.assert_transactions(
            {"currency": "EUR"},
            [
                self.transaction_a,
                self.transaction_c,
            ],
        )

    def test_currency_filter_normalization(self):
        self.assert_transactions(
            {"currency": " eur "},
            [
                self.transaction_a,
                self.transaction_c,
            ],
        )

    def test_currency_without_transactions(self):
        self.assert_transactions(
            {"currency": "GBP"},
            [],
        )

    # DATE RANGE

    def test_filter_by_date_from(self):
        self.assert_transactions(
            {"date_from": "2026-02-01"},
            [
                self.transaction_b,
                self.transaction_c,
                self.transaction_d,
            ],
        )

    def test_filter_by_date_to(self):
        self.assert_transactions(
            {"date_to": "2026-02-01"},
            [
                self.transaction_a,
                self.transaction_b,
            ],
        )

    def test_filter_by_date_range(self):
        self.assert_transactions(
            {
                "date_from": "2026-02-01",
                "date_to": "2026-02-15",
            },
            [
                self.transaction_b,
                self.transaction_c,
            ],
        )

    def test_filter_by_single_day(self):
        self.assert_transactions(
            {
                "date_from": "2026-02-01",
                "date_to": "2026-02-01",
            },
            [self.transaction_b],
        )

    # COMBINED FILTERS

    def test_combined_filters(self):
        self.assert_transactions(
            {
                "label": self.label_a.pk,
                "release": self.release.pk,
                "transaction_type": "expense",
                "category": "promotion",
                "currency": "PLN",
                "date_from": "2026-01-01",
                "date_to": "2026-02-28",
            },
            [self.transaction_b],
        )

    # VALIDATION

    def test_invalid_id_filters(self):
        fields = [
            "label",
            "release",
            "campaign",
            "order",
        ]

        invalid_values = [
            "abc",
            "-1",
            "0",
            "",
            "1.5",
            "9223372036854775808",
            "１２",
        ]

        for field in fields:
            for value in invalid_values:
                with self.subTest(field=field, value=value):
                    self.assert_invalid_filter(
                        {field: value},
                        field,
                    )

    def test_invalid_transaction_type(self):
        self.assert_invalid_filter(
            {"transaction_type": "invalid"},
            "transaction_type",
        )

    def test_invalid_category(self):
        self.assert_invalid_filter(
            {"category": "invalid"},
            "category",
        )

    def test_invalid_currency(self):
        invalid_values = [
            "",
            "EU",
            "EURO",
            "123",
            "E1R",
            "€",
            "ＥＵＲ",
        ]

        for value in invalid_values:
            with self.subTest(value=value):
                self.assert_invalid_filter(
                    {"currency": value},
                    "currency",
                )

    def test_invalid_date_from(self):
        self.assert_invalid_filter(
            {"date_from": "invalid"},
            "date_from",
        )

    def test_invalid_date_to(self):
        self.assert_invalid_filter(
            {"date_to": "2026-02-30"},
            "date_to",
        )

    def test_invalid_date_range(self):
        self.assert_invalid_filter(
            {
                "date_from": "2026-03-01",
                "date_to": "2026-01-01",
            },
            "date",
        )

    # ORDERING

    def test_transactions_ordered_by_date_descending(self):
        response = self.client.get(self.url)

        self.assertEqual(
            response.status_code,
            status.HTTP_200_OK,
        )

        self.assertEqual(
            [item["id"] for item in response.data],
            [
                self.transaction_d.pk,
                self.transaction_c.pk,
                self.transaction_b.pk,
                self.transaction_a.pk,
            ],
        )

    def test_same_date_ordered_by_id_descending(self):
        newest = Transaction.objects.create(
            label=self.label_a,
            transaction_type="expense",
            category="other",
            amount="10.00",
            currency="EUR",
            date=date(2026, 3, 1),
        )

        response = self.client.get(self.url)

        self.assertEqual(
            response.status_code,
            status.HTTP_200_OK,
        )

        self.assertEqual(
            [item["id"] for item in response.data][:2],
            [
                newest.pk,
                self.transaction_d.pk,
            ],
        )