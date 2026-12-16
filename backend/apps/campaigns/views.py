from django.db import transaction
from rest_framework import viewsets
from rest_framework.permissions import IsAuthenticated
from rest_framework.exceptions import ValidationError

from apps.core.views import parse_filter_id

from .serializer import (
    CampaignSerializer,
    CampaignMetricSerializer,
    CoverageSerializer,
)

from .models import (
    Campaign,
    CampaignMetric,
    Coverage,
)


class CampaignViewSet(viewsets.ModelViewSet):
    serializer_class = CampaignSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        queryset = Campaign.objects.filter(
            release__label__memberships__user=self.request.user
        ).distinct()

        label_id = parse_filter_id(
            self.request, "label"
        )

        release_id = parse_filter_id(
            self.request, "release"
        )

        campaign_type = self.request.query_params.get(
            "campaign_type"
        )

        if label_id is not None:
            queryset = queryset.filter(
                release__label_id=label_id
            )

        if release_id is not None:
            queryset = queryset.filter(
                release_id=release_id
            )

        if campaign_type is not None:
            if campaign_type not in Campaign.CampaignType.values:
                raise ValidationError({
                    "campaign_type": "Invalid campaign type."
                })

            queryset = queryset.filter(
                campaign_type=campaign_type
            )

        return queryset.order_by("-start_date", "-id")

    @transaction.atomic
    def perform_destroy(self, instance):
        if instance.transactions.exists():
            raise ValidationError({
                "detail": (
                    "Cannot delete a campaign with "
                    "associated financial transactions."
                )
            })

        instance.delete()


class CampaignMetricViewset(viewsets.ModelViewSet):
    serializer_class = CampaignMetricSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        queryset = CampaignMetric.objects.filter(
            campaign__release__label__memberships__user=self.request.user
        ).distinct()

        label_id = parse_filter_id(
            self.request, "label"
        )

        campaign_id = parse_filter_id(
            self.request, "campaign"
        )

        metric_type = self.request.query_params.get(
            "metric_type"
        )

        if label_id is not None:
            queryset = queryset.filter(
                campaign__release__label_id=label_id
            )

        if campaign_id is not None:
            queryset = queryset.filter(
                campaign_id=campaign_id
            )

        if metric_type is not None:
            if metric_type not in CampaignMetric.MetricType.values:
                raise ValidationError({
                    "metric_type": "Invalid metric type."
                })

            queryset = queryset.filter(
                metric_type=metric_type
            )

        return queryset.order_by("metric_type", "id")


class CoverageViewset(viewsets.ModelViewSet):
    serializer_class = CoverageSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        queryset = Coverage.objects.filter(
            campaign__release__label__memberships__user=self.request.user
        ).distinct()

        label_id = parse_filter_id(
            self.request, "label"
        )

        campaign_id = parse_filter_id(
            self.request, "campaign"
        )

        coverage_type = self.request.query_params.get(
            "coverage_type"
        )

        if label_id is not None:
            queryset = queryset.filter(
                campaign__release__label_id=label_id
            )

        if campaign_id is not None:
            queryset = queryset.filter(
                campaign_id=campaign_id
            )

        if coverage_type is not None:
            if coverage_type not in Coverage.CoverageType.values:
                raise ValidationError({
                    "coverage_type": "Invalid coverage type."
                })

            queryset = queryset.filter(
                coverage_type=coverage_type
            )

        return queryset.order_by("-id")
