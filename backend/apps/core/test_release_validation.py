from django.urls import reverse
from rest_framework import status
from rest_framework.test import APITestCase

from .models import (
    User,
    Label,
    Membership,
    Release,
    ReleaseFormat,
    Track,
)


class ReleaseValidationTest(APITestCase):

    @classmethod
    def setUpTestData(cls):
        cls.user = User.objects.create_user(
            username="validation_user",
            password="test123",
        )

        cls.label_a = Label.objects.create(name="Label A")
        cls.label_b = Label.objects.create(name="Label B")

        for label in [cls.label_a, cls.label_b]:
            Membership.objects.create(
                user=cls.user,
                label=label,
            )

        cls.release_a = Release.objects.create(
            label=cls.label_a,
            title="Album A",
            artist="Artist A",
            catalog_number="A001",
        )

        cls.release_b = Release.objects.create(
            label=cls.label_b,
            title="Album B",
            artist="Artist B",
            catalog_number="B001",
        )

        cls.release_format = ReleaseFormat.objects.create(
            release=cls.release_a,
            format_type="cd",
            catalog_number="A001-CD",
            quantity_produced=500,
            stock_quantity=300,
            price="15.00",
            cost="3.00",
            cost_currency="EUR",
        )

        cls.track = Track.objects.create(
            release=cls.release_a,
            title="First Track",
            position=1,
        )

    def setUp(self):
        self.client.force_authenticate(user=self.user)

        self.release_url = reverse(
            "release-detail",
            args=[self.release_a.id],
        )

        self.format_url = reverse(
            "release-format-detail",
            args=[self.release_format.id],
        )

        self.track_url = reverse(
            "track-detail",
            args=[self.track.id],
        )

    # RELEASE VALIDATION

    def test_release_cannot_change_label(self):
        response = self.client.patch(
            self.release_url,
            {"label": self.label_b.id},
            format="json",
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_400_BAD_REQUEST,
        )

        self.release_a.refresh_from_db()

        self.assertEqual(
            self.release_a.label_id,
            self.label_a.id,
        )

    def test_release_can_update_title(self):
        response = self.client.patch(
            self.release_url,
            {"title": "Updated Album"},
            format="json",
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_200_OK,
        )

        self.release_a.refresh_from_db()

        self.assertEqual(
            self.release_a.title,
            "Updated Album",
        )

    # FORMAT VALIDATION

    def test_negative_quantity_produced(self):
        response = self.client.patch(
            self.format_url,
            {"quantity_produced": -1},
            format="json",
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_400_BAD_REQUEST,
        )

        self.assertIn("quantity_produced", response.data)

    def test_negative_stock_quantity(self):
        response = self.client.patch(
            self.format_url,
            {"stock_quantity": -1},
            format="json",
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_400_BAD_REQUEST,
        )

        self.assertIn("stock_quantity", response.data)

    def test_negative_price(self):
        response = self.client.patch(
            self.format_url,
            {"price": "-10.00"},
            format="json",
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_400_BAD_REQUEST,
        )

        self.assertIn("price", response.data)

    def test_negative_cost(self):
        response = self.client.patch(
            self.format_url,
            {"cost": "-5.00"},
            format="json",
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_400_BAD_REQUEST,
        )

        self.assertIn("cost", response.data)

    def test_zero_values_are_allowed(self):
        response = self.client.patch(
            self.format_url,
            {
                "quantity_produced": 0,
                "stock_quantity": 0,
                "price": "0.00",
                "cost": "0.00",
            },
            format="json",
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_200_OK,
        )

    def test_invalid_currency(self):
        for currency in ["EU", "EURO", "123", "E1R", "ĘUR"]:
            with self.subTest(currency=currency):
                response = self.client.patch(
                    self.format_url,
                    {"cost_currency": currency},
                    format="json",
                )

                self.assertEqual(
                    response.status_code,
                    status.HTTP_400_BAD_REQUEST,
                )

                self.assertIn("cost_currency", response.data)

    def test_currency_is_normalized(self):
        response = self.client.patch(
            self.format_url,
            {"cost_currency": "pln"},
            format="json",
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_200_OK,
        )

        self.release_format.refresh_from_db()

        self.assertEqual(
            self.release_format.cost_currency,
            "PLN",
        )

    def test_format_cannot_change_release(self):
        response = self.client.patch(
            self.format_url,
            {"release": self.release_b.id},
            format="json",
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_400_BAD_REQUEST,
        )

        self.release_format.refresh_from_db()

        self.assertEqual(
            self.release_format.release_id,
            self.release_a.id,
        )

    # TRACK VALIDATION

    def test_invalid_track_position(self):
        for position in [0, -1, -10]:
            with self.subTest(position=position):
                response = self.client.patch(
                    self.track_url,
                    {"position": position},
                    format="json",
                )

                self.assertEqual(
                    response.status_code,
                    status.HTTP_400_BAD_REQUEST,
                )

                self.assertIn("position", response.data)

    def test_negative_track_duration(self):
        response = self.client.patch(
            self.track_url,
            {"duration": "-00:03:00"},
            format="json",
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_400_BAD_REQUEST,
        )

        self.assertIn("duration", response.data)

    def test_null_track_duration(self):
        response = self.client.patch(
            self.track_url,
            {"duration": None},
            format="json",
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_200_OK,
        )

    def test_valid_track_duration(self):
        response = self.client.patch(
            self.track_url,
            {"duration": "00:05:30"},
            format="json",
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_200_OK,
        )

        self.track.refresh_from_db()

        self.assertEqual(
            self.track.duration.total_seconds(),
            330,
        )

    def test_track_cannot_change_release(self):
        response = self.client.patch(
            self.track_url,
            {"release": self.release_b.id},
            format="json",
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_400_BAD_REQUEST,
        )

        self.track.refresh_from_db()

        self.assertEqual(
            self.track.release_id,
            self.release_a.id,
        )