from datetime import date

from django.urls import reverse
from rest_framework import status
from rest_framework.test import APITestCase

from apps.core.models import (
    User,
    Label,
    Membership,
    Order,
)

from .models import SalesChannel


class SalesChannelAPITest(APITestCase):

    @classmethod
    def setUpTestData(cls):
        cls.user = User.objects.create_user(
            username="sales_channel_user",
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

        cls.channel_a = SalesChannel.objects.create(
            label=cls.label_a,
            name="direct",
        )

        cls.channel_b = SalesChannel.objects.create(
            label=cls.label_b,
            name="bandcamp",
        )

        cls.channel_c = SalesChannel.objects.create(
            label=cls.label_c,
            name="shopify",
        )

    def setUp(self):
        self.client.force_authenticate(user=self.user)

        self.list_url = reverse("sales-channel-list")

        self.detail_url = reverse(
            "sales-channel-detail",
            args=[self.channel_a.pk],
        )

        self.foreign_url = reverse(
            "sales-channel-detail",
            args=[self.channel_c.pk],
        )

    def assert_validation_error(self, response, field):
        self.assertEqual(
            response.status_code,
            status.HTTP_400_BAD_REQUEST,
            response.data,
        )

        self.assertIn(field, response.data)

    def create_order(self):
        return Order.objects.create(
            label=self.label_a,
            sales_channel=self.channel_a,
            order_date=date(2026, 12, 3),
            currency="EUR",
        )

    # LIST AND FILTERING

    def test_list_only_accessible_channels(self):
        response = self.client.get(self.list_url)

        self.assertEqual(
            response.status_code,
            status.HTTP_200_OK,
        )

        self.assertCountEqual(
            [item["id"] for item in response.data],
            [self.channel_a.pk, self.channel_b.pk],
        )

    def test_filter_channels_by_label(self):
        response = self.client.get(
            self.list_url,
            {"label": self.label_a.pk},
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_200_OK,
        )

        self.assertEqual(
            [item["id"] for item in response.data],
            [self.channel_a.pk],
        )

    def test_filter_inaccessible_label(self):
        response = self.client.get(
            self.list_url,
            {"label": self.label_c.pk},
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_200_OK,
        )

        self.assertEqual(response.data, [])

    def test_filter_nonexistent_label(self):
        response = self.client.get(
            self.list_url,
            {"label": 999999},
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_200_OK,
        )

        self.assertEqual(response.data, [])

    def test_invalid_label_filter(self):
        invalid_values = [
            "abc",
            "-1",
            "0",
            "",
            "1.5",
            "9223372036854775808",
            "１２",
        ]

        for value in invalid_values:
            with self.subTest(value=value):
                response = self.client.get(
                    self.list_url,
                    {"label": value},
                )

                self.assert_validation_error(
                    response,
                    "label",
                )

    # CREATE

    def test_create_channel(self):
        response = self.client.post(
            self.list_url,
            {
                "label": self.label_a.pk,
                "name": "bandcamp",
            },
            format="json",
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_201_CREATED,
            response.data,
        )

        self.assertTrue(
            SalesChannel.objects.filter(
                label=self.label_a,
                name="bandcamp",
            ).exists()
        )

    def test_cannot_create_duplicate_channel(self):
        response = self.client.post(
            self.list_url,
            {
                "label": self.label_a.pk,
                "name": "direct",
            },
            format="json",
        )

        self.assert_validation_error(response, "name")

        self.assertEqual(
            SalesChannel.objects.filter(
                label=self.label_a,
                name="direct",
            ).count(),
            1,
        )

    def test_cannot_create_channel_for_foreign_label(self):
        response = self.client.post(
            self.list_url,
            {
                "label": self.label_c.pk,
                "name": "direct",
            },
            format="json",
        )

        self.assert_validation_error(response, "label")

        self.assertFalse(
            SalesChannel.objects.filter(
                label=self.label_c,
                name="direct",
            ).exists()
        )

    def test_invalid_channel_name(self):
        response = self.client.post(
            self.list_url,
            {
                "label": self.label_a.pk,
                "name": "invalid_channel",
            },
            format="json",
        )

        self.assert_validation_error(response, "name")

    # UPDATE

    def test_update_unused_channel(self):
        response = self.client.patch(
            self.detail_url,
            {"name": "shopify"},
            format="json",
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_200_OK,
            response.data,
        )

        self.channel_a.refresh_from_db()

        self.assertEqual(
            self.channel_a.name,
            "shopify",
        )

    def test_cannot_change_channel_label(self):
        response = self.client.patch(
            self.detail_url,
            {"label": self.label_b.pk},
            format="json",
        )

        self.assert_validation_error(response, "label")

        self.channel_a.refresh_from_db()

        self.assertEqual(
            self.channel_a.label_id,
            self.label_a.pk,
        )

    def test_cannot_update_to_duplicate_channel(self):
        SalesChannel.objects.create(
            label=self.label_a,
            name="shopify",
        )

        response = self.client.patch(
            self.detail_url,
            {"name": "shopify"},
            format="json",
        )

        self.assert_validation_error(response, "name")

        self.channel_a.refresh_from_db()

        self.assertEqual(
            self.channel_a.name,
            "direct",
        )

    def test_cannot_rename_channel_with_orders(self):
        self.create_order()

        response = self.client.patch(
            self.detail_url,
            {"name": "shopify"},
            format="json",
        )

        self.assert_validation_error(response, "name")

        self.channel_a.refresh_from_db()

        self.assertEqual(
            self.channel_a.name,
            "direct",
        )

    # DELETE

    def test_delete_unused_channel(self):
        response = self.client.delete(self.detail_url)

        self.assertEqual(
            response.status_code,
            status.HTTP_204_NO_CONTENT,
        )

        self.assertFalse(
            SalesChannel.objects.filter(
                pk=self.channel_a.pk,
            ).exists()
        )

    def test_cannot_delete_channel_with_orders(self):
        order = self.create_order()

        response = self.client.delete(self.detail_url)

        self.assertEqual(
            response.status_code,
            status.HTTP_400_BAD_REQUEST,
        )

        self.assertTrue(
            SalesChannel.objects.filter(
                pk=self.channel_a.pk,
            ).exists()
        )

        order.refresh_from_db()

        self.assertEqual(
            order.sales_channel_id,
            self.channel_a.pk,
        )

    # ACCESS CONTROL

    def test_cannot_retrieve_foreign_channel(self):
        response = self.client.get(self.foreign_url)

        self.assertEqual(
            response.status_code,
            status.HTTP_404_NOT_FOUND,
        )

    def test_cannot_update_foreign_channel(self):
        response = self.client.patch(
            self.foreign_url,
            {"name": "direct"},
            format="json",
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_404_NOT_FOUND,
        )

        self.channel_c.refresh_from_db()

        self.assertEqual(
            self.channel_c.name,
            "shopify",
        )

    def test_cannot_delete_foreign_channel(self):
        response = self.client.delete(self.foreign_url)

        self.assertEqual(
            response.status_code,
            status.HTTP_404_NOT_FOUND,
        )

        self.assertTrue(
            SalesChannel.objects.filter(
                pk=self.channel_c.pk,
            ).exists()
        )

    def test_unauthenticated_access_denied(self):
        self.client.force_authenticate(user=None)

        response = self.client.get(self.list_url)

        self.assertEqual(
            response.status_code,
            status.HTTP_403_FORBIDDEN,
        )