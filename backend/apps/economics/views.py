from decimal import Decimal
from django.db.models import Sum, F, DecimalField, ExpressionWrapper
from django.shortcuts import get_object_or_404
from django.utils.dateparse import parse_date
from datetime import date

from django.db.models.functions import TruncMonth
from django.db import transaction
from django.db.models.deletion import ProtectedError
from django.utils import timezone


from rest_framework import viewsets
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import status
from rest_framework.permissions import IsAuthenticated
from rest_framework.exceptions import ValidationError

from .models import Transaction, TransactionType, TransactionCategory, SalesChannel
from .serializer import TransactionSerializer, SalesChannelSerializer
from apps.core.models import Membership, Release, OrderItem, OrderStatus


def parse_report_date(value, field_name):
    if not value:
        return None

    try:
        parsed = parse_date(value)
    except ValueError:
        parsed = None

    if parsed is None:
        raise ValidationError({
            field_name: "Invalid date format. Use YYYY-MM-DD."
        })

    return parsed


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


class TransactionViewSet(viewsets.ModelViewSet):
    serializer_class = TransactionSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        queryset = Transaction.objects.filter(
            label__memberships__user=self.request.user
        ).distinct()

        label = parse_filter_id(self.request, "label")
        release = parse_filter_id(self.request, "release")
        campaign = parse_filter_id(self.request, "campaign")
        order = parse_filter_id(self.request, "order")

        transaction_type = self.request.query_params.get(
            "transaction_type"
        )

        category = self.request.query_params.get("category")
        currency = self.request.query_params.get("currency")

        date_from = parse_report_date(
            self.request.query_params.get("date_from"),
            "date_from",
        )

        date_to = parse_report_date(
            self.request.query_params.get("date_to"),
            "date_to",
        )

        if date_from and date_to and date_from > date_to:
            raise ValidationError({
                "date": "date_from cannot be later than date_to."
            })

        if label is not None:
            queryset = queryset.filter(label_id=label)

        if release is not None:
            queryset = queryset.filter(release_id=release)

        if campaign is not None:
            queryset = queryset.filter(campaign_id=campaign)

        if order is not None:
            queryset = queryset.filter(order_id=order)

        if date_from:
            queryset = queryset.filter(date__gte=date_from)

        if date_to:
            queryset = queryset.filter(date__lte=date_to)

        if transaction_type is not None:
            if transaction_type not in TransactionType.values:
                raise ValidationError({
                    "transaction_type": "Invalid transaction type."
                })

            queryset = queryset.filter(
                transaction_type=transaction_type
            )

        if category is not None:
            if category not in TransactionCategory.values:
                raise ValidationError({
                    "category": "Invalid transaction category."
                })

            queryset = queryset.filter(category=category)

        if currency is not None:
            currency = currency.strip().upper()

            if (
                len(currency) != 3
                or not currency.isascii()
                or not currency.isalpha()
            ):
                raise ValidationError({
                    "currency": "Currency must be a 3-letter ISO code."
                })

            queryset = queryset.filter(
                currency__iexact=currency
            )

        return queryset.order_by("-date", "-id")


    @transaction.atomic
    def perform_destroy(self, instance):
        if instance.is_order_sale:
            raise ValidationError({
                "detail": (
                    "Automatically recorded order sales "
                    "cannot be deleted."
                )
            })

        instance.delete()


class EconomicsSumamryView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        label_id = request.query_params.get('label')
        if not label_id:
            return Response({"detail": "Label parameter is required."}, status=status.HTTP_400_BAD_REQUEST,)


        if not Membership.objects.filter(user=request.user, label_id=label_id).exists():
            return Response({"detail": "You do not have access to this label."}, status=status.HTTP_403_FORBIDDEN)

        transaction = Transaction.objects.filter(label_id=label_id)
        income = transaction.filter(transaction_type='income').aggregate(total=Sum('amount'))['total']
        expense = transaction.filter(transaction_type='expense').aggregate(total=Sum('amount'))['total']

        income = income or 0
        expense = expense or 0
        balance = income - expense

        return Response({
            'income': income, 
            'expense': expense, 
            'balance': balance,
        })

class ReleaseEconomicsSummaryView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request, release_id):
        release = get_object_or_404(Release.objects.filter(label__memberships__user=request.user), id=release_id)
        transactions = Transaction.objects.filter(
            label=release.label,
            release=release,
        )

        transaction_totals = (
            transactions
            .values("currency", "transaction_type")
            .annotate(total=Sum("amount"))
        )

        transaction_summary = {}

        for row in transaction_totals:
            currency = row["currency"]

            if currency not in transaction_summary:
                transaction_summary[currency] = {
                    "income": Decimal("0.00"),
                    "expenses": Decimal("0.00"),
                }

            if row["transaction_type"] == TransactionType.INCOME:
                transaction_summary[currency]["income"] = row["total"]

            elif row["transaction_type"] == TransactionType.EXPENSE:
                transaction_summary[currency]["expenses"] = row["total"]

        for values in transaction_summary.values():
            values["balance"] = values["income"] - values["expenses"]

        transaction_summary = {
            currency: {
                key: f"{value:.2f}"
                for key, value in values.items()
            }
            for currency, values in transaction_summary.items()
        }

        sales_queryset = (
            OrderItem.objects
            .filter(
                release_format__release=release,
                order__label=release.label,
                order__status__in=[
                    OrderStatus.PAID,
                    OrderStatus.SHIPPED,
                    OrderStatus.COMPLETED,
                ],
            )
            .annotate(
                line_total=ExpressionWrapper(
                    F("quantity") * F("unit_price"),
                    output_field=DecimalField(
                        max_digits=14,
                        decimal_places=2,
                    ),
                )
            )
            .values("order__currency")
            .annotate(total=Sum("line_total"))
        )

        sales = {
            row["order__currency"]: f'{row["total"]:.2f}'
            for row in sales_queryset
        }

        production_costs = {}
        formats_data = []

        for release_format in release.formats.all():
            currency = release_format.cost_currency
            cost = release_format.cost

            production_costs[currency] = (
                production_costs.get(currency, Decimal("0.00")) + cost
            )

            quantity = release_format.quantity_produced

            unit_cost = (
                cost / quantity
                if quantity > 0
                else None
            )

            formats_data.append({
                "format_id": release_format.id,
                "quantity_produced": quantity,
                "production_cost": f"{cost:.2f}",
                "currency": currency,
                "unit_cost": (
                    f"{unit_cost:.2f}"
                    if unit_cost is not None
                    else None
                ),
            })

        production_costs = {
            currency: f"{amount:.2f}"
            for currency, amount in production_costs.items()
        }

        additional_expenses_queryset = (
            Transaction.objects
            .filter(
                label=release.label,
                release=release,
                transaction_type=TransactionType.EXPENSE,
            )
            .exclude(
                category=TransactionCategory.MANUFACTURING
            )
            .values("currency")
            .annotate(total=Sum("amount"))
        )

        additional_expenses = {
            row["currency"]: f'{row["total"]:.2f}'
            for row in additional_expenses_queryset
        }

        other_income_queryset = (
            transactions
            .filter(
                transaction_type=TransactionType.INCOME,
            )
            .exclude(
                order__isnull=False,
                category=TransactionCategory.SALES,
            )
            .values("currency")
            .annotate(total=Sum("amount"))
        )

        other_income = {
            row["currency"]: f'{row["total"]:.2f}'
            for row in other_income_queryset
        }


        currencies = (
            set(sales)
            | set(production_costs)
            | set(additional_expenses)
            | set(other_income)
        )

        profitability = {}

        for currency in sorted(currencies):
            sales_revenue = Decimal(sales.get(currency, "0.00"))
            other_revenue = Decimal(other_income.get(currency, "0.00"))

            revenue = sales_revenue + other_revenue

            production = Decimal(
                production_costs.get(currency, "0.00")
            )

            additional = Decimal(
                additional_expenses.get(currency, "0.00")
            )

            total_cost = production + additional
            profit = revenue - total_cost

            roi = (
                (profit / total_cost) * Decimal("100")
                if total_cost > 0
                else None
            )

            profitability[currency] = {
                "revenue": f"{revenue:.2f}",
                "total_costs": f"{total_cost:.2f}",
                "profit": f"{profit:.2f}",
                "roi": f"{roi:.2f}" if roi is not None else None,
            }

        return Response({
            "release": release.id,
            "title": release.title,
            "transactions": transaction_summary,
            "sales": sales,
            "other_income": other_income,
            "production_costs": production_costs,
            "formats": formats_data,
            "additional_expenses": additional_expenses,
            "profitability": profitability,
        })

    



class FinancialSummaryView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        label_id = parse_filter_id(request, "label")

        if label_id is None:
            raise ValidationError({
                "label": "Label parameter is required."
            })

        if not Membership.objects.filter(
            user=request.user,
            label_id=label_id,
        ).exists():
            return Response(
                {"detail": "You do not have access to this label."},
                status=status.HTTP_403_FORBIDDEN,
            )

        date_from = request.query_params.get("date_from")
        date_to = request.query_params.get("date_to")

        date_from = parse_report_date(date_from, "date_from")
        date_to = parse_report_date(date_to, "date_to")

        if date_from and date_to and date_from > date_to:
            raise ValidationError({
                "date": "date_from cannot be later than date_to."
            })

        transactions = Transaction.objects.filter(label_id=label_id)

        if date_from:
            transactions = transactions.filter(date__gte=date_from)

        if date_to:
            transactions = transactions.filter(date__lte=date_to)

        totals = (transactions
            .values("currency", "transaction_type")
            .annotate(total=Sum("amount"))
            .order_by("currency", "transaction_type")
        )

        currencies = {}

        for row in totals:
            currency = row["currency"]

            if currency not in currencies:
                currencies[currency] = {
                    "income": Decimal("0.00"),
                    "expenses": Decimal("0.00"),
                    "balance": Decimal("0.00"),
                }

            if row["transaction_type"] == "income":
                currencies[currency]["income"] = row["total"]

            elif row["transaction_type"] == "expense":
                currencies[currency]["expenses"] = row["total"]

        for values in currencies.values():
            values["balance"] = (
                values["income"] - values["expenses"]
            )

        return Response({
            "label": int(label_id),
            "currencies": {
                currency: {
                    key: f"{value:.2f}"
                    for key, value in values.items()
                }
                for currency, values in currencies.items()
            },
        })



class FinancialTimelineView(APIView):
    permission_classes = [IsAuthenticated]

    MAX_MONTHS = 60

    def get(self, request):
        label_id = request.query_params.get("label")

        if not label_id:
            raise ValidationError({
                "label": "Label parameter is required."
            })

        if (
            not label_id.isascii()
            or not label_id.isdecimal()
            or len(label_id) > 19
        ):
            raise ValidationError({
                "label": "Invalid label ID."
            })

        label_id = int(label_id)

        if not 1 <= label_id <= 9223372036854775807:
            raise ValidationError({
                "label": "Invalid label ID."
            })

        if not Membership.objects.filter(
            user=request.user,
            label_id=label_id,
        ).exists():
            return Response(
                {"detail": "You do not have access to this label."},
                status=status.HTTP_403_FORBIDDEN,
            )

        date_from = parse_report_date(
            request.query_params.get("date_from"),
            "date_from",
        )

        date_to = parse_report_date(
            request.query_params.get("date_to"),
            "date_to",
        )

        if date_to is None:
            date_to = timezone.localdate()

        if date_from is None:
            month_index = (
                date_to.year * 12 + date_to.month - 1
            ) - 11

            year, month = divmod(month_index, 12)

            if year < 1:
                raise ValidationError({
                    "date_to": "Date is outside the supported range."
                })

            date_from = date(year, month + 1, 1)

        if date_from > date_to:
            raise ValidationError({
                "date": "date_from cannot be later than date_to."
            })

        month_count = (
            (date_to.year - date_from.year) * 12
            + date_to.month
            - date_from.month
            + 1
        )

        if month_count > self.MAX_MONTHS:
            raise ValidationError({
                "date": "Maximum report range is 60 months."
            })

        months = []

        start_month = (
            date_from.year * 12 + date_from.month - 1
        )

        for offset in range(month_count):
            year, month = divmod(start_month + offset, 12)
            months.append(f"{year:04d}-{month + 1:02d}")

        transactions = Transaction.objects.filter(
            label_id=label_id,
            date__gte=date_from,
            date__lte=date_to,
        )

        totals = (
            transactions
            .annotate(month=TruncMonth("date"))
            .values(
                "month",
                "currency",
                "transaction_type",
            )
            .annotate(total=Sum("amount"))
            .order_by(
                "currency",
                "month",
                "transaction_type",
            )
        )

        currencies = {}

        for row in totals:
            currency = row["currency"]
            month = row["month"].strftime("%Y-%m")

            if currency not in currencies:
                currencies[currency] = {
                    month_key: {
                        "income": Decimal("0.00"),
                        "expenses": Decimal("0.00"),
                    }
                    for month_key in months
                }

            if row["transaction_type"] == TransactionType.INCOME:
                currencies[currency][month]["income"] = row["total"]

            elif row["transaction_type"] == TransactionType.EXPENSE:
                currencies[currency][month]["expenses"] = row["total"]

        result = {}

        for currency, monthly_data in currencies.items():
            result[currency] = []

            for month in months:
                income = monthly_data[month]["income"]
                expenses = monthly_data[month]["expenses"]
                balance = income - expenses

                result[currency].append({
                    "month": month,
                    "income": f"{income:.2f}",
                    "expenses": f"{expenses:.2f}",
                    "balance": f"{balance:.2f}",
                })

        return Response({
            "label": label_id,
            "date_from": date_from.isoformat(),
            "date_to": date_to.isoformat(),
            "currencies": result,
        })


class SalesChannelViewSet(viewsets.ModelViewSet):
    serializer_class = SalesChannelSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        queryset = SalesChannel.objects.filter(
            label__memberships__user=self.request.user
        ).distinct()

        label_id = self.request.query_params.get("label")

        if label_id is not None:
            if (
                not label_id.isascii()
                or not label_id.isdecimal()
                or len(label_id) > 19
            ):
                raise ValidationError({
                    "label": "Invalid label ID."
                })

            label_id = int(label_id)

            if not 1 <= label_id <= 9223372036854775807:
                raise ValidationError({
                    "label": "Invalid label ID."
                })

            queryset = queryset.filter(
                label_id=label_id
            )

        return queryset.order_by("id")

    @transaction.atomic
    def perform_destroy(self, instance):
        if instance.orders.exists():
            raise ValidationError({
                "detail": (
                    "Cannot delete a sales channel "
                    "with associated orders."
                )
            })

        try:
            instance.delete()
        except ProtectedError:
            raise ValidationError({
                "detail": (
                    "Cannot delete a sales channel "
                    "with associated orders."
                )
            })