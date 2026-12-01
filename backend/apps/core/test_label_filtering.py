from datetime import date

from django.urls import reverse
from rest_framework import status
from rest_framework.test import APITestCase

from .models import User, Label, Membership, Release, Order


class LabelFilteringTest(APITestCase):

    @classmethod
    def setUpTestData(cls):
        cls.user = User.objects.create_user(
            username="filter_user",
            password="test123",
        )

        cls.label_a = Label.objects.create(name="Label A")
        cls.label_b = Label.objects.create(name="Label B")
        cls.label_c = Label.objects.create(name="Label C")

        Membership.objects.create(
            user=cls.user,
            label=cls.label_a,
        )

        Membership.objects.create(
            user=cls.user,
            label=cls.label_b,
        )

        cls.release_a = Release.objects.create(
            label=cls.label_a,
            title="Release A",
            artist="Artist A",
            catalog_number="A001",
        )

        cls.release_b = Release.objects.create(
            label=cls.label_b,
            title="Release B",
            artist="Artist B",
            catalog_number="B001",
        )

        cls.release_c = Release.objects.create(
            label=cls.label_c,
            title="Release C",
            artist="Artist C",
            catalog_number="C001",
        )

        cls.order_a = Order.objects.create(
            label=cls.label_a,
            order_date=date(2026, 10, 27),
            status="pending",
        )

        cls.order_b = Order.objects.create(
            label=cls.label_b,
            order_date=date(2026, 10, 27),
            status="pending",
        )

        cls.order_c = Order.objects.create(
            label=cls.label_c,
            order_date=date(2026, 10, 27),
            status="pending",
        )

    def setUp(self):
        self.client.force_authenticate(user=self.user)

    def assert_response_ids(self, response, expected_ids):
        self.assertEqual(
            response.status_code,
            status.HTTP_200_OK,
        )

        self.assertCountEqual(
            [item["id"] for item in response.data],
            expected_ids,
        )

    # Release filtering

    def test_releases_without_label_filter(self):
        response = self.client.get(reverse("release-list"))

        self.assert_response_ids(
            response,
            [self.release_a.id, self.release_b.id],
        )

    def test_releases_filtered_by_label_a(self):
        response = self.client.get(
            reverse("release-list"),
            {"label": self.label_a.id},
        )

        self.assert_response_ids(
            response,
            [self.release_a.id],
        )

    def test_releases_filtered_by_label_b(self):
        response = self.client.get(
            reverse("release-list"),
            {"label": self.label_b.id},
        )

        self.assert_response_ids(
            response,
            [self.release_b.id],
        )

    def test_releases_from_inaccessible_label(self):
        response = self.client.get(
            reverse("release-list"),
            {"label": self.label_c.id},
        )

        self.assert_response_ids(response, [])

    def test_releases_from_nonexistent_label(self):
        response = self.client.get(
            reverse("release-list"),
            {"label": 999999},
        )

        self.assert_response_ids(response, [])

    def test_releases_invalid_label_parameter(self):
        response = self.client.get(
            reverse("release-list"),
            {"label": "abc"},
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_400_BAD_REQUEST,
        )

    # Order filtering

    def test_orders_without_label_filter(self):
        response = self.client.get(reverse("orders-list"))

        self.assert_response_ids(
            response,
            [self.order_a.id, self.order_b.id],
        )

    def test_orders_filtered_by_label_a(self):
        response = self.client.get(
            reverse("orders-list"),
            {"label": self.label_a.id},
        )

        self.assert_response_ids(
            response,
            [self.order_a.id],
        )

    def test_orders_filtered_by_label_b(self):
        response = self.client.get(
            reverse("orders-list"),
            {"label": self.label_b.id},
        )

        self.assert_response_ids(
            response,
            [self.order_b.id],
        )

    def test_orders_from_inaccessible_label(self):
        response = self.client.get(
            reverse("orders-list"),
            {"label": self.label_c.id},
        )

        self.assert_response_ids(response, [])

    def test_orders_from_nonexistent_label(self):
        response = self.client.get(
            reverse("orders-list"),
            {"label": 999999},
        )

        self.assert_response_ids(response, [])

    def test_orders_invalid_label_parameter(self):
        response = self.client.get(
            reverse("orders-list"),
            {"label": "abc"},
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_400_BAD_REQUEST,
        )