from rest_framework import serializers
from .models import Label, Membership, Release, ReleaseFormat, Track, Contact, Order, OrderItem, OrderStatus
from django.db import transaction

from collections import defaultdict
from decimal import Decimal
from datetime import timedelta

from django.db.models import F



class LabelSerializer(serializers.ModelSerializer):
    class Meta:
        model = Label
        fields = [
            "id",
            "name",
            "description",
            "website",
            "country",
            "currency",
            "created_at",
            "updated_at",
        ]
        read_only_fields = [
            "id",
            "created_at",
            "updated_at",
        ]


    def validate_currency(self, value):
        value = value.strip().upper()

        if len(value) != 3 or not value.isalpha():
            raise serializers.ValidationError(
                "Currency must be a 3-letter ISO code."
            )

        return value



class MembershipSerializer(serializers.ModelSerializer):

    class Meta:
        model = Membership
        fields = '__all__'


class ReleaseSerializer(serializers.ModelSerializer):

    total_cost = serializers.SerializerMethodField()
    cost_breakdown = serializers.SerializerMethodField()

    class Meta:
        model = Release
        fields = '__all__'

    def validate_label(self, value):
        if not Membership.objects.filter(
            user=self.context["request"].user,
            label=value,
        ).exists():
            raise serializers.ValidationError(
                "You do not have access to this label."
            )

        if self.instance and value.pk != self.instance.label_id:
            raise serializers.ValidationError(
                "An existing release cannot be moved to another label."
            )

        return value


    def get_total_cost(self, obj):
        expenses = obj.transactions.filter(
            transaction_type="expense"
        )

        totals = {}
        for transaction in expenses:
            currency = transaction.currency

            if currency not in totals:
                totals[currency] = 0

            totals[currency] += transaction.amount

        return totals 


    def get_cost_breakdown(self, obj):
        expenses = obj.transactions.filter(
        transaction_type="expense"
        )
        breakdown = {}


        for transaction in expenses:
            category = transaction.category
            currency = transaction.currency

            if category not in breakdown:
                breakdown[category] = {}

            if currency not in breakdown[category]:
                breakdown[category][currency] = 0

            breakdown[category][currency] += transaction.amount     

        return breakdown 


class ReleaseFormatSerializer(serializers.ModelSerializer):

    class Meta:
        model = ReleaseFormat
        fields = "__all__"

    def validate_release(self, value):
        if not Membership.objects.filter(
            user=self.context["request"].user,
            label=value.label,
        ).exists():
            raise serializers.ValidationError(
                "You do not have access to this release."
            )

        if self.instance and value.pk != self.instance.release_id:
            raise serializers.ValidationError(
                "An existing format cannot be moved to another release."
            )

        return value

    def validate_quantity_produced(self, value):
        if value < 0:
            raise serializers.ValidationError(
                "Quantity produced cannot be negative."
            )

        return value

    def validate_stock_quantity(self, value):
        if value < 0:
            raise serializers.ValidationError(
                "Stock quantity cannot be negative."
            )

        return value

    def validate_price(self, value):
        if value < 0:
            raise serializers.ValidationError(
                "Price cannot be negative."
            )

        return value

    def validate_cost(self, value):
        if value < 0:
            raise serializers.ValidationError(
                "Cost cannot be negative."
            )

        return value

    def validate_cost_currency(self, value):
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


class TrackSerializer(serializers.ModelSerializer):

    class Meta:
        model = Track
        fields = "__all__"

    def validate_release(self, value):
        if not Membership.objects.filter(
            user=self.context["request"].user,
            label=value.label,
        ).exists():
            raise serializers.ValidationError(
                "You do not have access to this release."
            )

        if self.instance and value.pk != self.instance.release_id:
            raise serializers.ValidationError(
                "An existing track cannot be moved to another release."
            )

        return value

    def validate_position(self, value):
        if value < 1:
            raise serializers.ValidationError(
                "Track position must be at least 1."
            )

        return value

    def validate_duration(self, value):
        if value is not None and value < timedelta(0):
            raise serializers.ValidationError(
                "Track duration cannot be negative."
            )

        return value



class ContactSerializer(serializers.ModelSerializer):

    class Meta:
        model = Contact
        fields = (
            "id",
            "label",
            "name",
            "email",
            "website",
            "notes",
            "contact_type",
        )

        read_only_fields = ("id",)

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
                "The label of an existing contact cannot be changed."
            )

        return value



class OrderSerializer(serializers.ModelSerializer):
    class Meta:
        model = Order
        fields = '__all__'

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
                "The order's label cannot be changed."
            )

        return value

    
    def validate(self, attrs):
        instance = self.instance

        label = attrs.get(
            "label",
            instance.label if instance else None,
        )

        contact = attrs.get(
            "contact",
            instance.contact if instance else None,
        )

        sales_channel = attrs.get(
            "sales_channel",
            instance.sales_channel if instance else None,
        )

        if contact and contact.label_id != label.pk:
            raise serializers.ValidationError({
                "contact": (
                    "This contact does not belong to this label."
                )
            })

        if sales_channel and sales_channel.label_id != label.pk:
            raise serializers.ValidationError({
                "sales_channel": (
                    "This sales channel does not belong to this label."
                )
            })

        if instance and instance.status in {
            OrderStatus.PAID,
            OrderStatus.SHIPPED,
            OrderStatus.COMPLETED,
        }:
            protected_fields = [
                "label",
                "contact",
                "order_date",
                "currency",
                "sales_channel",
                "external_id",
            ]

            for field in protected_fields:
                if field in attrs:
                    current_value = getattr(instance, field)
                    new_value = attrs[field]

                    if current_value != new_value:
                        raise serializers.ValidationError({
                            field: (
                                "This field cannot be changed "
                                "after the order has been paid."
                            )
                        })

        return attrs
    
    def update(self, instance, validated_data):
        from apps.economics.models import Transaction

        new_status = validated_data.get("status", instance.status)

        # Zwykłe aktualizacje obsługujemy bez księgowania sprzedaży.
        if new_status != "paid":
            return super().update(instance, validated_data)

        # Cały proces płatności musi być atomowy.
        with transaction.atomic():

            # Pobieramy aktualny Order i blokujemy go na czas operacji.
            order = Order.objects.select_for_update().get(
                pk=instance.pk
            )

            # Zamówienie już opłacone - bez ponownego księgowania.
            if order.status == "paid":
                return super().update(order, validated_data)

            # Zachowujemy dotychczasowe zabezpieczenie przed
            # ponownym odjęciem towaru i zaksięgowaniem sprzedaży.
            if order.status != OrderStatus.PENDING:
                raise serializers.ValidationError({
                    "status": (
                        "Only pending orders can be paid."
                    )
                })

            sale_exists = Transaction.objects.filter(
                order=order,
                transaction_type="income",
                category="sales",
            ).exists()

            if sale_exists:
                raise serializers.ValidationError({
                    "status": (
                        "A sales transaction already exists "
                        "for this unpaid order."
                    )
                })

            items = list(order.items.all())

            if not items:
                raise serializers.ValidationError({
                    "items": (
                        "Order must contain at least one item "
                        "before it can be paid."
                    )
                })

            required_stock = defaultdict(int)
            total_amount = Decimal("0.00")

            for item in items:
                if item.release_format_id is None:
                    raise serializers.ValidationError({
                        "stock": "Order item has no assigned release format."
                    })

                required_stock[item.release_format_id] += item.quantity
                total_amount += item.quantity * item.unit_price

            # Blokujemy formaty w stałej kolejności, aby ograniczyć
            # ryzyko zakleszczeń przy równoczesnych zamówieniach.
            formats = {
                release_format.pk: release_format
                for release_format in ReleaseFormat.objects
                    .select_for_update()
                    .filter(pk__in=required_stock.keys())
                    .order_by("pk")
            }

            # Kontrola całkowitego zapotrzebowania.
            for format_id, quantity in required_stock.items():
                release_format = formats.get(format_id)

                if release_format is None:
                    raise serializers.ValidationError({
                        "stock": "Release format no longer exists."
                    })

                if release_format.stock_quantity < quantity:
                    raise serializers.ValidationError({
                        "stock": (
                            f"Not enough stock for {release_format}. "
                            f"Available: {release_format.stock_quantity}, "
                            f"required: {quantity}."
                        )
                    })

            # Atomowe odejmowanie z dodatkowym warunkiem dostępności.
            for format_id, quantity in required_stock.items():
                updated = ReleaseFormat.objects.filter(
                    pk=format_id,
                    stock_quantity__gte=quantity,
                ).update(
                    stock_quantity=F("stock_quantity") - quantity
                )

                if updated != 1:
                    raise serializers.ValidationError({
                        "stock": (
                            "Stock changed during payment processing. "
                            "Please try again."
                        )
                    })

            # Zmieniamy status zamówienia.
            order = super().update(order, validated_data)

            # Tworzymy przychód tylko po udanym odjęciu towaru.
            Transaction.objects.create(
                label=order.label,
                order=order,
                transaction_type="income",
                category="sales",
                amount=total_amount,
                currency=order.currency,
                date=order.order_date,
                description=f"Sale from order #{order.id}",
            )

            return order

    def validate_status(self, value):
        if self.instance is None:
            if value not in {
                OrderStatus.DRAFT,
                OrderStatus.PENDING,
            }:
                raise serializers.ValidationError(
                    "New orders must start as draft or pending."
                )
            return value

        current_status = self.instance.status

        if value == current_status:
            return value

        allowed_transitions = {
            OrderStatus.DRAFT: {
                OrderStatus.PENDING,
                OrderStatus.CANCELLED,
            },
            OrderStatus.PENDING: {
                OrderStatus.PAID,
                OrderStatus.CANCELLED,
            },
            OrderStatus.PAID: {
                OrderStatus.SHIPPED,
            },
            OrderStatus.SHIPPED: {
                OrderStatus.COMPLETED,
            },
            OrderStatus.COMPLETED: set(),
            OrderStatus.CANCELLED: set(),
        }

        if value not in allowed_transitions.get(current_status, set()):
            raise serializers.ValidationError(
                f"Cannot change order status from "
                f"'{current_status}' to '{value}'."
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



class OrderItemSerializer(serializers.ModelSerializer):

    class Meta:
        model = OrderItem
        fields = "__all__"
        extra_kwargs = {
            "unit_price": {"required": False},
        }

    def validate_order(self, value):
        if not Membership.objects.filter(
            user=self.context["request"].user,
            label=value.label,
        ).exists():
            raise serializers.ValidationError(
                "You do not have access to this order."
            )

        if self.instance and self.instance.order_id != value.pk:
            raise serializers.ValidationError(
                "An order item cannot be moved to another order."
            )

        return value

    def validate_quantity(self, value):
        if value < 1:
            raise serializers.ValidationError(
                "Quantity must be greater than zero."
            )

        return value

    def validate_unit_price(self, value):
        if value < 0:
            raise serializers.ValidationError(
                "Unit price cannot be negative."
            )

        return value

    def validate(self, attrs):
        instance = self.instance

        order = attrs.get(
            "order",
            instance.order if instance else None,
        )

        release_format = attrs.get(
            "release_format",
            instance.release_format if instance else None,
        )

        if order and release_format:
            if release_format.release.label_id != order.label_id:
                raise serializers.ValidationError({
                    "release_format": (
                        "This release format does not belong "
                        "to this order's label."
                    )
                })

        if instance is None:
            if release_format is None and "unit_price" not in attrs:
                raise serializers.ValidationError({
                    "unit_price": (
                        "Unit price is required when no "
                        "release format is assigned."
                    )
                })

        return attrs

    def create(self, validated_data):
        if "unit_price" not in validated_data:
            release_format = validated_data["release_format"]
            validated_data["unit_price"] = release_format.price

        return super().create(validated_data)