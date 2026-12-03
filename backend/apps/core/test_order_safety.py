from datetime import date
from decimal import Decimal

from django.urls import reverse
from rest_framework import status
from rest_framework.test import APITestCase

from apps.economics.models import Transaction

from .models import (
    User,
    Label,
    Membership,
    Release,
    ReleaseFormat,
    Order,
    OrderItem,
    OrderStatus,
)


class OrderSafetyTest(APITestCase):

    @classmethod
    def setUpTestData(cls):
        cls.user = User.objects.create_user(
            username="order_safety_user",
            password="test123",
        )

        cls.label = Label.objects.create(
            name="Safety Test Label",
        )

        Membership.objects.create(
            user=cls.user,
            label=cls.label,
        )

        cls.release = Release.objects.create(
            label=cls.label,
            title="Test Album",
            artist="Test Artist",
            catalog_number="SAFE-001",
        )

        cls.release_format = ReleaseFormat.objects.create(
            release=cls.release,
            format_type="cd",
            catalog_number="SAFE-001-CD",
            quantity_produced=100,
            stock_quantity=100,
            price="15.00",
        )

        cls.order = Order.objects.create(
            label=cls.label,
            order_date=date(2026, 12, 1),
            currency="EUR",
            status=OrderStatus.PENDING,
        )

        cls.item = OrderItem.objects.create(
            order=cls.order,
            release_format=cls.release_format,
            quantity=2,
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

    def set_order_status(self, order_status):
        self.order.status = order_status
        self.order.save(update_fields=["status"])

    def create_transaction(
        self,
        transaction_type,
        category,
        amount,
    ):
        return Transaction.objects.create(
            label=self.label,
            order=self.order,
            transaction_type=transaction_type,
            category=category,
            amount=amount,
            currency="EUR",
            date=date(2026, 12, 1),
        )

    def assert_stock(self, expected):
        self.release_format.refresh_from_db()

        self.assertEqual(
            self.release_format.stock_quantity,
            expected,
        )

    def sales_transactions(self):
        return Transaction.objects.filter(
            order=self.order,
            transaction_type="income",
            category="sales",
        )

    # ORDER DELETION

    def test_delete_draft_order(self):
        self.set_order_status(OrderStatus.DRAFT)

        response = self.client.delete(self.order_url)

        self.assertEqual(
            response.status_code,
            status.HTTP_204_NO_CONTENT,
        )

        self.assertFalse(
            Order.objects.filter(pk=self.order.pk).exists()
        )

        self.assertFalse(
            OrderItem.objects.filter(pk=self.item.pk).exists()
        )

        self.assert_stock(100)

    def test_delete_pending_order(self):
        response = self.client.delete(self.order_url)

        self.assertEqual(
            response.status_code,
            status.HTTP_204_NO_CONTENT,
        )

        self.assertFalse(
            Order.objects.filter(pk=self.order.pk).exists()
        )

        self.assert_stock(100)

    def test_delete_cancelled_order(self):
        self.set_order_status(OrderStatus.CANCELLED)

        response = self.client.delete(self.order_url)

        self.assertEqual(
            response.status_code,
            status.HTTP_204_NO_CONTENT,
        )

        self.assertFalse(
            Order.objects.filter(pk=self.order.pk).exists()
        )

    def test_cannot_delete_paid_order(self):
        self.set_order_status(OrderStatus.PAID)

        response = self.client.delete(self.order_url)

        self.assertEqual(
            response.status_code,
            status.HTTP_400_BAD_REQUEST,
        )

        self.assertTrue(
            Order.objects.filter(pk=self.order.pk).exists()
        )

    def test_cannot_delete_shipped_order(self):
        self.set_order_status(OrderStatus.SHIPPED)

        response = self.client.delete(self.order_url)

        self.assertEqual(
            response.status_code,
            status.HTTP_400_BAD_REQUEST,
        )

        self.assertTrue(
            Order.objects.filter(pk=self.order.pk).exists()
        )

    def test_cannot_delete_completed_order(self):
        self.set_order_status(OrderStatus.COMPLETED)

        response = self.client.delete(self.order_url)

        self.assertEqual(
            response.status_code,
            status.HTTP_400_BAD_REQUEST,
        )

        self.assertTrue(
            Order.objects.filter(pk=self.order.pk).exists()
        )

    def test_cannot_delete_order_with_transaction(self):
        expense = self.create_transaction(
            transaction_type="expense",
            category="shipping",
            amount="5.00",
        )

        response = self.client.delete(self.order_url)

        self.assertEqual(
            response.status_code,
            status.HTTP_400_BAD_REQUEST,
        )

        self.assertTrue(
            Order.objects.filter(pk=self.order.pk).exists()
        )

        expense.refresh_from_db()

        self.assertEqual(
            expense.order_id,
            self.order.pk,
        )

    # CANCELLED ORDER ITEMS

    def test_cannot_add_item_to_cancelled_order(self):
        self.set_order_status(OrderStatus.CANCELLED)

        response = self.client.post(
            self.items_url,
            {
                "order": self.order.pk,
                "release_format": self.release_format.pk,
                "quantity": 1,
                "unit_price": "15.00",
            },
            format="json",
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_400_BAD_REQUEST,
        )

        self.assertEqual(
            self.order.items.count(),
            1,
        )

    def test_cannot_update_cancelled_order_item(self):
        self.set_order_status(OrderStatus.CANCELLED)

        response = self.client.patch(
            self.item_url,
            {"quantity": 5},
            format="json",
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_400_BAD_REQUEST,
        )

        self.item.refresh_from_db()

        self.assertEqual(
            self.item.quantity,
            2,
        )

    def test_cannot_delete_cancelled_order_item(self):
        self.set_order_status(OrderStatus.CANCELLED)

        response = self.client.delete(self.item_url)

        self.assertEqual(
            response.status_code,
            status.HTTP_400_BAD_REQUEST,
        )

        self.assertTrue(
            OrderItem.objects.filter(pk=self.item.pk).exists()
        )

    # PAYMENT AND ACCOUNTING

    def test_shipping_expense_does_not_block_payment(self):
        expense = self.create_transaction(
            transaction_type="expense",
            category="shipping",
            amount="5.00",
        )

        response = self.client.patch(
            self.order_url,
            {"status": OrderStatus.PAID},
            format="json",
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_200_OK,
            response.data,
        )

        self.order.refresh_from_db()

        self.assertEqual(
            self.order.status,
            OrderStatus.PAID,
        )

        self.assert_stock(98)

        self.assertEqual(
            self.sales_transactions().count(),
            1,
        )

        sale = self.sales_transactions().get()

        self.assertEqual(
            sale.amount,
            Decimal("30.00"),
        )

        self.assertEqual(
            sale.currency,
            "EUR",
        )

        expense.refresh_from_db()

        self.assertEqual(
            expense.amount,
            Decimal("5.00"),
        )

        self.assertEqual(
            expense.order_id,
            self.order.pk,
        )

    def test_existing_sale_blocks_pending_payment(self):
        self.create_transaction(
            transaction_type="income",
            category="sales",
            amount="30.00",
        )

        response = self.client.patch(
            self.order_url,
            {"status": OrderStatus.PAID},
            format="json",
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_400_BAD_REQUEST,
            response.data,
        )

        self.order.refresh_from_db()

        self.assertEqual(
            self.order.status,
            OrderStatus.PENDING,
        )

        self.assert_stock(100)

        self.assertEqual(
            self.sales_transactions().count(),
            1,
        )

    def test_repeated_payment_does_not_duplicate_sale(self):
        response = self.client.patch(
            self.order_url,
            {"status": OrderStatus.PAID},
            format="json",
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_200_OK,
            response.data,
        )

        response = self.client.patch(
            self.order_url,
            {"status": OrderStatus.PAID},
            format="json",
        )

        self.assertIn(
            response.status_code,
            [
                status.HTTP_200_OK,
                status.HTTP_400_BAD_REQUEST,
            ],
        )

        self.order.refresh_from_db()

        self.assertEqual(
            self.order.status,
            OrderStatus.PAID,
        )

        self.assert_stock(98)

        self.assertEqual(
            self.sales_transactions().count(),
            1,
        )

        self.assertEqual(
            self.sales_transactions().get().amount,
            Decimal("30.00"),
        )