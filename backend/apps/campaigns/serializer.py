from decimal import Decimal
from rest_framework import serializers

from apps.campaigns.models import Campaign, CampaignMetric, Coverage




class CampaignMetricSerializer(serializers.ModelSerializer):

    class Meta:
        model = CampaignMetric
        fields = (
            "id",
            "campaign",
            "metric_type",
            "value",
        )
        read_only_fields = ("id",)

    def validate_campaign(self, value):
        user = self.context["request"].user

        if not value.release.label.memberships.filter(
            user=user
        ).exists():
            raise serializers.ValidationError(
                "You do not have access to this campaign."
            )

        if self.instance and self.instance.campaign_id != value.pk:
            raise serializers.ValidationError(
                "The campaign of an existing metric cannot be changed."
            )

        return value

    def validate_value(self, value):
        if value < 0:
            raise serializers.ValidationError(
                "Metric value cannot be negative."
            )

        return value

    



class CoverageSerializer(serializers.ModelSerializer):
    url = serializers.URLField(
        required=False,
        allow_blank=True,
        max_length=200,
    )

    class Meta:
        model = Coverage
        fields = (
            "id",
            "campaign",
            "coverage_type",
            "publication",
            "title",
            "url",
            "published_at",
        )
        read_only_fields = ("id",)

    def validate_campaign(self, value):
        user = self.context["request"].user

        if not value.release.label.memberships.filter(
            user=user
        ).exists():
            raise serializers.ValidationError(
                "You do not have access to this campaign."
            )

        if self.instance and self.instance.campaign_id != value.pk:
            raise serializers.ValidationError(
                "The campaign of existing coverage cannot be changed."
            )

        return value

    def validate(self, attrs):
        instance = self.instance

        coverage_type = attrs.get(
            "coverage_type",
            instance.coverage_type if instance else None,
        )

        url = attrs.get(
            "url",
            instance.url if instance else "",
        )

        if (
            coverage_type == Coverage.CoverageType.ONLINE_REVIEW
            and not url
        ):
            raise serializers.ValidationError({
                "url": "A URL is required for an online review."
            })

        return attrs


class CampaignSerializer(serializers.ModelSerializer):
    total_cost = serializers.SerializerMethodField()
    metrics = CampaignMetricSerializer(many=True, read_only=True,)
    coverage = CoverageSerializer(many=True, read_only=True,)

    results_summary = serializers.SerializerMethodField()


    class Meta:
        model = Campaign
        fields = "__all__"

    def validate_release(self, value):
        user = self.context["request"].user
    
        if not value.label.memberships.filter(user=user).exists():
            raise serializers.ValidationError(
                        "You do not have access to this release."
                    )
    
        if self.instance and self.instance.release_id != value.pk:
            raise serializers.ValidationError(
                        "The release of an existing campaign cannot be changed."
                    )
    
        return value    

    def validate(self, attrs):
        instance = self.instance

        start_date = attrs.get(
            "start_date",
            instance.start_date if instance else None,
        )

        end_date = attrs.get(
            "end_date",
            instance.end_date if instance else None,
        )

        if start_date and end_date and end_date < start_date:
            raise serializers.ValidationError({
                "end_date": "End date cannot be earlier than start date."
            })

        return attrs

    def get_total_cost(self, obj):
        expenses = obj.transactions.filter(
            transaction_type="expense"
        )

        totals = {}

        for expense in expenses:
            currency = expense.currency.upper()

            totals[currency] = (
                totals.get(currency, Decimal("0.00"))
                + expense.amount
            )

        return totals


    
    def get_results_summary(self, obj):
        metrics = {
            metric.metric_type: metric.value
            for metric in obj.metrics.all()
        }

        costs = self.get_total_cost(obj)
        coverage_count = obj.coverage.count()

        summary = {
            "coverage_count": coverage_count,
        }

        if obj.campaign_type in (
            Campaign.CampaignType.SOCIAL,
            Campaign.CampaignType.PAID_ADS,
        ):
            views = metrics.get("views")
            reach = metrics.get("reach")
            clicks = metrics.get("clicks")

            clicks_per_100_views = None

            if views and clicks is not None:
                clicks_per_100_views = round(
                    (clicks / views) * 100,
                    2,
                )

            summary.update({
                "views": views,
                "reach": reach,
                "link_clicks": clicks,
                "clicks_per_100_views": clicks_per_100_views,
                "cpc": {},
                "cpm": {},
            })

            for currency, cost in costs.items():
                summary["cpc"][currency] = (
                    round(cost / clicks, 2)
                    if clicks
                    else None
                )

                summary["cpm"][currency] = (
                    round((cost / views) * 1000, 2)
                    if views
                    else None
                )

        elif obj.campaign_type == Campaign.CampaignType.OUTREACH:
            promos_sent = metrics.get("promos_sent")
            responses = metrics.get("responses")

            response_rate = None
            coverage_rate = None

            if promos_sent:
                coverage_rate = round(
                    (
                        Decimal(coverage_count)
                        / promos_sent
                    ) * 100,
                    2,
                )

                if responses is not None:
                    response_rate = round(
                        (responses / promos_sent) * 100,
                        2,
                    )

            summary.update({
                "promos_sent": promos_sent,
                "responses": responses,
                "response_rate": response_rate,
                "coverage_rate": coverage_rate,
                "cost_per_coverage": {},
                "cost_per_response": {},
            })

            for currency, cost in costs.items():
                summary["cost_per_coverage"][currency] = (
                    round(cost / coverage_count, 2)
                    if coverage_count
                    else None
                )

                summary["cost_per_response"][currency] = (
                    round(cost / responses, 2)
                    if responses
                    else None
                )

        return summary
