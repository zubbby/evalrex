from rest_framework import serializers
from .models import SiteConfiguration, MarketingContent, PaymentMethodConfig


class SiteConfigurationSerializer(serializers.ModelSerializer):
    """Serializer for site configuration."""
    
    class Meta:
        model = SiteConfiguration
        fields = [
            'site_name', 'site_tagline', 'site_domain',
            'primary_color', 'secondary_color', 'accent_color', 'dark_color', 'light_color',
            'support_email', 'support_phone', 'support_address',
            'facebook_url', 'twitter_url', 'linkedin_url', 'instagram_url',
            'email_sender_name', 'email_footer_text',
            'enable_registration', 'enable_deposits', 'enable_withdrawals', 'enable_referrals', 'maintenance_mode',
            'hero_headline', 'hero_subheadline', 'cta_primary_text', 'cta_secondary_text',
            'generic_error_message', 'deposit_pending_message',
            'minimum_deposit', 'minimum_withdrawal', 'withdrawal_processing_days',
        ]


class MarketingContentSerializer(serializers.ModelSerializer):
    """Serializer for marketing content."""
    
    class Meta:
        model = MarketingContent
        fields = ['id', 'section', 'title', 'subtitle', 'content', 'icon', 'order', 'is_active']


class PaymentMethodConfigSerializer(serializers.ModelSerializer):
    """Serializer for payment method configuration."""
    payment_details = serializers.SerializerMethodField()
    
    class Meta:
        model = PaymentMethodConfig
        fields = [
            'method', 'display_name', 'network', 'payment_details',
            'instructions', 'warning_message', 'is_active',
            'min_amount', 'max_amount', 'sort_order'
        ]
    
    def get_payment_details(self, obj):
        details = dict(obj.get_payment_details())
        request = self.context.get('request')
        qr = details.get('qr_code_url')
        if qr and request:
            try:
                if not (str(qr).startswith('http://') or str(qr).startswith('https://')):
                    details['qr_code_url'] = request.build_absolute_uri(qr)
            except Exception:
                pass
        return details
