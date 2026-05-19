from django.urls import path
from .views import (
    WithdrawalListView, WithdrawalDetailView, CreateWithdrawalView,
    PendingWithdrawalsListView, ApproveWithdrawalView, RejectWithdrawalView,
    CompleteWithdrawalView
)

urlpatterns = [
    # User endpoints
    path('withdrawals/', WithdrawalListView.as_view(), name='withdrawal-list'),
    path('withdrawals/create/', CreateWithdrawalView.as_view(), name='withdrawal-create'),
    path('withdrawals/<int:pk>/', WithdrawalDetailView.as_view(), name='withdrawal-detail'),
    
    # Admin endpoints
    path('admin/withdrawals/pending/', PendingWithdrawalsListView.as_view(), name='admin-withdrawals-pending'),
    path('admin/withdrawals/<int:pk>/approve/', ApproveWithdrawalView.as_view(), name='admin-withdrawal-approve'),
    path('admin/withdrawals/<int:pk>/reject/', RejectWithdrawalView.as_view(), name='admin-withdrawal-reject'),
    path('admin/withdrawals/<int:pk>/complete/', CompleteWithdrawalView.as_view(), name='admin-withdrawal-complete'),
]
