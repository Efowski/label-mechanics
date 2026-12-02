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


class ReleaseFilteringTest(APITestCase):

    @classmethod
    def setUpTestData(cls):
        cls.user = User.objects.create_user(
            username="release_filter_user",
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

        cls.release_c = Release.objects.create(
            label=cls.label_c,
            title="Album C",
            artist="Artist C",
            catalog_number="C001",
        )

        cls.format_a = ReleaseFormat.objects.create(
            release=cls.release_a,
            format_type="cd",
            catalog_number="A001-CD",
        )

        cls.format_b = ReleaseFormat.objects.create(
            release=cls.release_b,
            format_type="lp",
            catalog_number="B001-LP",
        )

        cls.format_c = ReleaseFormat.objects.create(
            release=cls.release_c,
            format_type="cassette",
            catalog_number="C001-MC",
        )

        cls.track_a2 = Track.objects.create(
            release=cls.release_a,
            title="Second Track",
            position=2,
        )

        cls.track_a1 = Track.objects.create(
            release=cls.release_a,
            title="First Track",
            position=1,
        )

        cls.track_b = Track.objects.create(
            release=cls.release_b,
            title="Track B",
            position=1,
        )

        cls.track_c = Track.objects.create(
            release=cls.release_c,
            title="Track C",
            position=1,
        )

    def setUp(self):
        self.client.force_authenticate(user=self.user)

        self.formats_url = reverse("release-format-list")
        self.tracks_url = reverse("track-list")

    # RELEASE FORMATS

    def test_formats_without_filter(self):
        response = self.client.get(self.formats_url)

        self.assertEqual(
            response.status_code,
            status.HTTP_200_OK,
        )

        self.assertCountEqual(
            [item["id"] for item in response.data],
            [self.format_a.id, self.format_b.id],
        )

    def test_formats_filtered_by_release(self):
        response = self.client.get(
            self.formats_url,
            {"release": self.release_a.id},
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_200_OK,
        )

        self.assertEqual(
            [item["id"] for item in response.data],
            [self.format_a.id],
        )

    def test_formats_inaccessible_release(self):
        response = self.client.get(
            self.formats_url,
            {"release": self.release_c.id},
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_200_OK,
        )

        self.assertEqual(response.data, [])

    def test_formats_nonexistent_release(self):
        response = self.client.get(
            self.formats_url,
            {"release": 999999},
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_200_OK,
        )

        self.assertEqual(response.data, [])

    def test_formats_invalid_release_id(self):
        for value in ["abc", "-1", "0", "", "1.5", "9223372036854775808"]:
            with self.subTest(value=value):
                response = self.client.get(
                    self.formats_url,
                    {"release": value},
                )

                self.assertEqual(
                    response.status_code,
                    status.HTTP_400_BAD_REQUEST,
                )

    # TRACKS

    def test_tracks_without_filter(self):
        response = self.client.get(self.tracks_url)

        self.assertEqual(
            response.status_code,
            status.HTTP_200_OK,
        )

        self.assertCountEqual(
            [item["id"] for item in response.data],
            [
                self.track_a1.id,
                self.track_a2.id,
                self.track_b.id,
            ],
        )

    def test_tracks_filtered_by_release(self):
        response = self.client.get(
            self.tracks_url,
            {"release": self.release_a.id},
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_200_OK,
        )

        self.assertCountEqual(
            [item["id"] for item in response.data],
            [self.track_a1.id, self.track_a2.id],
        )

    def test_tracks_ordered_by_position(self):
        response = self.client.get(
            self.tracks_url,
            {"release": self.release_a.id},
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_200_OK,
        )

        self.assertEqual(
            [item["position"] for item in response.data],
            [1, 2],
        )

        self.assertEqual(
            [item["id"] for item in response.data],
            [self.track_a1.id, self.track_a2.id],
        )

    def test_tracks_inaccessible_release(self):
        response = self.client.get(
            self.tracks_url,
            {"release": self.release_c.id},
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_200_OK,
        )

        self.assertEqual(response.data, [])

    def test_tracks_nonexistent_release(self):
        response = self.client.get(
            self.tracks_url,
            {"release": 999999},
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_200_OK,
        )

        self.assertEqual(response.data, [])

    def test_tracks_invalid_release_id(self):
        for value in ["abc", "-1", "0", "", "1.5", "9223372036854775808"]:
            with self.subTest(value=value):
                response = self.client.get(
                    self.tracks_url,
                    {"release": value},
                )

                self.assertEqual(
                    response.status_code,
                    status.HTTP_400_BAD_REQUEST,
                )