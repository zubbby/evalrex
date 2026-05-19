from django.contrib import admin
from .models import SiteConfiguration, MarketingContent, PaymentMethodConfig


@admin.register(SiteConfiguration)
class SiteConfigurationAdmin(admin.ModelAdmin):
    list_display = ['site_name', 'site_domain', 'support_email', 'maintenance_mode', 'updated_at']
    
    fieldsets = (
        ('Site Identity', {
            'fields': ('site_name', 'site_tagline', 'site_domain')
        }),
        ('Brand Colors', {
            'fields': ('primary_color', 'secondary_color', 'accent_color', 'dark_color', 'light_color')
        }),
        ('Contact Information', {
            'fields': ('support_email', 'support_phone', 'support_address')
        }),
        ('Social Links', {
            'fields': ('facebook_url', 'twitter_url', 'linkedin_url', 'instagram_url')
        }),
        ('Email Configuration', {
            'fields': ('email_sender_name', 'email_footer_text')
        }),
        ('Feature Flags', {
            'fields': ('enable_registration', 'enable_deposits', 'enable_withdrawals', 'enable_referrals', 'maintenance_mode')
        }),
        ('Marketing Content', {
            'fields': ('hero_headline', 'hero_subheadline', 'cta_primary_text', 'cta_secondary_text')
        }),
        ('Financial Settings', {
            'fields': ('minimum_deposit', 'minimum_withdrawal', 'withdrawal_processing_days')
        }),
        ('Error Messages', {
            'fields': ('generic_error_message', 'deposit_pending_message')
        }),
    )
    
    def has_delete_permission(self, request, obj=None):
        return False


@admin.register(MarketingContent)
class MarketingContentAdmin(admin.ModelAdmin):
    list_display = ['section', 'title', 'order', 'is_active', 'created_at']
    list_filter = ['section', 'is_active']
    search_fields = ['title', 'content']
    list_editable = ['order', 'is_active']


@admin.register(PaymentMethodConfig)
class PaymentMethodConfigAdmin(admin.ModelAdmin):
    list_display = ['display_name', 'method', 'network', 'is_active', 'sort_order', 'updated_at']
    list_filter = ['method', 'is_active', 'network']
    list_editable = ['sort_order', 'is_active']
    
    fieldsets = (
        ('Method Information', {
            'fields': ('method', 'display_name', 'network', 'sort_order', 'is_active')
        }),
        ('Crypto Payment Details', {
            'fields': ('address', 'qr_code'),
            'description': 'Fill these for cryptocurrency methods (USDT, BTC, ETH)'
        }),
        ('Bank Payment Details', {
            'fields': ('bank_name', 'account_name', 'account_number', 'swift_code', 'routing_number'),
            'description': 'Fill these for Bank Transfer method'
        }),
        ('User Instructions', {
            'fields': ('instructions', 'warning_message')
        }),
        ('Amount Limits', {
            'fields': ('min_amount', 'max_amount'),
            'description': 'Optional: Set min/max amounts for this method'
        }),
    )
