from datetime import date
from decimal import Decimal

from django.urls import reverse
from rest_framework import status
from rest_framework.test import APITestCase

from apps.core.models import (
    User,
    Label,
    Membership,
    Release,
    ReleaseFormat,
    Order,
    OrderItem,
)

from .models import Transaction


class FinancialReportsTest(APITestCase):

    @classmethod
    def setUpTestData(cls):
        cls.user = User.objects.create_user(
            username="financial_reports_user",
            password="test123",
        )

        cls.label = Label.objects.create(
            name="Financial Reports Label",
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
            title="Financial Test Album",
            artist="Test Artist",
            catalog_number="FIN-001",
        )

        cls.foreign_release = Release.objects.create(
            label=cls.foreign_label,
            title="Foreign Album",
            artist="Foreign Artist",
            catalog_number="FIN-002",
        )

        cls.release_format = ReleaseFormat.objects.create(
            release=cls.release,
            format_type="cd",
            catalog_number="FIN-001-CD",
            quantity_produced=100,
            stock_quantity=80,
            price=Decimal("15.00"),
            cost=Decimal("200.00"),
            cost_currency="EUR",
        )

        cls.order = Order.objects.create(
            label=cls.label,
            order_date=date(2026, 12, 1),
            status="paid",
            currency="EUR",
        )

        OrderItem.objects.create(
            order=cls.order,
            release_format=cls.release_format,
            quantity=20,
            unit_price=Decimal("15.00"),
        )

        # Automatic order revenue: 300 EUR.

        Transaction.objects.create(
            label=cls.label,
            release=cls.release,
            order=cls.order,
            transaction_type="income",
            category="sales",
            amount=Decimal("300.00"),
            currency="EUR",
            date=date(2026, 12, 1),
        )

        # Manufacturing cost already recorded in ReleaseFormat.

        Transaction.objects.create(
            label=cls.label,
            release=cls.release,
            transaction_type="expense",
            category="manufacturing",
            amount=Decimal("200.00"),
            currency="EUR",
            date=date(2026, 12, 1),
        )

        # Additional promotion expense.

        Transaction.objects.create(
            label=cls.label,
            release=cls.release,
            transaction_type="expense",
            category="promotion",
            amount=Decimal("50.00"),
            currency="EUR",
            date=date(2026, 12, 1),
        )

        # Additional income associated with an order.

        Transaction.objects.create(
            label=cls.label,
            release=cls.release,
            order=cls.order,
            transaction_type="income",
            category="other",
            amount=Decimal("25.00"),
            currency="EUR",
            date=date(2026, 12, 1),
        )

        # Manual sales outside the order system.

        Transaction.objects.create(
            label=cls.label,
            release=cls.release,
            transaction_type="income",
            category="sales",
            amount=Decimal("75.00"),
            currency="EUR",
            date=date(2026, 12, 1),
        )

        # Separate currency.

        Transaction.objects.create(
            label=cls.label,
            release=cls.release,
            transaction_type="income",
            category="sales",
            amount=Decimal("100.00"),
            currency="USD",
            date=date(2026, 12, 1),
        )

        # Transaction belonging to another label.

        Transaction.objects.create(
            label=cls.foreign_label,
            release=cls.foreign_release,
            transaction_type="income",
            category="sales",
            amount=Decimal("999.00"),
            currency="EUR",
            date=date(2026, 12, 1),
        )

    def setUp(self):
        self.client.force_authenticate(user=self.user)

        self.financial_url = reverse("financial-summary")

        self.release_url = reverse(
            "release-economics-summary",
            kwargs={"release_id": self.release.pk},
        )

    def get_release_report(self):
        response = self.client.get(self.release_url)

        self.assertEqual(
            response.status_code,
            status.HTTP_200_OK,
            response.data,
        )

        return response.data

    def get_financial_report(self):
        response = self.client.get(
            self.financial_url,
            {"label": self.label.pk},
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_200_OK,
            response.data,
        )

        return response.data

    # FINANCIAL SUMMARY

    def test_financial_summary_invalid_label_ids(self):
        invalid_values = [
            "",
            "abc",
            "0",
            "-1",
            "1.5",
            "9223372036854775808",
            "１２",
        ]

        for value in invalid_values:
            with self.subTest(value=value):
                response = self.client.get(
                    self.financial_url,
                    {"label": value},
                )

                self.assertEqual(
                    response.status_code,
                    status.HTTP_400_BAD_REQUEST,
                    response.data,
                )

                self.assertIn("label", response.data)

    def test_financial_summary_requires_label(self):
        response = self.client.get(self.financial_url)

        self.assertEqual(
            response.status_code,
            status.HTTP_400_BAD_REQUEST,
        )

        self.assertIn("label", response.data)

    def test_financial_summary_foreign_label_forbidden(self):
        response = self.client.get(
            self.financial_url,
            {"label": self.foreign_label.pk},
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_403_FORBIDDEN,
        )

    def test_financial_summary_separates_currencies(self):
        data = self.get_financial_report()

        self.assertEqual(
            data["currencies"],
            {
                "EUR": {
                    "income": "400.00",
                    "expenses": "250.00",
                    "balance": "150.00",
                },
                "USD": {
                    "income": "100.00",
                    "expenses": "0.00",
                    "balance": "100.00",
                },
            },
        )

    # RELEASE REVENUE

    def test_release_sales_calculated_from_order_items(self):
        data = self.get_release_report()

        self.assertEqual(
            data["sales"]["EUR"],
            "300.00",
        )

    def test_automatic_order_sales_not_counted_twice(self):
        data = self.get_release_report()

        self.assertEqual(
            data["profitability"]["EUR"]["revenue"],
            "400.00",
        )

    def test_additional_order_income_is_included(self):
        data = self.get_release_report()

        self.assertEqual(
            data["other_income"]["EUR"],
            "100.00",
        )

    def test_manual_sales_income_is_included(self):
        data = self.get_release_report()

        self.assertEqual(
            data["other_income"]["USD"],
            "100.00",
        )

    def test_unpaid_and_cancelled_orders_excluded(self):
        for order_status in ("draft", "pending", "cancelled"):
            order = Order.objects.create(
                label=self.label,
                order_date=date(2026, 12, 1),
                status=order_status,
                currency="EUR",
            )

            OrderItem.objects.create(
                order=order,
                release_format=self.release_format,
                quantity=10,
                unit_price=Decimal("15.00"),
            )

        data = self.get_release_report()

        self.assertEqual(
            data["sales"]["EUR"],
            "300.00",
        )

    # PRODUCTION COSTS

    def test_production_costs_calculated_from_formats(self):
        data = self.get_release_report()

        self.assertEqual(
            data["production_costs"]["EUR"],
            "200.00",
        )

    def test_manufacturing_cost_not_counted_twice(self):
        data = self.get_release_report()

        self.assertEqual(
            data["additional_expenses"]["EUR"],
            "50.00",
        )

        self.assertEqual(
            data["profitability"]["EUR"]["total_costs"],
            "250.00",
        )

    def test_production_unit_cost(self):
        data = self.get_release_report()

        format_data = next(
            item
            for item in data["formats"]
            if item["format_id"] == self.release_format.pk
        )

        self.assertEqual(
            format_data["unit_cost"],
            "2.00",
        )

    # PROFITABILITY

    def test_release_profitability(self):
        data = self.get_release_report()

        self.assertEqual(
            data["profitability"]["EUR"],
            {
                "revenue": "400.00",
                "total_costs": "250.00",
                "profit": "150.00",
                "roi": "60.00",
            },
        )

    def test_release_profitability_separates_currencies(self):
        data = self.get_release_report()

        self.assertEqual(
            set(data["profitability"]),
            {"EUR", "USD"},
        )

        self.assertEqual(
            data["profitability"]["USD"],
            {
                "revenue": "100.00",
                "total_costs": "0.00",
                "profit": "100.00",
                "roi": None,
            },
        )

    def test_release_negative_profitability(self):
        Transaction.objects.create(
            label=self.label,
            release=self.release,
            transaction_type="expense",
            category="promotion",
            amount=Decimal("250.00"),
            currency="EUR",
            date=date(2026, 12, 1),
        )

        data = self.get_release_report()

        self.assertEqual(
            data["profitability"]["EUR"],
            {
                "revenue": "400.00",
                "total_costs": "500.00",
                "profit": "-100.00",
                "roi": "-20.00",
            },
        )

    def test_foreign_release_report_not_accessible(self):
        url = reverse(
            "release-economics-summary",
            kwargs={
                "release_id": self.foreign_release.pk,
            },
        )

        response = self.client.get(url)

        self.assertEqual(
            response.status_code,
            status.HTTP_404_NOT_FOUND,
        )