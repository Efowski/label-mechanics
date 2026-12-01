from django.shortcuts import render
from rest_framework import viewsets
from rest_framework.permissions import IsAuthenticated
from rest_framework.exceptions import ValidationError

from .serializer import CampaignSerializer, CampaignMetricSerializer, CoverageSerializer
from .models import Campaign, CampaignMetric, Coverage


class CampaignViewSet(viewsets.ModelViewSet):
    serializer_class = CampaignSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        queryset = Campaign.objects.filter(
            release__label__memberships__user=self.request.user
        ).distinct()

        label_id = self.request.query_params.get("label")

        if label_id is not None:
            if not label_id.isascii() or not label_id.isdecimal():
                raise ValidationError({
                    "label": "Invalid label ID."
                })

            queryset = queryset.filter(
                release__label_id=label_id
            )

        return queryset


    
    
class CampaignMetricViewset(viewsets.ModelViewSet):
    serializer_class = CampaignMetricSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        return CampaignMetric.objects.filter(campaign__release__label__memberships__user=self.request.user).distinct()


class CoverageViewset(viewsets.ModelViewSet):
    serializer_class = CoverageSerializer
    permission_classes = [IsAuthenticated]


    def get_queryset(self):
        return Coverage.objects.filter(campaign__release__label__memberships__user=self.request.user).distinct()