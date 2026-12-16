from django.shortcuts import render
from django.db import transaction
from rest_framework import viewsets
from rest_framework.permissions import IsAuthenticated
from rest_framework import serializers
from rest_framework.exceptions import ValidationError



from .serializer import (LabelSerializer,
                          MembershipSerializer, ReleaseSerializer, ReleaseFormatSerializer, TrackSerializer,
                          ContactSerializer, OrderSerializer, OrderItemSerializer)
from .models import Label, Membership, UserRole, Release, ReleaseFormat, Track, Contact, Order, OrderItem
from .permissions import IsLabelOwnerOrReadOnly


def parse_filter_id(request, field):
    value = request.query_params.get(field)

    if value is None:
        return None

    if (
        not value.isascii()
        or not value.isdecimal()
        or len(value) > 19
    ):
        raise ValidationError({
            field: f"Invalid {field} ID."
        })

    value = int(value)

    if not 1 <= value <= 9223372036854775807:
        raise ValidationError({
            field: f"Invalid {field} ID."
        })

    return value



class LabelViewSet(viewsets.ModelViewSet):
    serializer_class = LabelSerializer
    permission_classes = [
        IsAuthenticated,
        IsLabelOwnerOrReadOnly,
    ]

    def get_queryset(self):
        return Label.objects.filter(
            memberships__user=self.request.user
        ).distinct()

    @transaction.atomic
    def perform_create(self, serializer):
        label = serializer.save()

        Membership.objects.create(
            user=self.request.user,
            label=label,
            role=UserRole.LABEL_OWNER,
        )

class ReleaseViewSet(viewsets.ModelViewSet):
    serializer_class = ReleaseSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        queryset = Release.objects.filter(
            label__memberships__user=self.request.user
        ).distinct()

        label_id = self.request.query_params.get("label")

        if label_id is not None:
            if not label_id.isascii() or not label_id.isdecimal():
                raise ValidationError({
                    "label": "Invalid label ID."
                })

            queryset = queryset.filter(label_id=label_id)

        return queryset

    @transaction.atomic
    def perform_destroy(self, instance):
        if instance.transactions.exists():
            raise ValidationError({
                "detail": (
                    "Cannot delete a release with "
                    "financial transactions."
                )
            })

        if instance.campaigns.exists():
            raise ValidationError({
                "detail": (
                    "Cannot delete a release with "
                    "associated campaigns."
                )
            })

        if OrderItem.objects.filter(
            release_format__release=instance
        ).exists():
            raise ValidationError({
                "detail": (
                    "Cannot delete a release with "
                    "associated order items."
                )
            })

        instance.delete()


class ReleaseFormatViewSet(viewsets.ModelViewSet):
    serializer_class = ReleaseFormatSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        queryset = ReleaseFormat.objects.filter(
            release__label__memberships__user=self.request.user
        ).distinct()

        release_id = parse_filter_id(
            self.request, "release"
        )

        label_id = parse_filter_id(
            self.request, "label"
        )

        if release_id is not None:
            queryset = queryset.filter(
                release_id=release_id
            )

        if label_id is not None:
            queryset = queryset.filter(
                release__label_id=label_id
            )

        return queryset.order_by("id")

    @transaction.atomic
    def perform_destroy(self, instance):
        if instance.order_items.exists():
            raise ValidationError({
                "detail": (
                    "Cannot delete a release format "
                    "with associated order items."
                )
            })

        instance.delete()


class TrackViewSet(viewsets.ModelViewSet):
    serializer_class = TrackSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        queryset = Track.objects.filter(
            release__label__memberships__user=self.request.user
        ).distinct()

        release_id = self.request.query_params.get("release")

        if release_id is not None:
            if (
                not release_id.isascii()
                or not release_id.isdecimal()
                or len(release_id) > 19
            ):
                raise ValidationError({
                    "release": "Invalid release ID."
                })

            release_id = int(release_id)

            if not 1 <= release_id <= 9223372036854775807:
                raise ValidationError({
                    "release": "Invalid release ID."
                })

            queryset = queryset.filter(
                release_id=release_id
            )

        return queryset.order_by("position", "id")
    



class ContactViewSet(viewsets.ModelViewSet):
    serializer_class = ContactSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        queryset = Contact.objects.filter(
            label__memberships__user=self.request.user
        ).distinct()

        label_id = parse_filter_id(
            self.request, "label"
        )

        if label_id is not None:
            queryset = queryset.filter(
                label_id=label_id
            )

        return queryset.order_by("id")

    @transaction.atomic
    def perform_destroy(self, instance):
        if instance.orders.exists():
            raise ValidationError({
                "detail": (
                    "Cannot delete a contact with "
                    "associated orders."
                )
            })

        instance.delete()



class OrderViewSet(viewsets.ModelViewSet):
    serializer_class = OrderSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        queryset = Order.objects.filter(
            label__memberships__user=self.request.user
        ).distinct()

        label_id = self.request.query_params.get("label")

        if label_id is not None:
            if not label_id.isascii() or not label_id.isdecimal():
                raise ValidationError({
                    "label": "Invalid label ID."
                })

            queryset = queryset.filter(label_id=label_id)

        return queryset


    @transaction.atomic
    def perform_destroy(self, instance):
        if instance.status not in {"draft", "pending", "cancelled"}:
            raise ValidationError({
                "detail": (
                    "Cannot delete a paid, shipped "
                    "or completed order."
                )
            })

        if instance.transactions.exists():
            raise ValidationError({
                "detail": (
                    "Cannot delete an order with "
                    "associated financial transactions."
                )
            })

        instance.delete()


LOCKED_ORDER_STATUSES = {
    "paid",
    "shipped",
    "completed",
    "cancelled",
}

class OrderItemViewSet(viewsets.ModelViewSet):
    serializer_class = OrderItemSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        queryset = OrderItem.objects.filter(
            order__label__memberships__user=self.request.user
        ).distinct()

        order_id = parse_filter_id(
            self.request, "order"
        )

        if order_id is not None:
            queryset = queryset.filter(
                order_id=order_id
            )

        return queryset.order_by("id")
    

    def perform_create(self, serializer):
        order = serializer.validated_data["order"]

        if order.status in LOCKED_ORDER_STATUSES:
            raise ValidationError({
                "order": (
                    "Cannot add items to an order "
                    "with a locked status."
                )
            })

        serializer.save()

    def perform_update(self, serializer):
        order = serializer.instance.order

        if order.status in LOCKED_ORDER_STATUSES:
            raise ValidationError({
                "order": (
                    "Cannot modify items of an order "
                    "with a locked status."
                )
            })

        serializer.save()

    def perform_destroy(self, instance):
        if instance.order.status in LOCKED_ORDER_STATUSES:
            raise ValidationError({
                "order": (
                    "Cannot delete items from an order "
                    "with a locked status."
                )
            })

        instance.delete()