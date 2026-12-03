from django.urls import include, path
from rest_framework.routers import DefaultRouter

from .views import (
    TransactionViewSet,
    EconomicsSumamryView,
    ReleaseEconomicsSummaryView,
    FinancialSummaryView,
    FinancialTimelineView,
    SalesChannelViewSet,
)


router = DefaultRouter()

router.register(
    r"transactions",
    TransactionViewSet,
    basename="transaction",
)


router.register(
    r"sales-channels",
    SalesChannelViewSet,
    basename="sales-channel",
)

urlpatterns = [
    path("", include(router.urls)),
    path(
        "economics/summary/",
        EconomicsSumamryView.as_view(),
        name="economic-summary",
    ),
    path(
        "economics/releases/<int:release_id>/summary/",
        ReleaseEconomicsSummaryView.as_view(),
        name="release-economics-summary",
    ),
    path(
        "reports/financial-summary/",
        FinancialSummaryView.as_view(),
        name="financial-summary",
    ),
    path(
        "reports/financial-timeline/",
        FinancialTimelineView.as_view(),
        name="financial-timeline",
    ),
]