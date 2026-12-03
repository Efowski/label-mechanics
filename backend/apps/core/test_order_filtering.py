from datetime import date

from django.urls import reverse
from rest_framework import status
from rest_framework.test import APITestCase

from .models import (
    User,
    Label,
    Membership,
    Release,
    ReleaseFormat,
    Contact,
    Order,
    OrderItem,
)


class OrderFilteringTest(APITestCase):

    @classmethod
    def setUpTestData(cls):
        cls.user = User.objects.create_user(
            username="order_filter_user",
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

        for suffix in ("a", "b", "c"):
            label = getattr(cls, f"label_{suffix}")

            release = Release.objects.create(
                label=label,
                title=f"Album {suffix}",
                artist=f"Artist {suffix}",
                catalog_number=f"CAT-{suffix}",
            )

            release_format = ReleaseFormat.objects.create(
                release=release,
                format_type="cd",
                catalog_number=f"CAT-{suffix}-CD",
                quantity_produced=100,
                stock_quantity=100,
                price="15.00",
            )

            contact = Contact.objects.create(
                label=label,
                name=f"Contact {suffix}",
            )

            order = Order.objects.create(
                label=label,
                contact=contact,
                order_date=date(2026, 12, 1),
                currency="EUR",
            )

            item = OrderItem.objects.create(
                order=order,
                release_format=release_format,
                quantity=1,
                unit_price="15.00",
            )

            setattr(cls, f"release_{suffix}", release)
            setattr(cls, f"format_{suffix}", release_format)
            setattr(cls, f"contact_{suffix}", contact)
            setattr(cls, f"order_{suffix}", order)
            setattr(cls, f"item_{suffix}", item)

    def setUp(self):
        self.client.force_authenticate(user=self.user)

        self.items_url = reverse("order-item-list")
        self.contacts_url = reverse("contact-list")
        self.formats_url = reverse("release-format-list")

    def assert_result_ids(self, url, params, expected_ids):
        response = self.client.get(url, params)

        self.assertEqual(
            response.status_code,
            status.HTTP_200_OK,
        )

        self.assertCountEqual(
            [item["id"] for item in response.data],
            expected_ids,
        )

    def assert_invalid_filter(self, url, field):
        invalid_values = [
            "abc",
            "-1",
            "0",
            "",
            "1.5",
            "9223372036854775808",
            "999999999999999999999999",
            "１２",
        ]

        for value in invalid_values:
            with self.subTest(field=field, value=value):
                response = self.client.get(
                    url,
                    {field: value},
                )

                self.assertEqual(
                    response.status_code,
                    status.HTTP_400_BAD_REQUEST,
                )

    # ORDER ITEMS

    def test_items_without_filter(self):
        self.assert_result_ids(
            self.items_url,
            {},
            [self.item_a.id, self.item_b.id],
        )

    def test_items_filtered_by_order(self):
        self.assert_result_ids(
            self.items_url,
            {"order": self.order_a.id},
            [self.item_a.id],
        )

    def test_items_inaccessible_order(self):
        self.assert_result_ids(
            self.items_url,
            {"order": self.order_c.id},
            [],
        )

    def test_items_nonexistent_order(self):
        self.assert_result_ids(
            self.items_url,
            {"order": 999999},
            [],
        )

    def test_items_invalid_order_id(self):
        self.assert_invalid_filter(
            self.items_url,
            "order",
        )

    # CONTACTS

    def test_contacts_without_filter(self):
        self.assert_result_ids(
            self.contacts_url,
            {},
            [self.contact_a.id, self.contact_b.id],
        )

    def test_contacts_filtered_by_label(self):
        self.assert_result_ids(
            self.contacts_url,
            {"label": self.label_a.id},
            [self.contact_a.id],
        )

    def test_contacts_inaccessible_label(self):
        self.assert_result_ids(
            self.contacts_url,
            {"label": self.label_c.id},
            [],
        )

    def test_contacts_nonexistent_label(self):
        self.assert_result_ids(
            self.contacts_url,
            {"label": 999999},
            [],
        )

    def test_contacts_invalid_label_id(self):
        self.assert_invalid_filter(
            self.contacts_url,
            "label",
        )

    # RELEASE FORMATS

    def test_formats_without_filter(self):
        self.assert_result_ids(
            self.formats_url,
            {},
            [self.format_a.id, self.format_b.id],
        )

    def test_formats_filtered_by_label(self):
        self.assert_result_ids(
            self.formats_url,
            {"label": self.label_a.id},
            [self.format_a.id],
        )

    def test_formats_inaccessible_label(self):
        self.assert_result_ids(
            self.formats_url,
            {"label": self.label_c.id},
            [],
        )

    def test_formats_nonexistent_label(self):
        self.assert_result_ids(
            self.formats_url,
            {"label": 999999},
            [],
        )

    def test_formats_invalid_label_id(self):
        self.assert_invalid_filter(
            self.formats_url,
            "label",
        )

    def test_formats_combined_filters(self):
        self.assert_result_ids(
            self.formats_url,
            {
                "label": self.label_a.id,
                "release": self.release_a.id,
            },
            [self.format_a.id],
        )

    def test_formats_conflicting_filters(self):
        self.assert_result_ids(
            self.formats_url,
            {
                "label": self.label_a.id,
                "release": self.release_b.id,
            },
            [],
        )

    def test_formats_combined_inaccessible_filters(self):
        self.assert_result_ids(
            self.formats_url,
            {
                "label": self.label_c.id,
                "release": self.release_c.id,
            },
            [],
        )