from django.urls import path
from .views import (
    DepositListView, DepositDetailView, CreateDepositView,
    UserPendingDepositsView,
    PendingDepositsListView, ApproveDepositView, RejectDepositView
)

urlpatterns = [
    # User endpoints
    path('deposits/', DepositListView.as_view(), name='deposit-list'),
    path('deposits/pending/', UserPendingDepositsView.as_view(), name='user-deposits-pending'),
    path('deposits/create/', CreateDepositView.as_view(), name='deposit-create'),
    path('deposits/<int:pk>/', DepositDetailView.as_view(), name='deposit-detail'),
    
    # Admin endpoints
    path('admin/deposits/pending/', PendingDepositsListView.as_view(), name='admin-deposits-pending'),
    path('admin/deposits/<int:pk>/approve/', ApproveDepositView.as_view(), name='admin-deposit-approve'),
    path('admin/deposits/<int:pk>/reject/', RejectDepositView.as_view(), name='admin-deposit-reject'),
]
