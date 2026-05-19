from django.urls import path
from .views import (
    SiteConfigurationView,
    MarketingContentListView,
    PublicSiteInfoView,
    PaymentMethodConfigListView
)

urlpatterns = [
    path('config/', SiteConfigurationView.as_view(), name='site-config'),
    path('marketing/', MarketingContentListView.as_view(), name='marketing-content'),
    path('public-info/', PublicSiteInfoView.as_view(), name='public-info'),
    path('payment-methods/', PaymentMethodConfigListView.as_view(), name='payment-methods'),
]
