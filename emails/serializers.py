from rest_framework import serializers
from .models import EmailTemplate, EmailLog


class EmailTemplateSerializer(serializers.ModelSerializer):
    """Serializer for email templates."""
    
    class Meta:
        model = EmailTemplate
        fields = [
            'id', 'template_key', 'subject', 'body_html', 'body_text',
            'variables_help', 'is_active', 'updated_at'
        ]


class EmailLogSerializer(serializers.ModelSerializer):
    """Serializer for email logs."""
    template_key = serializers.CharField(source='template.template_key', read_only=True)
    
    class Meta:
        model = EmailLog
        fields = [
            'id', 'recipient', 'subject', 'status',
            'template_key', 'sent_at', 'created_at'
        ]
