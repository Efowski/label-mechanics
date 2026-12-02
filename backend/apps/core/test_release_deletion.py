from django.urls import reverse
from django.utils import timezone
from rest_framework import status
from rest_framework.test import APITestCase

from apps.campaigns.models import Campaign
from apps.economics.models import Transaction

from .models import (
    User,
    Label,
    Membership,
    Release,
    ReleaseFormat,
    Track,
    Order,
    OrderItem,
)


class ReleaseDeletionTest(APITestCase):

    @classmethod
    def setUpTestData(cls):
        cls.user = User.objects.create_user(
            username="deletion_user",
            password="test123",
        )

        cls.label = Label.objects.create(
            name="Test Label",
        )

        Membership.objects.create(
            user=cls.user,
            label=cls.label,
        )

        cls.release = Release.objects.create(
            label=cls.label,
            title="Test Album",
            artist="Test Artist",
            catalog_number="TEST001",
        )

        cls.release_format = ReleaseFormat.objects.create(
            release=cls.release,
            format_type="cd",
            catalog_number="TEST001-CD",
            quantity_produced=500,
            stock_quantity=300,
            price="15.00",
            cost="3.00",
        )

        cls.track = Track.objects.create(
            release=cls.release,
            title="First Track",
            position=1,
        )

    def setUp(self):
        self.client.force_authenticate(user=self.user)

        self.release_url = reverse(
            "release-detail",
            args=[self.release.id],
        )

        self.format_url = reverse(
            "release-format-detail",
            args=[self.release_format.id],
        )

        self.track_url = reverse(
            "track-detail",
            args=[self.track.id],
        )

    def create_order_item(self):
        order = Order.objects.create(
            label=self.label,
            order_date=timezone.localdate(),
            status="draft",
            currency="EUR",
        )

        return OrderItem.objects.create(
            order=order,
            release_format=self.release_format,
            quantity=1,
            unit_price="15.00",
        )

    # RELEASE DELETION

    def test_delete_empty_release(self):
        release = Release.objects.create(
            label=self.label,
            title="Empty Album",
            artist="Test Artist",
            catalog_number="EMPTY001",
        )

        response = self.client.delete(
            reverse(
                "release-detail",
                args=[release.id],
            )
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_204_NO_CONTENT,
        )

        self.assertFalse(
            Release.objects.filter(pk=release.id).exists()
        )

    def test_delete_release_with_formats_and_tracks(self):
        response = self.client.delete(self.release_url)

        self.assertEqual(
            response.status_code,
            status.HTTP_204_NO_CONTENT,
        )

        self.assertFalse(
            Release.objects.filter(
                pk=self.release.id
            ).exists()
        )

        self.assertFalse(
            ReleaseFormat.objects.filter(
                pk=self.release_format.id
            ).exists()
        )

        self.assertFalse(
            Track.objects.filter(
                pk=self.track.id
            ).exists()
        )

    def test_cannot_delete_release_with_transactions(self):
        financial_transaction = Transaction.objects.create(
            label=self.label,
            release=self.release,
            transaction_type="expense",
            category="manufacturing",
            amount="100.00",
            currency="EUR",
            date=timezone.localdate(),
        )

        response = self.client.delete(self.release_url)

        self.assertEqual(
            response.status_code,
            status.HTTP_400_BAD_REQUEST,
        )

        self.assertIn("detail", response.data)

        self.assertTrue(
            Release.objects.filter(
                pk=self.release.id
            ).exists()
        )

        financial_transaction.refresh_from_db()

        self.assertEqual(
            financial_transaction.release_id,
            self.release.id,
        )

    def test_cannot_delete_release_with_campaigns(self):
        campaign = Campaign.objects.create(
            release=self.release,
            name="Album Promotion",
            start_date=timezone.localdate(),
        )

        response = self.client.delete(self.release_url)

        self.assertEqual(
            response.status_code,
            status.HTTP_400_BAD_REQUEST,
        )

        self.assertIn("detail", response.data)

        self.assertTrue(
            Release.objects.filter(
                pk=self.release.id
            ).exists()
        )

        self.assertTrue(
            Campaign.objects.filter(
                pk=campaign.id
            ).exists()
        )

    def test_cannot_delete_release_with_order_items(self):
        order_item = self.create_order_item()

        response = self.client.delete(self.release_url)

        self.assertEqual(
            response.status_code,
            status.HTTP_400_BAD_REQUEST,
        )

        self.assertIn("detail", response.data)

        self.assertTrue(
            Release.objects.filter(
                pk=self.release.id
            ).exists()
        )

        order_item.refresh_from_db()

        self.assertEqual(
            order_item.release_format_id,
            self.release_format.id,
        )

    # FORMAT DELETION

    def test_delete_format_without_order_items(self):
        response = self.client.delete(self.format_url)

        self.assertEqual(
            response.status_code,
            status.HTTP_204_NO_CONTENT,
        )

        self.assertFalse(
            ReleaseFormat.objects.filter(
                pk=self.release_format.id
            ).exists()
        )

        self.assertTrue(
            Release.objects.filter(
                pk=self.release.id
            ).exists()
        )

    def test_cannot_delete_format_with_order_items(self):
        order_item = self.create_order_item()

        response = self.client.delete(self.format_url)

        self.assertEqual(
            response.status_code,
            status.HTTP_400_BAD_REQUEST,
        )

        self.assertIn("detail", response.data)

        self.assertTrue(
            ReleaseFormat.objects.filter(
                pk=self.release_format.id
            ).exists()
        )

        order_item.refresh_from_db()

        self.assertEqual(
            order_item.release_format_id,
            self.release_format.id,
        )

    # TRACK DELETION

    def test_delete_track(self):
        response = self.client.delete(self.track_url)

        self.assertEqual(
            response.status_code,
            status.HTTP_204_NO_CONTENT,
        )

        self.assertFalse(
            Track.objects.filter(
                pk=self.track.id
            ).exists()
        )

        self.assertTrue(
            Release.objects.filter(
                pk=self.release.id
            ).exists()
        )

    # TENANT ISOLATION

    def test_cannot_delete_another_labels_release(self):
        other_label = Label.objects.create(
            name="Other Label",
        )

        other_release = Release.objects.create(
            label=other_label,
            title="Other Album",
            artist="Other Artist",
            catalog_number="OTHER001",
        )

        response = self.client.delete(
            reverse(
                "release-detail",
                args=[other_release.id],
            )
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_404_NOT_FOUND,
        )

        self.assertTrue(
            Release.objects.filter(
                pk=other_release.id
            ).exists()
        )