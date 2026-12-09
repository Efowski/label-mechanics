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
    Order,
)

from .models import Transaction


class TransactionSafetyTest(APITestCase):

    @classmethod
    def setUpTestData(cls):
        cls.user = User.objects.create_user(
            username="transaction_safety_user",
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
            catalog_number="SAFE-001",
        )

        cls.order = Order.objects.create(
            label=cls.label_a,
            order_date=date(2026, 12, 1),
            currency="EUR",
            status="paid",
        )

        cls.manual = Transaction.objects.create(
            label=cls.label_a,
            transaction_type="expense",
            category="manufacturing",
            amount="200.00",
            currency="EUR",
            date=date(2026, 12, 1),
        )

        cls.automatic = Transaction.objects.create(
            label=cls.label_a,
            order=cls.order,
            transaction_type="income",
            category="sales",
            amount="45.00",
            currency="EUR",
            date=date(2026, 12, 1),
            description="Sale from order",
        )

        cls.foreign = Transaction.objects.create(
            label=cls.label_c,
            transaction_type="expense",
            category="other",
            amount="100.00",
            currency="EUR",
            date=date(2026, 12, 1),
        )

    def setUp(self):
        self.client.force_authenticate(user=self.user)

        self.list_url = reverse("transaction-list")

        self.manual_url = reverse(
            "transaction-detail",
            args=[self.manual.pk],
        )

        self.automatic_url = reverse(
            "transaction-detail",
            args=[self.automatic.pk],
        )

        self.foreign_url = reverse(
            "transaction-detail",
            args=[self.foreign.pk],
        )

    def payload(self, **overrides):
        data = {
            "label": self.label_a.pk,
            "transaction_type": "expense",
            "category": "promotion",
            "amount": "25.00",
            "currency": "EUR",
            "date": "2026-12-01",
            "description": "Manual transaction",
        }

        data.update(overrides)

        return data

    def assert_validation_error(self, response, field):
        self.assertEqual(
            response.status_code,
            status.HTTP_400_BAD_REQUEST,
            response.data,
        )

        self.assertIn(field, response.data)

    # MANUAL TRANSACTIONS

    def test_create_manual_expense(self):
        response = self.client.post(
            self.list_url,
            self.payload(),
            format="json",
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_201_CREATED,
            response.data,
        )

        self.assertFalse(response.data["is_order_sale"])

    def test_create_manual_sales_income(self):
        response = self.client.post(
            self.list_url,
            self.payload(
                transaction_type="income",
                category="sales",
            ),
            format="json",
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_201_CREATED,
            response.data,
        )

        self.assertFalse(response.data["is_order_sale"])

    def test_create_order_shipping_expense(self):
        response = self.client.post(
            self.list_url,
            self.payload(
                order=self.order.pk,
                category="shipping",
            ),
            format="json",
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_201_CREATED,
            response.data,
        )

        self.assertFalse(response.data["is_order_sale"])

    def test_update_manual_transaction(self):
        response = self.client.patch(
            self.manual_url,
            {
                "amount": "250.00",
                "description": "Updated expense",
            },
            format="json",
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_200_OK,
            response.data,
        )

        self.manual.refresh_from_db()

        self.assertEqual(
            self.manual.amount,
            Decimal("250.00"),
        )

        self.assertEqual(
            self.manual.description,
            "Updated expense",
        )

    def test_delete_manual_transaction(self):
        response = self.client.delete(self.manual_url)

        self.assertEqual(
            response.status_code,
            status.HTTP_204_NO_CONTENT,
        )

        self.assertFalse(
            Transaction.objects.filter(
                pk=self.manual.pk,
            ).exists()
        )

    # AMOUNT VALIDATION

    def test_cannot_create_zero_amount(self):
        response = self.client.post(
            self.list_url,
            self.payload(amount="0.00"),
            format="json",
        )

        self.assert_validation_error(response, "amount")

    def test_cannot_create_negative_amount(self):
        response = self.client.post(
            self.list_url,
            self.payload(amount="-25.00"),
            format="json",
        )

        self.assert_validation_error(response, "amount")

    def test_cannot_update_to_zero_amount(self):
        response = self.client.patch(
            self.manual_url,
            {"amount": "0.00"},
            format="json",
        )

        self.assert_validation_error(response, "amount")

        self.manual.refresh_from_db()

        self.assertEqual(
            self.manual.amount,
            Decimal("200.00"),
        )

    def test_cannot_update_to_negative_amount(self):
        response = self.client.patch(
            self.manual_url,
            {"amount": "-10.00"},
            format="json",
        )

        self.assert_validation_error(response, "amount")

        self.manual.refresh_from_db()

        self.assertEqual(
            self.manual.amount,
            Decimal("200.00"),
        )

    # CURRENCY VALIDATION

    def test_currency_normalization_on_create(self):
        response = self.client.post(
            self.list_url,
            self.payload(currency=" eur "),
            format="json",
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_201_CREATED,
            response.data,
        )

        self.assertEqual(
            response.data["currency"],
            "EUR",
        )

    def test_currency_normalization_on_update(self):
        response = self.client.patch(
            self.manual_url,
            {"currency": " pln "},
            format="json",
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_200_OK,
            response.data,
        )

        self.manual.refresh_from_db()

        self.assertEqual(
            self.manual.currency,
            "PLN",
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
                response = self.client.post(
                    self.list_url,
                    self.payload(currency=value),
                    format="json",
                )

                self.assert_validation_error(
                    response,
                    "currency",
                )

    # LABEL IMMUTABILITY

    def test_cannot_change_transaction_label(self):
        response = self.client.patch(
            self.manual_url,
            {"label": self.label_b.pk},
            format="json",
        )

        self.assert_validation_error(response, "label")

        self.manual.refresh_from_db()

        self.assertEqual(
            self.manual.label_id,
            self.label_a.pk,
        )

    # AUTOMATIC TRANSACTION PROTECTION

    def test_automatic_transaction_is_readable(self):
        response = self.client.get(self.automatic_url)

        self.assertEqual(
            response.status_code,
            status.HTTP_200_OK,
        )

        self.assertTrue(response.data["is_order_sale"])

    def test_manual_transaction_is_not_order_sale(self):
        response = self.client.get(self.manual_url)

        self.assertEqual(
            response.status_code,
            status.HTTP_200_OK,
        )

        self.assertFalse(response.data["is_order_sale"])

    def test_cannot_create_manual_order_sale(self):
        response = self.client.post(
            self.list_url,
            self.payload(
                order=self.order.pk,
                transaction_type="income",
                category="sales",
            ),
            format="json",
        )

        self.assert_validation_error(response, "order")

        self.assertEqual(
            Transaction.objects.filter(
                order=self.order,
                transaction_type="income",
                category="sales",
            ).count(),
            1,
        )

    def test_cannot_change_automatic_sale_amount(self):
        response = self.client.patch(
            self.automatic_url,
            {"amount": "100.00"},
            format="json",
        )

        self.assert_validation_error(response, "detail")

        self.automatic.refresh_from_db()

        self.assertEqual(
            self.automatic.amount,
            Decimal("45.00"),
        )

    def test_cannot_change_automatic_sale_currency(self):
        response = self.client.patch(
            self.automatic_url,
            {"currency": "USD"},
            format="json",
        )

        self.assert_validation_error(response, "detail")

        self.automatic.refresh_from_db()

        self.assertEqual(
            self.automatic.currency,
            "EUR",
        )

    def test_cannot_remove_order_from_automatic_sale(self):
        response = self.client.patch(
            self.automatic_url,
            {"order": None},
            format="json",
        )

        self.assert_validation_error(response, "detail")

        self.automatic.refresh_from_db()

        self.assertEqual(
            self.automatic.order_id,
            self.order.pk,
        )

    def test_cannot_change_automatic_sale_category(self):
        response = self.client.patch(
            self.automatic_url,
            {"category": "other"},
            format="json",
        )

        self.assert_validation_error(response, "detail")

        self.automatic.refresh_from_db()

        self.assertEqual(
            self.automatic.category,
            "sales",
        )

    def test_cannot_convert_manual_transaction_to_order_sale(self):
        response = self.client.patch(
            self.manual_url,
            {
                "order": self.order.pk,
                "transaction_type": "income",
                "category": "sales",
            },
            format="json",
        )

        self.assert_validation_error(response, "order")

        self.manual.refresh_from_db()

        self.assertIsNone(self.manual.order_id)

        self.assertEqual(
            self.manual.transaction_type,
            "expense",
        )

    def test_cannot_delete_automatic_sale(self):
        response = self.client.delete(self.automatic_url)

        self.assert_validation_error(response, "detail")

        self.assertTrue(
            Transaction.objects.filter(
                pk=self.automatic.pk,
            ).exists()
        )

    # INTEGRATION METADATA

    def test_integration_metadata_is_read_only_on_create(self):
        response = self.client.post(
            self.list_url,
            self.payload(
                source="shopify",
                external_id="fake-external-id",
                is_order_sale=True,
            ),
            format="json",
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_201_CREATED,
            response.data,
        )

        transaction = Transaction.objects.get(
            pk=response.data["id"],
        )

        self.assertEqual(transaction.source, "")
        self.assertIsNone(transaction.external_id)
        self.assertFalse(transaction.is_order_sale)

    def test_integration_metadata_is_read_only_on_update(self):
        self.manual.source = "shopify"
        self.manual.external_id = "original-id"

        self.manual.save(
            update_fields=["source", "external_id"],
        )

        response = self.client.patch(
            self.manual_url,
            {
                "source": "bandcamp",
                "external_id": "changed-id",
            },
            format="json",
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_200_OK,
            response.data,
        )

        self.manual.refresh_from_db()

        self.assertEqual(
            self.manual.source,
            "shopify",
        )

        self.assertEqual(
            self.manual.external_id,
            "original-id",
        )

    # TENANT ISOLATION

    def test_cannot_retrieve_foreign_transaction(self):
        response = self.client.get(self.foreign_url)

        self.assertEqual(
            response.status_code,
            status.HTTP_404_NOT_FOUND,
        )

    def test_cannot_update_foreign_transaction(self):
        response = self.client.patch(
            self.foreign_url,
            {"amount": "500.00"},
            format="json",
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_404_NOT_FOUND,
        )

        self.foreign.refresh_from_db()

        self.assertEqual(
            self.foreign.amount,
            Decimal("100.00"),
        )

    def test_cannot_delete_foreign_transaction(self):
        response = self.client.delete(self.foreign_url)

        self.assertEqual(
            response.status_code,
            status.HTTP_404_NOT_FOUND,
        )

        self.assertTrue(
            Transaction.objects.filter(
                pk=self.foreign.pk,
            ).exists()
        )