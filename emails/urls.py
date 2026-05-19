from django.urls import path
from .views import (
    EmailTemplateListView, EmailTemplateDetailView, EmailLogListView,
    VerifyEmailView, ResendVerificationView, UnsubscribeView,
    EmailPreferencesView
)

urlpatterns = [
    path('admin/email-templates/', EmailTemplateListView.as_view(), name='admin-email-template-list'),
    path('admin/email-templates/<int:pk>/', EmailTemplateDetailView.as_view(), name='admin-email-template-detail'),
    path('admin/email-logs/', EmailLogListView.as_view(), name='admin-email-log-list'),
    path('verify/', VerifyEmailView.as_view(), name='verify-email'),
    path('resend-verification/', ResendVerificationView.as_view(), name='resend-verification'),
    path('unsubscribe/', UnsubscribeView.as_view(), name='unsubscribe'),
    path('preferences/', EmailPreferencesView.as_view(), name='email-preferences'),
]
