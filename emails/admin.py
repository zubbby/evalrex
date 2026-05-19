from django.contrib import admin
from .models import EmailTemplate, EmailLog


@admin.register(EmailTemplate)
class EmailTemplateAdmin(admin.ModelAdmin):
    list_display = ['template_key', 'subject', 'is_active', 'updated_at']
    list_filter = ['is_active', 'template_key']
    search_fields = ['subject', 'body_html']


@admin.register(EmailLog)
class EmailLogAdmin(admin.ModelAdmin):
    list_display = ['recipient', 'subject', 'status', 'template', 'sent_at', 'created_at']
    list_filter = ['status', 'created_at']
    search_fields = ['recipient', 'subject']
    date_hierarchy = 'created_at'
    readonly_fields = ['created_at']
