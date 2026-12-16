
from datetime import date

from django.db.models.deletion import ProtectedError

from rest_framework import status
from rest_framework.test import APITestCase

from .models import (
    User,
    Label,
    Membership,
    Contact,
    Order,
)


class ContactSafetyTest(APITestCase):

    @classmethod
    def setUpTestData(cls):
        cls.user = User.objects.create_user(
            username="contact_test_user",
            password="test123",
        )

        cls.label = Label.objects.create(
            name="Main Label",
        )

        cls.second_label = Label.objects.create(
            name="Second Label",
        )

        cls.foreign_label = Label.objects.create(
            name="Foreign Label",
        )

        Membership.objects.create(
            user=cls.user,
            label=cls.label,
        )

        Membership.objects.create(
            user=cls.user,
            label=cls.second_label,
        )

        cls.contact = Contact.objects.create(
            label=cls.label,
            name="Main Contact",
            email="contact@example.com",
        )

        cls.second_contact = Contact.objects.create(
            label=cls.second_label,
            name="Second Contact",
        )

        cls.foreign_contact = Contact.objects.create(
            label=cls.foreign_label,
            name="Foreign Contact",
        )

    def setUp(self):
        self.client.force_authenticate(user=self.user)

    def contact_url(self, contact):
        return f"/api/contacts/{contact.pk}/"

    def create_order(self, contact):
        return Order.objects.create(
            label=contact.label,
            contact=contact,
            order_date=date(2026, 1, 1),
            status="draft",
            currency="EUR",
        )

    # CREATE

    def test_create_contact(self):
        response = self.client.post(
            "/api/contacts/",
            {
                "label": self.label.pk,
                "name": "New Contact",
                "email": "new@example.com",
                "website": "https://example.com",
                "contact_type": "customer",
                "notes": "Test contact",
            },
            format="json",
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_201_CREATED,
            response.data,
        )

        self.assertTrue(
            Contact.objects.filter(
                label=self.label,
                name="New Contact",
            ).exists()
        )

    def test_create_contact_with_optional_fields_empty(self):
        response = self.client.post(
            "/api/contacts/",
            {
                "label": self.label.pk,
                "name": "Minimal Contact",
            },
            format="json",
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_201_CREATED,
            response.data,
        )

    def test_cannot_create_contact_without_name(self):
        response = self.client.post(
            "/api/contacts/",
            {
                "label": self.label.pk,
            },
            format="json",
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_400_BAD_REQUEST,
        )

        self.assertIn("name", response.data)

    def test_cannot_create_contact_with_invalid_email(self):
        response = self.client.post(
            "/api/contacts/",
            {
                "label": self.label.pk,
                "name": "Invalid Email",
                "email": "not-an-email",
            },
            format="json",
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_400_BAD_REQUEST,
        )

        self.assertIn("email", response.data)

    def test_cannot_create_contact_with_invalid_website(self):
        response = self.client.post(
            "/api/contacts/",
            {
                "label": self.label.pk,
                "name": "Invalid Website",
                "website": "not-a-url",
            },
            format="json",
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_400_BAD_REQUEST,
        )

        self.assertIn("website", response.data)

    def test_cannot_create_contact_for_foreign_label(self):
        response = self.client.post(
            "/api/contacts/",
            {
                "label": self.foreign_label.pk,
                "name": "Unauthorized Contact",
            },
            format="json",
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_400_BAD_REQUEST,
        )

        self.assertIn("label", response.data)

    # READ AND PERMISSIONS

    def test_list_only_accessible_contacts(self):
        response = self.client.get("/api/contacts/")

        self.assertEqual(
            response.status_code,
            status.HTTP_200_OK,
        )

        contact_ids = {
            contact["id"]
            for contact in response.data
        }

        self.assertEqual(
            contact_ids,
            {
                self.contact.pk,
                self.second_contact.pk,
            },
        )

    def test_filter_contacts_by_label(self):
        response = self.client.get(
            "/api/contacts/",
            {"label": self.label.pk},
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_200_OK,
        )

        self.assertEqual(
            len(response.data),
            1,
        )

        self.assertEqual(
            response.data[0]["id"],
            self.contact.pk,
        )

    def test_cannot_retrieve_foreign_contact(self):
        response = self.client.get(
            self.contact_url(self.foreign_contact)
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_404_NOT_FOUND,
        )

    # UPDATE

    def test_update_contact(self):
        response = self.client.patch(
            self.contact_url(self.contact),
            {
                "name": "Updated Contact",
                "email": "updated@example.com",
                "notes": "Updated notes",
            },
            format="json",
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_200_OK,
            response.data,
        )

        self.contact.refresh_from_db()

        self.assertEqual(
            self.contact.name,
            "Updated Contact",
        )

        self.assertEqual(
            self.contact.email,
            "updated@example.com",
        )

        self.assertEqual(
            self.contact.notes,
            "Updated notes",
        )

    def test_cannot_change_contact_label(self):
        response = self.client.patch(
            self.contact_url(self.contact),
            {
                "label": self.second_label.pk,
            },
            format="json",
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_400_BAD_REQUEST,
        )

        self.assertIn("label", response.data)

        self.contact.refresh_from_db()

        self.assertEqual(
            self.contact.label_id,
            self.label.pk,
        )

    def test_cannot_change_contact_to_foreign_label(self):
        response = self.client.patch(
            self.contact_url(self.contact),
            {
                "label": self.foreign_label.pk,
            },
            format="json",
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_400_BAD_REQUEST,
        )

        self.assertIn("label", response.data)

    def test_cannot_update_foreign_contact(self):
        response = self.client.patch(
            self.contact_url(self.foreign_contact),
            {
                "name": "Unauthorized Update",
            },
            format="json",
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_404_NOT_FOUND,
        )

        self.foreign_contact.refresh_from_db()

        self.assertEqual(
            self.foreign_contact.name,
            "Foreign Contact",
        )

    # DELETE AND DATA INTEGRITY

    def test_delete_contact_without_orders(self):
        contact_id = self.contact.pk

        response = self.client.delete(
            self.contact_url(self.contact)
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_204_NO_CONTENT,
        )

        self.assertFalse(
            Contact.objects.filter(
                pk=contact_id,
            ).exists()
        )

    def test_cannot_delete_contact_with_orders(self):
        order = self.create_order(self.contact)

        response = self.client.delete(
            self.contact_url(self.contact)
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_400_BAD_REQUEST,
        )

        self.assertIn("detail", response.data)

        self.assertTrue(
            Contact.objects.filter(
                pk=self.contact.pk,
            ).exists()
        )

        self.assertTrue(
            Order.objects.filter(
                pk=order.pk,
            ).exists()
        )

    def test_cannot_delete_foreign_contact(self):
        response = self.client.delete(
            self.contact_url(self.foreign_contact)
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_404_NOT_FOUND,
        )

        self.assertTrue(
            Contact.objects.filter(
                pk=self.foreign_contact.pk,
            ).exists()
        )

    def test_orm_protects_contact_with_orders(self):
        order = self.create_order(self.contact)

        with self.assertRaises(ProtectedError):
            self.contact.delete()

        self.assertTrue(
            Contact.objects.filter(
                pk=self.contact.pk,
            ).exists()
        )

        order.refresh_from_db()

        self.assertEqual(
            order.contact_id,
            self.contact.pk,
        )

    def test_can_update_contact_with_orders(self):
        order = self.create_order(self.contact)

        response = self.client.patch(
            self.contact_url(self.contact),
            {
                "email": "new-address@example.com",
            },
            format="json",
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_200_OK,
            response.data,
        )

        self.contact.refresh_from_db()
        order.refresh_from_db()

        self.assertEqual(
            self.contact.email,
            "new-address@example.com",
        )

        self.assertEqual(
            order.contact_id,
            self.contact.pk,
        )
