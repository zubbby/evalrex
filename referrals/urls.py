from django.urls import path
from .views import ReferralListView, ReferralStatsView

urlpatterns = [
    path('referrals/', ReferralListView.as_view(), name='referral-list'),
    path('referrals/stats/', ReferralStatsView.as_view(), name='referral-stats'),
]
