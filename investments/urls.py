from django.urls import path
from .views import (
    InvestmentPlanListView, InvestmentPlanDetailView,
    InvestmentListView, InvestmentDetailView, CreateInvestmentView,
    InvestmentPreviewView,
)

urlpatterns = [
    # Plans
    path('plans/', InvestmentPlanListView.as_view(), name='plan-list'),
    path('plans/<int:pk>/', InvestmentPlanDetailView.as_view(), name='plan-detail'),

    # Investments
    path('investments/', InvestmentListView.as_view(), name='investment-list'),
    path('investments/preview/', InvestmentPreviewView.as_view(), name='investment-preview'),
    path('investments/create/', CreateInvestmentView.as_view(), name='investment-create'),
    path('investments/<int:pk>/', InvestmentDetailView.as_view(), name='investment-detail'),
]
