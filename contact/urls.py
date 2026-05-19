from django.urls import path
from .views import (
    CreateContactMessageView,
    ContactMessageListView,
    ContactMessageDetailView
)

urlpatterns = [
    # Public endpoint
    path('contact/', CreateContactMessageView.as_view(), name='contact-create'),
    
    # Admin endpoints
    path('admin/contact-messages/', ContactMessageListView.as_view(), name='admin-contact-list'),
    path('admin/contact-messages/<int:pk>/', ContactMessageDetailView.as_view(), name='admin-contact-detail'),
]
