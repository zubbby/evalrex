from django.db import models
from django.core.validators import MinValueValidator, MaxValueValidator


class SiteConfiguration(models.Model):
    """Centralized site configuration for Algotrade platform."""
    
    # Site Identity
    site_name = models.CharField(max_length=100, default='Algotrade')
    site_tagline = models.CharField(max_length=255, default='Premium Investment Platform')
    site_domain = models.CharField(max_length=255, default='algotrade.com')
    
    # Brand Colors (Hex values)
    primary_color = models.CharField(max_length=7, default='#DC2626')
    secondary_color = models.CharField(max_length=7, default='#991B1B')
    accent_color = models.CharField(max_length=7, default='#FEE2E2')
    dark_color = models.CharField(max_length=7, default='#1F2937')
    light_color = models.CharField(max_length=7, default='#F9FAFB')
    
    # Contact Information
    support_email = models.EmailField(default='support@algotrade.com')
    support_phone = models.CharField(max_length=50, blank=True)
    support_address = models.TextField(blank=True)
    
    # Social Links
    facebook_url = models.URLField(blank=True)
    twitter_url = models.URLField(blank=True)
    linkedin_url = models.URLField(blank=True)
    instagram_url = models.URLField(blank=True)
    
    # Email Configuration
    email_sender_name = models.CharField(max_length=100, default='Algotrade Team')
    email_footer_text = models.TextField(
        default='Thank you for choosing Algotrade. This is an automated message. Please do not reply.'
    )
    
    # Feature Flags
    enable_registration = models.BooleanField(default=True)
    enable_deposits = models.BooleanField(default=True)
    enable_withdrawals = models.BooleanField(default=True)
    enable_referrals = models.BooleanField(default=True)
    maintenance_mode = models.BooleanField(default=False)
    
    # Marketing Content
    hero_headline = models.CharField(
        max_length=255, 
        default='Invest in Your Financial Future'
    )
    hero_subheadline = models.TextField(
        default='Premium investment plans with competitive returns. Start building wealth today.'
    )
    cta_primary_text = models.CharField(max_length=100, default='Get Started')
    cta_secondary_text = models.CharField(max_length=100, default='Learn More')
    
    # Error Messages
    generic_error_message = models.TextField(
        default='We encountered an issue processing your request. Please try again or contact support.'
    )
    deposit_pending_message = models.TextField(
        default='Your deposit is pending admin review and will be credited upon approval.'
    )
    
    # Financial Settings
    minimum_deposit = models.DecimalField(
        max_digits=15, decimal_places=2, default=100.00
    )
    minimum_withdrawal = models.DecimalField(
        max_digits=15, decimal_places=2, default=50.00
    )
    withdrawal_processing_days = models.IntegerField(
        default=1, validators=[MinValueValidator(1), MaxValueValidator(30)]
    )
    
    # Meta
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        verbose_name = 'Site Configuration'
        verbose_name_plural = 'Site Configuration'
    
    def save(self, *args, **kwargs):
        # Ensure only one instance exists
        self.pk = 1
        super().save(*args, **kwargs)
    
    def delete(self, *args, **kwargs):
        # Prevent deletion
        pass
    
    @classmethod
    def get_config(cls):
        """Get or create the singleton configuration instance."""
        config, created = cls.objects.get_or_create(pk=1)
        return config
    
    def __str__(self):
        return f'{self.site_name} Configuration'


class MarketingContent(models.Model):
    """Marketing content blocks for dynamic pages."""
    
    SECTION_CHOICES = [
        ('home_features', 'Home Features'),
        ('home_benefits', 'Home Benefits'),
        ('about_mission', 'About Mission'),
        ('about_vision', 'About Vision'),
        ('services', 'Services'),
        ('testimonials', 'Testimonials'),
        ('faq', 'FAQ'),
        ('security', 'Security'),
        ('trust', 'Trust Indicators'),
    ]
    
    section = models.CharField(max_length=50, choices=SECTION_CHOICES)
    title = models.CharField(max_length=255)
    subtitle = models.CharField(max_length=255, blank=True)
    content = models.TextField()
    icon = models.CharField(max_length=50, blank=True, help_text='Icon identifier')
    order = models.IntegerField(default=0)
    is_active = models.BooleanField(default=True)
    
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        ordering = ['section', 'order']
        verbose_name = 'Marketing Content'
        verbose_name_plural = 'Marketing Content'
    
    def __str__(self):
        return f'{self.section}: {self.title}'


class PaymentMethodConfig(models.Model):
    """Admin-configured payment method details shown to users."""
    
    METHOD_CHOICES = [
        ('bank_transfer', 'Bank Transfer'),
        ('usdt', 'USDT (Tether)'),
        ('btc', 'Bitcoin (BTC)'),
        ('eth', 'Ethereum (ETH)'),
    ]
    
    NETWORK_CHOICES = [
        ('', 'N/A (Bank Transfer)'),
        ('trc20', 'TRC20 (Tron)'),
        ('erc20', 'ERC20 (Ethereum)'),
        ('bep20', 'BEP20 (BSC)'),
        ('polygon', 'Polygon'),
        ('lightning', 'Bitcoin Lightning'),
    ]
    
    method = models.CharField(
        max_length=20,
        choices=METHOD_CHOICES,
        unique=True,
        help_text='Payment method identifier'
    )
    display_name = models.CharField(
        max_length=100,
        help_text='Name shown to users'
    )
    network = models.CharField(
        max_length=20,
        choices=NETWORK_CHOICES,
        blank=True,
        default='',
        help_text='Blockchain network (for crypto only)'
    )
    
    # Payment Details
    address = models.TextField(
        blank=True,
        help_text='Wallet address (crypto) or Account details (bank)'
    )
    qr_code = models.ImageField(
        upload_to='payment_qr/%Y/%m/',
        blank=True,
        null=True,
        help_text='QR code image for crypto payments'
    )
    
    # Bank-specific fields (shown when method=bank_transfer)
    bank_name = models.CharField(max_length=100, blank=True)
    account_name = models.CharField(max_length=100, blank=True)
    account_number = models.CharField(max_length=50, blank=True)
    swift_code = models.CharField(max_length=20, blank=True)
    routing_number = models.CharField(max_length=20, blank=True)
    
    # Instructions shown to users
    instructions = models.TextField(
        blank=True,
        help_text='Instructions shown to users for this payment method'
    )
    warning_message = models.TextField(
        blank=True,
        help_text='Warning/important note (e.g., "Only send USDT-TRC20")'
    )
    
    # Settings
    is_active = models.BooleanField(default=True)
    min_amount = models.DecimalField(
        max_digits=15, decimal_places=2,
        null=True, blank=True,
        help_text='Minimum deposit amount for this method'
    )
    max_amount = models.DecimalField(
        max_digits=15, decimal_places=2,
        null=True, blank=True,
        help_text='Maximum deposit amount for this method'
    )
    sort_order = models.IntegerField(default=0)
    
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        ordering = ['sort_order', 'display_name']
        verbose_name = 'Payment Method Configuration'
        verbose_name_plural = 'Payment Method Configurations'
    
    def __str__(self):
        network_str = f' ({self.network})' if self.network else ''
        return f'{self.display_name}{network_str}'
    
    def get_payment_details(self):
        """Return payment details as dict for API."""
        if self.method == 'bank_transfer':
            return {
                'bank_name': self.bank_name,
                'account_name': self.account_name,
                'account_number': self.account_number,
                'swift_code': self.swift_code,
                'routing_number': self.routing_number,
                'address': self.address,
            }
        else:
            return {
                'address': self.address,
                'network': self.network,
                'qr_code_url': self.qr_code.url if self.qr_code else None,
            }

