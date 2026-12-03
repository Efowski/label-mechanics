from datetime import date
from decimal import Decimal

from django.urls import reverse
from rest_framework import status
from rest_framework.test import APITestCase

from apps.economics.models import SalesChannel

from .models import (
    User,
    Label,
    Membership,
    Release,
    ReleaseFormat,
    Order,
    OrderItem,
    Contact,
)


class OrderValidationTest(APITestCase):

    @classmethod
    def setUpTestData(cls):
        cls.user = User.objects.create_user(
            username="order_validation_user",
            password="test123",
        )

        cls.label_a = Label.objects.create(name="Label A")
        cls.label_b = Label.objects.create(name="Label B")

        for label in (cls.label_a, cls.label_b):
            Membership.objects.create(
                user=cls.user,
                label=label,
            )

        cls.channel_a = SalesChannel.objects.create(
            label=cls.label_a,
            name="direct",
        )

        cls.channel_b = SalesChannel.objects.create(
            label=cls.label_b,
            name="direct",
        )

        cls.contact_b = Contact.objects.create(
            label=cls.label_b,
            name="Contact B",
        )

        cls.release = Release.objects.create(
            label=cls.label_a,
            title="Test Album",
            artist="Test Artist",
            catalog_number="TEST-001",
        )

        cls.release_format = ReleaseFormat.objects.create(
            release=cls.release,
            format_type="cd",
            catalog_number="TEST-001-CD",
            quantity_produced=100,
            stock_quantity=100,
            price="15.00",
        )

        cls.order = Order.objects.create(
            label=cls.label_a,
            order_date=date(2026, 12, 1),
            currency="EUR",
        )

        cls.second_order = Order.objects.create(
            label=cls.label_a,
            order_date=date(2026, 12, 1),
            currency="EUR",
        )

        cls.item = OrderItem.objects.create(
            order=cls.order,
            release_format=cls.release_format,
            quantity=1,
            unit_price="15.00",
        )

    def setUp(self):
        self.client.force_authenticate(user=self.user)

        self.order_url = reverse(
            "orders-detail",
            args=[self.order.pk],
        )

        self.item_url = reverse(
            "order-item-detail",
            args=[self.item.pk],
        )

        self.items_url = reverse("order-item-list")

    def assert_validation_error(self, response, field):
        self.assertEqual(
            response.status_code,
            status.HTTP_400_BAD_REQUEST,
            response.data,
        )

        self.assertIn(field, response.data)

    # ORDER VALIDATION

    def test_order_label_cannot_be_changed(self):
        response = self.client.patch(
            self.order_url,
            {"label": self.label_b.pk},
            format="json",
        )

        self.assert_validation_error(response, "label")

        self.order.refresh_from_db()

        self.assertEqual(
            self.order.label_id,
            self.label_a.pk,
        )

    def test_order_accepts_own_sales_channel(self):
        response = self.client.patch(
            self.order_url,
            {"sales_channel": self.channel_a.pk},
            format="json",
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_200_OK,
        )

        self.order.refresh_from_db()

        self.assertEqual(
            self.order.sales_channel_id,
            self.channel_a.pk,
        )

    def test_order_rejects_foreign_sales_channel(self):
        response = self.client.patch(
            self.order_url,
            {"sales_channel": self.channel_b.pk},
            format="json",
        )

        self.assert_validation_error(
            response,
            "sales_channel",
        )

        self.order.refresh_from_db()
        self.assertIsNone(self.order.sales_channel_id)

    def test_order_rejects_foreign_contact(self):
        response = self.client.patch(
            self.order_url,
            {"contact": self.contact_b.pk},
            format="json",
        )

        self.assert_validation_error(response, "contact")

    def test_order_currency_is_normalized(self):
        response = self.client.patch(
            self.order_url,
            {"currency": "usd"},
            format="json",
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_200_OK,
        )

        self.order.refresh_from_db()
        self.assertEqual(self.order.currency, "USD")

    def test_order_rejects_invalid_currency(self):
        for currency in ("EU", "EURO", "123", "ĘUR", ""):
            with self.subTest(currency=currency):
                response = self.client.patch(
                    self.order_url,
                    {"currency": currency},
                    format="json",
                )

                self.assert_validation_error(
                    response,
                    "currency",
                )

        self.order.refresh_from_db()
        self.assertEqual(self.order.currency, "EUR")

    # ORDER ITEM VALIDATION

    def test_item_cannot_be_moved_to_another_order(self):
        response = self.client.patch(
            self.item_url,
            {"order": self.second_order.pk},
            format="json",
        )

        self.assert_validation_error(response, "order")

        self.item.refresh_from_db()

        self.assertEqual(
            self.item.order_id,
            self.order.pk,
        )

    def test_item_rejects_zero_quantity(self):
        response = self.client.patch(
            self.item_url,
            {"quantity": 0},
            format="json",
        )

        self.assert_validation_error(
            response,
            "quantity",
        )

        self.item.refresh_from_db()
        self.assertEqual(self.item.quantity, 1)

    def test_item_rejects_negative_quantity(self):
        response = self.client.patch(
            self.item_url,
            {"quantity": -5},
            format="json",
        )

        self.assert_validation_error(
            response,
            "quantity",
        )

    def test_item_accepts_positive_quantity(self):
        response = self.client.patch(
            self.item_url,
            {"quantity": 3},
            format="json",
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_200_OK,
        )

        self.item.refresh_from_db()
        self.assertEqual(self.item.quantity, 3)

    def test_item_rejects_negative_price(self):
        response = self.client.patch(
            self.item_url,
            {"unit_price": "-10.00"},
            format="json",
        )

        self.assert_validation_error(
            response,
            "unit_price",
        )

        self.item.refresh_from_db()

        self.assertEqual(
            self.item.unit_price,
            Decimal("15.00"),
        )

    def test_item_accepts_zero_price(self):
        response = self.client.patch(
            self.item_url,
            {"unit_price": "0.00"},
            format="json",
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_200_OK,
        )

        self.item.refresh_from_db()

        self.assertEqual(
            self.item.unit_price,
            Decimal("0.00"),
        )

    def test_item_uses_catalogue_price(self):
        response = self.client.post(
            self.items_url,
            {
                "order": self.order.pk,
                "release_format": self.release_format.pk,
                "quantity": 2,
            },
            format="json",
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_201_CREATED,
            response.data,
        )

        item = OrderItem.objects.get(
            pk=response.data["id"],
        )

        self.assertEqual(
            item.unit_price,
            Decimal("15.00"),
        )

    def test_item_without_format_requires_price(self):
        response = self.client.post(
            self.items_url,
            {
                "order": self.order.pk,
                "quantity": 1,
                "product_name": "External product",
            },
            format="json",
        )

        self.assert_validation_error(
            response,
            "unit_price",
        )

    def test_item_without_format_accepts_explicit_price(self):
        response = self.client.post(
            self.items_url,
            {
                "order": self.order.pk,
                "quantity": 1,
                "product_name": "External product",
                "unit_price": "12.00",
            },
            format="json",
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_201_CREATED,
            response.data,
        )

        item = OrderItem.objects.get(
            pk=response.data["id"],
        )

        self.assertIsNone(item.release_format_id)

        self.assertEqual(
            item.unit_price,
            Decimal("12.00"),
        )