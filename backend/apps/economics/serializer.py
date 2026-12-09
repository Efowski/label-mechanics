from rest_framework import serializers

from apps.core.models import Membership
from .models import Transaction, SalesChannel, TransactionType, TransactionCategory


class TransactionSerializer(serializers.ModelSerializer):
    is_order_sale = serializers.BooleanField(read_only=True)

    class Meta:
        model = Transaction
        fields = [
            "id",
            "label",
            "release",
            "campaign",
            "external_id",
            "order",
            "source",
            "transaction_type",
            "amount",
            "currency",
            "date",
            "description",
            "category",
            "is_order_sale",
        ]

        read_only_fields = [
            "id",
            "is_order_sale",
            "external_id",
            "source",
        ]

    def validate_label(self, value):
        if not Membership.objects.filter(
            user=self.context["request"].user,
            label=value,
        ).exists():
            raise serializers.ValidationError(
                "You do not have access to this label."
            )

        if self.instance and self.instance.label_id != value.pk:
            raise serializers.ValidationError(
                "The transaction's label cannot be changed."
            )

        return value

    def validate_amount(self, value):
        if value <= 0:
            raise serializers.ValidationError(
                "Amount must be greater than zero."
            )

        return value

    def validate_currency(self, value):
        value = value.strip().upper()

        if (
            len(value) != 3
            or not value.isascii()
            or not value.isalpha()
        ):
            raise serializers.ValidationError(
                "Currency must be a 3-letter ISO code."
            )

        return value

    def validate(self, attrs):
        instance = self.instance

        if instance and instance.is_order_sale:
            raise serializers.ValidationError({
                "detail": (
                    "Automatically recorded order sales "
                    "cannot be modified."
                )
            })

        label = attrs.get(
            "label",
            instance.label if instance else None,
        )

        release = attrs.get(
            "release",
            instance.release if instance else None,
        )

        campaign = attrs.get(
            "campaign",
            instance.campaign if instance else None,
        )

        order = attrs.get(
            "order",
            instance.order if instance else None,
        )

        transaction_type = attrs.get(
            "transaction_type",
            instance.transaction_type if instance else None,
        )

        category = attrs.get(
            "category",
            instance.category
            if instance
            else TransactionCategory.OTHER,
        )

        if label is None:
            raise serializers.ValidationError({
                "label": "A label is required."
            })

        if not Membership.objects.filter(
            user=self.context["request"].user,
            label=label,
        ).exists():
            raise serializers.ValidationError({
                "label": "You do not have access to this label."
            })

        if release and release.label_id != label.id:
            raise serializers.ValidationError({
                "release": (
                    "This release does not belong to this label."
                )
            })

        if campaign:
            if campaign.release.label_id != label.id:
                raise serializers.ValidationError({
                    "campaign": (
                        "This campaign does not belong to this label."
                    )
                })

            if release and campaign.release_id != release.id:
                raise serializers.ValidationError({
                    "campaign": (
                        "This campaign does not belong to this release."
                    )
                })

        if order and order.label_id != label.id:
            raise serializers.ValidationError({
                "order": (
                    "This order does not belong to this label."
                )
            })

        if (
            order is not None
            and transaction_type == TransactionType.INCOME
            and category == TransactionCategory.SALES
        ):
            raise serializers.ValidationError({
                "order": (
                    "Order sales are recorded automatically "
                    "when an order is paid."
                )
            })

        return attrs
    

class SalesChannelSerializer(serializers.ModelSerializer):

    class Meta:
        model = SalesChannel
        fields = ["id", "label", "name"]
        read_only_fields = ["id"]

    def validate_label(self, value):
        if not Membership.objects.filter(
            user=self.context["request"].user,
            label=value,
        ).exists():
            raise serializers.ValidationError(
                "You do not have access to this label."
            )

        if self.instance and self.instance.label_id != value.pk:
            raise serializers.ValidationError(
                "The sales channel's label cannot be changed."
            )

        return value

    def validate(self, attrs):
        instance = self.instance

        label = attrs.get(
            "label",
            instance.label if instance else None,
        )

        name = attrs.get(
            "name",
            instance.name if instance else None,
        )

        queryset = SalesChannel.objects.filter(
            label=label,
            name=name,
        )

        if instance:
            queryset = queryset.exclude(pk=instance.pk)

            if name != instance.name and instance.orders.exists():
                raise serializers.ValidationError({
                    "name": (
                        "Cannot change a sales channel "
                        "with associated orders."
                    )
                })

        if queryset.exists():
            raise serializers.ValidationError({
                "name": (
                    "This sales channel already exists "
                    "for this label."
                )
            })

        return attrs