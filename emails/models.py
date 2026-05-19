from django.db import models
from django.conf import settings


class EmailTemplate(models.Model):
    """Reusable email templates."""
    
    TEMPLATE_CHOICES = [
        ('welcome', 'Welcome Email'),
        ('deposit_submitted', 'Deposit Submitted'),
        ('deposit_approved', 'Deposit Approved'),
        ('deposit_rejected', 'Deposit Rejected'),
        ('withdrawal_submitted', 'Withdrawal Submitted'),
        ('withdrawal_approved', 'Withdrawal Approved'),
        ('withdrawal_rejected', 'Withdrawal Rejected'),
        ('withdrawal_completed', 'Withdrawal Completed'),
        ('investment_created', 'Investment Created'),
        ('investment_completed', 'Investment Completed'),
        ('daily_profit', 'Daily Profit Notification'),
        ('password_reset', 'Password Reset'),
        ('contact_acknowledgment', 'Contact Form Acknowledgment'),
        ('referral_bonus', 'Referral Bonus Earned'),
    ]
    
    template_key = models.CharField(
        max_length=50, choices=TEMPLATE_CHOICES, unique=True
    )
    subject = models.CharField(max_length=255)
    body_html = models.TextField()
    body_text = models.TextField(blank=True)
    
    # Template variables documentation
    variables_help = models.TextField(
        blank=True,
        help_text='Comma-separated list of available template variables'
    )
    
    is_active = models.BooleanField(default=True)
    
    # Meta
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        verbose_name = 'Email Template'
        verbose_name_plural = 'Email Templates'
    
    def __str__(self):
        return f'{self.template_key}: {self.subject}'


class EmailLog(models.Model):
    """Log of all sent emails."""
    
    STATUS_CHOICES = [
        ('pending', 'Pending'),
        ('sent', 'Sent'),
        ('failed', 'Failed'),
        ('bounced', 'Bounced'),
    ]
    
    # Template reference
    template = models.ForeignKey(
        EmailTemplate,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='logs'
    )
    
    # Email details
    subject = models.CharField(max_length=255)
    body = models.TextField()
    recipient = models.EmailField()
    
    # Status
    status = models.CharField(
        max_length=20, choices=STATUS_CHOICES, default='pending'
    )
    error_message = models.TextField(blank=True)
    
    # Related object (for tracking)
    related_object_type = models.CharField(max_length=50, blank=True)
    related_object_id = models.IntegerField(null=True, blank=True)
    
    # Timestamps
    sent_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        ordering = ['-created_at']
        verbose_name = 'Email Log'
        verbose_name_plural = 'Email Logs'
    
    def __str__(self):
        return f'{self.recipient} - {self.subject}'

