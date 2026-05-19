from rest_framework import generics, permissions, status
from rest_framework.response import Response
from rest_framework.views import APIView
from .models import SiteConfiguration, MarketingContent, PaymentMethodConfig
from .serializers import SiteConfigurationSerializer, MarketingContentSerializer, PaymentMethodConfigSerializer


class SiteConfigurationView(APIView):
    """Get site configuration."""
    permission_classes = [permissions.AllowAny]
    
    def get(self, request):
        config = SiteConfiguration.get_config()
        serializer = SiteConfigurationSerializer(config)
        return Response(serializer.data)


class MarketingContentListView(generics.ListAPIView):
    """List marketing content by section."""
    permission_classes = [permissions.AllowAny]
    serializer_class = MarketingContentSerializer
    
    def get_queryset(self):
        queryset = MarketingContent.objects.filter(is_active=True)
        section = self.request.query_params.get('section')
        if section:
            queryset = queryset.filter(section=section)
        return queryset


class PublicSiteInfoView(APIView):
    """Get public site information for frontend."""
    permission_classes = [permissions.AllowAny]
    
    def get(self, request):
        config = SiteConfiguration.get_config()
        
        data = {
            'site_name': config.site_name,
            'site_tagline': config.site_tagline,
            'site_domain': config.site_domain,
            'colors': {
                'primary': config.primary_color,
                'secondary': config.secondary_color,
                'accent': config.accent_color,
                'dark': config.dark_color,
                'light': config.light_color,
            },
            'contact': {
                'support_email': config.support_email,
                'support_phone': config.support_phone,
                'support_address': config.support_address,
            },
            'social': {
                'facebook': config.facebook_url,
                'twitter': config.twitter_url,
                'linkedin': config.linkedin_url,
                'instagram': config.instagram_url,
            },
            'features': {
                'enable_registration': config.enable_registration,
                'enable_deposits': config.enable_deposits,
                'enable_withdrawals': config.enable_withdrawals,
                'enable_referrals': config.enable_referrals,
                'maintenance_mode': config.maintenance_mode,
            },
            'marketing': {
                'hero_headline': config.hero_headline,
                'hero_subheadline': config.hero_subheadline,
                'cta_primary_text': config.cta_primary_text,
                'cta_secondary_text': config.cta_secondary_text,
            },
            'financial': {
                'minimum_deposit': str(config.minimum_deposit),
                'minimum_withdrawal': str(config.minimum_withdrawal),
                'withdrawal_processing_days': config.withdrawal_processing_days,
            }
        }
        
        return Response(data)


class PaymentMethodConfigListView(generics.ListAPIView):
    """List active payment method configurations for users."""
    permission_classes = [permissions.AllowAny]
    serializer_class = PaymentMethodConfigSerializer
    
    def get_queryset(self):
        return PaymentMethodConfig.objects.filter(is_active=True).order_by('sort_order')
